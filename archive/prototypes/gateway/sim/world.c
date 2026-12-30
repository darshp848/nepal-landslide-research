#define _GNU_SOURCE
#include "world.h"

#include <math.h>
#include <stdlib.h>
#include <string.h>

#define UTC0 1798000000u /* a day in December 2026 */
static const uint8_t RADIO_KEY[16] = { 'E','X','A','M','P','L','E','-','K','E','Y','-','0','0','0','0' };
static const char LINE_KEY[] = "EXAMPLE-LINE-KEY", PACKET_KEY[] = "EXAMPLE-PACKET-KEY";

/* ---- chance ---- */

static uint64_t next(rng_t *r)
{
    uint64_t z = (r->s += 0x9E3779B97F4A7C15ull);
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBull;
    return z ^ (z >> 31);
}
double uni(rng_t *r) { return (double)(next(r) >> 11) * 0x1.0p-53; }
static double expo(rng_t *r, double mean) { return -mean * log(1.0 - uni(r)); }
static double lognorm(rng_t *r, double mid, double spread)
{
    const double g = sqrt(-2.0 * log(1.0 - uni(r))) * cos(6.283185307179586 * uni(r));
    return mid * exp(spread * g);
}

/* ---- power, flash, clock ---- */

static void die(world_t *w)
{
    w->budget = -1;
    if (!w->in_core) {
        abort();
    }
    longjmp(w->cut, 1);
}

static uint64_t h_millis(void *c) { const world_t *w = c; return (uint64_t)((w->t - w->power_since) * 1000.0 + 0.5); }

static bool h_clock(void *c, uint32_t *t)
{
    const world_t *w = c;
    *t = UTC0 + (uint32_t)(w->t * (1.0 + w->chip_ppm * 1e-6));
    return !w->chip_lost;
}
static void h_clock_set(void *c, uint32_t t) { world_t *w = c; (void)t; w->chip_lost = false; }
static uint32_t h_random(void *c) { world_t *w = c; return (uint32_t)next(&w->rng); }
static uint16_t h_mv(void *c)
{
    const world_t *w = c;
    /* a week of cloud in two days: from full to nearly empty and back */
    return (uint16_t)(w->sinks ? 12750 + 650.0 * cos(w->t / 172800.0 * 6.283185307179586) : w->mv);
}
static int8_t h_temp(void *c) { (void)c; return -20; }

static bool h_read(void *c, uint32_t a, void *b, size_t n)
{
    const world_t *w = c;
    if (a + n > w->hal.flash_sectors * GW_SECTOR) {
        abort();
    }
    memcpy(b, w->flash + a, n);
    return !w->flash_dead;
}

static bool h_program(void *c, uint32_t a, const void *b, size_t n)
{
    world_t *w = c;
    const uint8_t *p = b;
    if (a + n > w->hal.flash_sectors * GW_SECTOR) {
        abort();
    }
    if (w->flash_dead || (w->flaky && uni(&w->rng) < FLASH_FAILS)) {
        return false;
    }
    for (size_t i = 0; i < n; i++) {
        w->writes++;
        if (w->budget == 0) { /* this byte and some behind it end half-written */
            const size_t more = i + 1 + (size_t)(uni(&w->rng) * 32.0);
            for (size_t k = i; k < n && k < more; k++) {
                w->flash[a + k] &= (uint8_t)(p[k] | (uint8_t)next(&w->rng));
            }
            die(w);
        }
        w->budget -= w->budget > 0 ? 1 : 0;
        w->flash[a + i] &= p[i];
    }
    return true;
}

static bool h_erase(void *c, uint32_t s)
{
    world_t *w = c;
    if (w->flash_dead) {
        return false;
    }
    w->writes++;
    w->wear[s]++;
    if (w->budget == 0) { /* anything from "hardly begun" to "nearly done" */
        const double share = uni(&w->rng);
        for (uint32_t i = 0; i < GW_SECTOR; i++) {
            if (uni(&w->rng) < share) {
                w->flash[s * GW_SECTOR + i] |= share > 0.8 ? 0xFF : (uint8_t)next(&w->rng);
            }
        }
        die(w);
    }
    w->budget -= w->budget > 0 ? 1 : 0;
    memset(w->flash + s * GW_SECTOR, 0xFF, GW_SECTOR);
    return true;
}

/* ---- siren and its judge ---- */

static void h_siren(void *c, bool on)
{
    world_t *w = c;
    if (on && !w->siren) {
        w->siren_starts++;
        const bool fresh = w->may_ring >= 0 && w->t - w->may_ring <= 2.0;
        /* after a cut: the last true reason to ring is not older than the siren time */
        const bool goes_on = w->may_ring >= 0 && w->t - w->may_ring <= w->cfg.siren_s + 60.0 && w->n_cuts > 0 &&
                             w->t - w->power_since < 2.0;
        if (fresh || goes_on) {
            w->resumed += fresh ? 0 : 1;
        } else {
            w->siren_wrong++;
            if (getenv("TRACE") != NULL) {
                fprintf(stderr, "wrong siren t=%.1f may=%.1f on since %.1f cuts=%d\n", w->t, w->may_ring, w->power_since, w->n_cuts);
            }
        }
    }
    if (on) {
        if (!w->siren && w->first_call >= 0) { /* how long after the first true frame that met the rule */
            const double d = w->t - w->first_call;
            w->on_calls++;
            w->on_quick += d <= 2.0;
            w->on_slow10 += d > 11.0;
            w->on_worst = d > w->on_worst ? d : w->on_worst;
        }
        w->first_call = -1;
        w->due_since = -1;
    }
    w->siren = on;
}

/* The owner's rule, written a second time, from docs/SIREN.md. age limits in s. */
static bool rule_says(const world_t *w, const double *flow, int unit, double slack)
{
    int pair = 0, station = 0, river = 0;
    for (int u = 1; u <= W_UNITS; u++) {
        const double age = flow[u] >= 0 ? w->t - flow[u] : 1e18;
        if (w->cfg.role[u] == GW_ROLE_STATION) {
            pair += age <= w->cfg.pair_window_s + slack;
            station += age <= w->cfg.river_window_s + slack;
        } else if (w->cfg.role[u] == GW_ROLE_RIVER) {
            river += age <= w->cfg.river_window_s + slack;
        }
    }
    const bool is_station = w->cfg.role[unit] == GW_ROLE_STATION;
    return w->cfg.rule == GW_RULE_ONE_STATION    ? is_station
           : w->cfg.rule == GW_RULE_TWO_STATIONS ? is_station && pair >= 2
           : w->cfg.rule == GW_RULE_STATION_AND_RIVER && station >= 1 && river >= 1;
}

/* A true, whole frame reaches the box for the first time. Called before the gateway sees it. */
/* The box may ring up to `slack` s beyond the edge of a window and must ring that much inside it:
 * its clock chip counts whole seconds, and a vote may reach it late and out of order. */
static bool judge_frame(world_t *w, const sn_msg_t *m, double *flow, double slack)
{
    if ((m->flags & SN_F_TEST) != 0) {
        return false;
    }
    if (m->type == SN_T_STATE) {
        return w->cfg.river_group && m->u.state.state == SN_ALARM;
    }
    if (m->type != SN_T_VOTE || m->u.vote.vote != SN_VOTE_FLOW) {
        return false;
    }
    flow[m->src] = w->t;
    return rule_says(w, flow, m->src, slack);
}

/* ---- radio ---- */

static uint32_t h_air(void *c, size_t n, bool wake) { (void)c; (void)n; return wake ? 1295 : 226; }
static bool h_busy(void *c) { const world_t *w = c; return w->t < w->gw_tx_until; }

static void put_air(world_t *w, double at, const uint8_t f[SN_FRAME_LEN], bool genuine, bool damaged, bool stranger)
{
    if (w->n_air == W_AIR) {
        abort();
    }
    air_t *a = &w->air[w->n_air++];
    a->at = at;
    a->genuine = genuine;
    a->damaged = damaged;
    a->stranger = stranger;
    memcpy(a->f, f, SN_FRAME_LEN);
}

static void send_unit(world_t *w, int i, sn_msg_t *m, double delay)
{
    wunit_t *u = &w->u[i];
    uint8_t f[SN_FRAME_LEN];
    m->net = 1;
    m->src = (uint8_t)i;
    m->hops_left = 1;
    m->boot = u->boot;
    m->seq = u->seq++;
    m->flags |= SN_F_SEIS_OK | SN_F_LEVEL_OK;
    sn_msg_encode(m, RADIO_KEY, f);
    w->captured_at[w->n_captured % W_CAPTURED] = w->t;
    memcpy(w->captured[w->n_captured++ % W_CAPTURED], f, SN_FRAME_LEN);
    const double at = w->t + delay + 0.226;
    if (w->radio_perfect || uni(&w->rng) >= FRAME_LOST) {
        const bool damaged = !w->radio_perfect && uni(&w->rng) < FRAME_DAMAGED;
        uint8_t d[SN_FRAME_LEN];
        memcpy(d, f, sizeof d);
        if (damaged) {
            w->damaged_sent++;
            for (int k = 0, n = 1 + (int)(uni(&w->rng) * 8); k < n; k++) {
                d[(int)(uni(&w->rng) * SN_FRAME_LEN)] ^= (uint8_t)(1u << (int)(uni(&w->rng) * 8));
            }
        }
        put_air(w, at, d, memcmp(d, f, sizeof d) == 0, damaged, false);
    }
    if (!w->radio_perfect && uni(&w->rng) < FRAME_RELAYED) {
        const double held = 0.3 + uni(&w->rng);
        if (sn_msg_relay(f, RADIO_KEY, (uint32_t)(held * 1000.0))) {
            put_air(w, at + held, f, true, false, false);
        }
    }
}

static void unit_health(world_t *w, int i, double delay)
{
    sn_msg_t m;
    memset(&m, 0, sizeof m);
    m.type = SN_T_HEALTH;
    m.u.health.batt_mv = 3300;
    m.u.health.background_dums = 30;
    m.u.health.distance_cm = 600;
    m.u.health.next_s = 604;
    send_unit(w, i, &m, delay);
}

static bool h_send(void *c, const uint8_t *b, size_t n, bool wake)
{
    world_t *w = c;
    sn_msg_t m;
    w->gw_tx_until = w->t + h_air(NULL, n, wake) / 1000.0;
    if (sn_msg_decode(b, (int)n, RADIO_KEY, &m) && m.type == SN_T_COMMAND && m.u.command.cmd == SN_CMD_PING &&
        m.u.command.dst >= 1 && m.u.command.dst <= W_UNITS && w->u[m.u.command.dst].alive &&
        (w->radio_perfect || uni(&w->rng) >= FRAME_LOST)) {
        unit_health(w, m.u.command.dst, w->gw_tx_until - w->t + uni(&w->rng) * 0.5);
    }
    return true;
}

static void unit_step(world_t *w, int i)
{
    wunit_t *u = &w->u[i];
    const bool station = w->cfg.role[i] == GW_ROLE_STATION;
    if (u->alive && u->dies >= 0 && w->t >= u->dies) {
        u->alive = false;
    }
    if (!u->alive) {
        return;
    }
    if (!w->links_perfect && u->vote_from < 0 && uni(&w->rng) < 1.0 / (UNIT_RESTART_H * 3600.0)) {
        u->boot++;
        u->seq = 0;
        w->newest[i] = -1;
        u->next_health = w->t;
        memset(w->seen_frame[i], 0, sizeof w->seen_frame[i]);
    }
    if (w->t >= u->next_health) {
        unit_health(w, i, uni(&w->rng) * 0.4);
        u->next_health = w->t + 600.0 + 4.0 * uni(&w->rng);
    }
    if (u->vote_from >= 0 && w->t >= u->vote_from && w->t >= u->next_vote) {
        sn_msg_t m;
        const double age = w->t - u->vote_from;
        event_t *e = &w->ev[u->event];
        memset(&m, 0, sizeof m);
        m.type = SN_T_VOTE;
        m.flags = u->drill ? SN_F_TEST : 0;
        const bool over = w->t >= u->vote_to;
        /* river units suspect first; a station has already waited for its own rule */
        m.u.vote.vote = over ? SN_VOTE_NONE : !station && age < 15.0 ? SN_VOTE_SUSPECT : SN_VOTE_FLOW;
        m.u.vote.evidence = over ? 0 : SN_E_SHAKE | SN_E_STRONG;
        m.u.vote.onset_ago_ds = (uint16_t)(age * 10.0 + 50.0);
        m.u.vote.rise_ago_ds = SN_NONE_U16;
        m.u.vote.rms_dums = (uint16_t)(500 + 2000 * uni(&w->rng));
        m.u.vote.background_dums = 30;
        m.u.vote.distance_cm = 600;
        m.u.vote.duration_s = (uint16_t)age;
        const double delay = uni(&w->rng) * 0.4;
        send_unit(w, i, &m, delay);
        if (m.u.vote.vote == SN_VOTE_FLOW && !u->drill && e->t0 < 0) {
            e->t0 = w->t + delay + 0.226;
        }
        u->next_vote = w->t + (age < 600.0 ? 5.0 : 60.0);
        if (over) { /* like the real unit: "it stopped", three times, 5 s apart */
            u->next_vote = w->t + 5.0;
            u->vote_from = ++u->stops >= 3 ? -1 : u->vote_from;
        } else if (!station && !u->drill && i == W_UNITS && age > 20.0 && w->t >= u->next_state) {
            u->next_state = w->t + 60.0; /* the last river unit reports what the group concludes */
            memset(&m, 0, sizeof m);
            m.type = SN_T_STATE;
            m.u.state.state = SN_ALARM;
            m.u.state.reason = SN_R_AGREE;
            m.u.state.flow_mask = 0x18;
            m.u.state.alive_mask = 0x1f;
            m.u.state.direction = SN_DIR_DOWNSTREAM;
            m.u.state.onset_ago_ds = (uint16_t)(age * 10.0);
            m.u.state.speed_dmps = 120;
            send_unit(w, i, &m, 0.6 + uni(&w->rng) * 0.4);
        }
    }
}

static void stranger_step(world_t *w)
{
    if (!w->stranger) {
        return;
    }
    if (w->t >= w->next_replay) {
        const int have = w->n_captured < W_CAPTURED ? w->n_captured : W_CAPTURED;
        const int newest = w->n_captured;
        for (int a = newest - 1; w->paced && a > 0 && a > newest - W_CAPTURED; a--) { /* two votes in a row of one unit */
            sn_msg_t x, y;
            const int ia = a % W_CAPTURED;
            if (!sn_msg_decode(w->captured[ia], SN_FRAME_LEN, RADIO_KEY, &x) || x.type != SN_T_VOTE || x.u.vote.vote != SN_VOTE_FLOW) {
                continue;
            }
            for (int c = a - 1; c >= 0 && c > newest - W_CAPTURED; c--) {
                const int ic = c % W_CAPTURED;
                if (sn_msg_decode(w->captured[ic], SN_FRAME_LEN, RADIO_KEY, &y) && y.type == SN_T_VOTE && y.src == x.src && y.u.vote.vote == SN_VOTE_FLOW) {
                    const double apart = w->captured_at[ia] - w->captured_at[ic];
                    put_air(w, w->t + 0.3, w->captured[ic], false, false, true);
                    put_air(w, w->t + 0.3 + apart, w->captured[ia], false, false, true);
                    w->replayed_sent += 2;
                    a = 0;
                    break;
                }
            }
        }
        w->next_replay = w->t + expo(&w->rng, REPLAY_EVERY_S);
        for (int k = 0; k < 3 && have > 0; k++) {
            w->replayed_sent++;
            const int j = (int)(uni(&w->rng) * have);
            /* A frame older than 30 s is a repeat, even if the box missed the original. */
            put_air(w, w->t + 0.3 * (k + 1), w->captured[j], w->t - w->captured_at[j] < 30.0, false, true);
        }
    }
    if (w->t >= w->next_forged) {
        uint8_t f[SN_FRAME_LEN], key[16];
        sn_msg_t m;
        memset(&m, 0, sizeof m);
        w->next_forged = w->t + expo(&w->rng, FORGED_EVERY_S);
        for (int k = 0; k < 16; k++) {
            key[k] = (uint8_t)next(&w->rng);
        }
        m.type = SN_T_VOTE;
        m.net = 1;
        m.src = (uint8_t)(1 + (int)(uni(&w->rng) * W_UNITS));
        m.boot = w->u[m.src].boot;
        m.seq = (uint16_t)(w->u[m.src].seq + 5u);
        m.u.vote.vote = SN_VOTE_FLOW;
        m.u.vote.evidence = SN_E_SHAKE | SN_E_STRONG;
        sn_msg_encode(&m, key, f);
        w->forged_sent++;
        put_air(w, w->t + 0.3, f, false, false, true);
    }
}

/* ---- links ---- */

void world_plan_outages(world_t *w, double until)
{
    for (int l = 0; l < GW_LINKS; l++) {
        const link_world_t *k = &LINK_WORLD[w->cfg.link[l].kind];
        wmodem_t *m = &w->m[l];
        m->n_out = m->at_out = 0;
        if (w->cfg.link[l].kind == GW_LINK_NONE) {
            continue;
        }
        /* start in the long-run state */
        double t = uni(&w->rng) < k->down_h / (k->up_h + k->down_h) ? 0.0 : expo(&w->rng, k->up_h * 3600.0);
        while (t < until && m->n_out < W_OUT) {
            const double to = t + expo(&w->rng, k->down_h * 3600.0);
            m->out[m->n_out++] = (outage_t){ t, to < until ? to : until, uni(&w->rng) < k->silent_share };
            t = to + expo(&w->rng, k->up_h * 3600.0);
        }
        if (m->n_out == W_OUT) {
            abort();
        }
    }
}

static outage_t spare[W_OUT + 1];

/* An extra outage, merged with those that it touches. */
static void add_outage(wmodem_t *m, double from, double to, bool silent)
{
    int n = 0;
    bool put = false;
    outage_t *const v = spare;
    for (int i = 0; i < m->n_out; i++) {
        const outage_t o = m->out[i];
        if (o.to < from) {
            v[n++] = o;
        } else if (o.from > to) {
            if (!put) {
                v[n++] = (outage_t){ from, to, silent };
                put = true;
            }
            v[n++] = o;
        } else {
            from = o.from < from ? o.from : from;
            to = o.to > to ? o.to : to;
        }
    }
    if (!put) {
        v[n++] = (outage_t){ from, to, silent };
    }
    if (n > W_OUT) {
        abort();
    }
    memcpy(m->out, v, (size_t)n * sizeof v[0]);
    m->n_out = n;
}

static bool net_up(wmodem_t *m, double t, bool *silent)
{
    while (m->at_out > 0 && m->out[m->at_out - 1].to > t) {
        m->at_out--;
    }
    while (m->at_out < m->n_out && m->out[m->at_out].to <= t) {
        m->at_out++;
    }
    const bool down = m->at_out < m->n_out && m->out[m->at_out].from <= t;
    *silent = down && m->out[m->at_out].silent;
    return !down;
}

int world_links_up(const world_t *w, double a, double b, unsigned *mask)
{
    int n = 0;
    *mask = 0;
    for (int l = 0; l < GW_LINKS; l++) {
        if (w->cfg.link[l].kind == GW_LINK_NONE) {
            continue;
        }
        bool up = true;
        for (int i = 0; i < w->m[l].n_out; i++) {
            up = up && !(w->m[l].out[i].from < b && w->m[l].out[i].to > a);
        }
        n += up;
        *mask |= up ? 1u << l : 0u;
    }
    return n;
}

bool world_powered(const world_t *w, double a, double b)
{
    for (int i = 0; i < w->n_cuts; i++) {
        if (w->cut_list[i][0] < b && w->cut_list[i][1] > a) {
            return false;
        }
    }
    return true;
}

static void modem_power(world_t *w, int l, bool on)
{
    wmodem_t *m = &w->m[l];
    const link_world_t *k = &LINK_WORLD[w->cfg.link[l].kind];
    m->on = on;
    m->ready = m->hung = false;
    m->on_at = w->t;
    m->reg_at = w->t + lognorm(&w->rng, k->reg_s, k->reg_spread);
    m->notice_at = -1;
    m->busy_until = 0;
    m->hang_at = w->links_perfect ? 1e18 : w->t + expo(&w->rng, k->hang_h * 3600.0);
}
static void h_link_power(void *c, int l, bool on) { modem_power(c, l, on); }

static void modem_step(world_t *w, int l)
{
    wmodem_t *m = &w->m[l];
    const link_world_t *k = &LINK_WORLD[w->cfg.link[l].kind];
    bool silent;
    if (!m->on || w->cfg.link[l].kind == GW_LINK_NONE) {
        return;
    }
    if (w->t >= m->hang_at && m->ready) {
        m->hung = true; /* goes on saying "ready" until it is switched off and on */
    }
    if (m->hung) {
        return;
    }
    const bool up = net_up(m, w->t, &silent);
    if (up || silent) {
        if (!m->was_up && !m->ready) { /* found again: register once more, half the time of a cold start */
            const double again = w->t + 0.5 * lognorm(&w->rng, k->reg_s, k->reg_spread);
            m->reg_at = m->reg_at > again ? m->reg_at : again;
        }
        m->notice_at = -1;
        m->ready = w->t >= m->reg_at;
    } else if (m->ready) {
        if (m->notice_at < 0) {
            m->notice_at = w->t + expo(&w->rng, k->notice_s);
        }
        if (w->t >= m->notice_at) {
            m->ready = false;
        }
    }
    m->was_up = up || silent;
}

static gw_link_state_t h_link_state(void *c, int l)
{
    const wmodem_t *m = &((world_t *)c)->m[l];
    return !m->on ? GW_LS_OFF : m->ready ? GW_LS_READY : GW_LS_STARTING;
}

static void put_fly(world_t *w, double at, int l, bool down, const uint8_t *b, size_t n)
{
    if (w->n_fly == W_FLY) {
        abort();
    }
    fly_t *f = &w->fly[w->n_fly++];
    f->at = at;
    f->link = l;
    f->down = down;
    f->n = (uint16_t)n;
    memcpy(f->b, b, n);
}

/* One message through one network, in either direction. */
static void carry(world_t *w, int l, bool down, const uint8_t *b, size_t n)
{
    const link_world_t *k = &LINK_WORLD[w->cfg.link[l].kind];
    uint8_t d[GW_PKT_MAX];
    if (!w->links_perfect && uni(&w->rng) < k->loss) {
        return;
    }
    double at = w->t + (down ? 0.0 : k->busy_s) + lognorm(&w->rng, k->delay_s, k->delay_spread);
    memcpy(d, b, n);
    if (!w->links_perfect) {
        if (uni(&w->rng) < PACKET_VERY_LATE) {
            at += k->delay_s * (10.0 + 90.0 * uni(&w->rng));
        }
        if (uni(&w->rng) < PACKET_DAMAGED) {
            d[(size_t)(uni(&w->rng) * (double)n)] ^= (uint8_t)(1u << (int)(uni(&w->rng) * 8));
            n -= uni(&w->rng) < 0.3 ? (size_t)(uni(&w->rng) * (double)n) : 0;
        }
        if (uni(&w->rng) < PACKET_DOUBLED) {
            put_fly(w, at + expo(&w->rng, 20.0), l, down, d, n);
        }
    }
    put_fly(w, at, l, down, d, n);
}

static bool h_link_send(void *c, int l, const uint8_t *b, size_t n)
{
    world_t *w = c;
    wmodem_t *m = &w->m[l];
    bool silent;
    if (n > w->cfg.link[l].mtu) {
        abort();
    }
    if (!m->on || !m->ready || w->t < m->busy_until) {
        return false;
    }
    m->busy_until = w->t + LINK_WORLD[w->cfg.link[l].kind].busy_s;
    w->link_packets[l]++;
    w->link_bytes[l] += (long)n;
    if (!m->hung && net_up(m, w->t, &silent)) {
        carry(w, l, false, b, n);
    }
    return true;
}

/* ---- the receiver ---- */

static void one_name(world_t *w, const gw_line_t *l, uint32_t id)
{
    const uint64_t key = ((uint64_t)l->unit << 32 | l->seq) + 1u;
    const unsigned at = (unsigned)((key * 0x9E3779B97F4A7C15ull) >> 52);
    if (w->key_of[at] == key && w->key_id[at] != id) {
        w->renamed++;
    }
    w->key_of[at] = key;
    w->key_id[at] = id;
}

static void receive(world_t *w, int l, const uint8_t *b, size_t n)
{
    uint8_t kind, ack[GW_PKT_MAX];
    uint16_t gateway;
    uint32_t journal;
    size_t len;
    if (!gw_pkt_open(b, n, (const uint8_t *)PACKET_KEY, sizeof PACKET_KEY - 1, &kind, &gateway, &journal, &len)) {
        w->bad_packets++;
        return;
    }
    if (kind != GW_P_ITEMS_ACK && kind != GW_P_ITEMS) {
        return;
    }
    w->packets_in++;
    if (w->log != NULL) {
        fprintf(w->log, "%.3f %d ", w->t, l);
        for (size_t i = 0; i < n; i++) {
            fprintf(w->log, "%02x", b[i]);
        }
        fputc('\n', w->log);
    }
    w->journal = journal;
    w->journal_known = true;
    size_t at = gw_pkt_begin(ack, GW_P_ACK, gateway, journal);
    const uint8_t *p = b + GW_PKT_HEAD, *end = p + len;
    while (p + GW_ITEM_HEAD <= end && p + GW_ITEM_HEAD + p[5] <= end) {
        const uint32_t id = gw_g32(p);
        const uint8_t coding = p[4] >> 4, cls = p[4] & 15u;
        const uint8_t *d = p + GW_ITEM_HEAD;
        p = d + p[5];
        gw_line_t line;
        if (coding == GW_I_LINE || coding == GW_I_FRAME) {
            gw_line_unpack(d, &line);
            if (!gw_line_check(&line, (const uint8_t *)LINE_KEY, sizeof LINE_KEY - 1)) {
                w->bad_lines++;
                continue;
            }
        }
        if (id == 0) {
            continue;
        }
        gw_p32(ack + at, id);
        at += 4;
        if (id >= W_IDS) {
            abort();
        }
        if ((w->seen[id] & 1u) != 0) {
            w->doubles++;
            continue;
        }
        w->seen[id] |= 1u;
        w->items++;
        if (coding == GW_I_SILENT && d[1] >= 1 && d[1] <= W_UNITS && d[2] != 0) {
            w->silent_reports++;
            if (w->u[d[1]].alive) {
                w->false_silent++;
                if (getenv("TRACE") != NULL) {
                    fprintf(stderr, "falsely silent t=%.1f unit=%d after=%u on since %.1f\n", w->t, d[1], gw_g32(d + 4), w->power_since);
                }
            } else if (w->silent_at[d[1]] < 0) {
                w->silent_at[d[1]] = w->t;
            }
        }
        if (coding == GW_I_LINE || coding == GW_I_FRAME) {
            one_name(w, &line, id);
            if (cls == GW_C_FLOW) {
                /* by the moment at which the box made the item, not by its clock, which may be wrong */
                const double when = w->made[id];
                for (int i = w->n_ev - 1; i >= 0; i--) {
                    if (!w->ev[i].drill && when >= w->ev[i].start && w->ev[i].t0 >= 0) {
                        if (w->ev[i].got < 0) {
                            w->ev[i].got = w->t;
                            w->link_first[l]++;
                        }
                        break;
                    }
                }
            }
        }
    }
    if (kind == GW_P_ITEMS_ACK) {
        at = gw_pkt_end(ack, at, (const uint8_t *)PACKET_KEY, sizeof PACKET_KEY - 1);
        carry(w, l, true, ack, at);
    }
}

/* ---- running ---- */

static void note_stored(world_t *w)
{
    for (uint32_t i = w->g->n_pend; i-- > 0;) {
        const gw_pend_t *p = &w->g->pend[i];
        if (p->id >= W_IDS) {
            abort();
        }
        if (w->made[p->id] == 0) {
            w->made[p->id] = (float)w->t;
        }
        if (p->addr != 0xFFFFFFFFu) {
            if ((w->seen[p->id] & 2u) != 0) {
                continue;
            }
            w->seen[p->id] |= 2u;
        }
    }
}

static void power_off(world_t *w)
{
    const double lasts = w->back_at > w->t ? w->back_at - w->t : 1.0;
    w->power = false;
    w->siren = false;
    w->on_never += w->first_call >= 0 && w->t - w->first_call > 2.0;
    w->first_call = -1;
    w->back_at = w->t + lasts;
    w->due_since = -1;
    if (w->n_cuts == 2048) {
        abort();
    }
    w->cut_list[w->n_cuts][0] = w->t;
    w->cut_list[w->n_cuts++][1] = w->back_at;
    w->cut_at = 1e18;
    w->budget = -1;
    for (int l = 0; l < GW_LINKS; l++) {
        w->m[l].on = w->m[l].ready = false;
    }
}

typedef struct { const uint8_t *b; size_t n; int link; } call_t;
static void call_init(world_t *w, const call_t *c)
{
    (void)c;
    if (!gw_init(w->g, &w->cfg, &w->hal)) {
        abort();
    }
}
static void call_radio(world_t *w, const call_t *c) { gw_on_radio(w->g, c->b, (int)c->n); }
static void call_packet(world_t *w, const call_t *c) { gw_on_packet(w->g, c->link, c->b, c->n); }
static void call_poll(world_t *w, const call_t *c)
{
    if (c->n != 0) {
        const bool wrong = !w->links_perfect && uni(&w->rng) < CLOCK_WRONG;
        gw_on_time(w->g, UTC0 + (uint32_t)w->t + (wrong ? (uint32_t)(uni(&w->rng) * 2592000.0) : 0u));
    }
    gw_poll(w->g);
}

/* Runs the gateway until it returns, or until the power goes in the middle of a write: then false. */
static bool __attribute__((noinline)) run_core(world_t *w, void (*fn)(world_t *, const call_t *), call_t c)
{
    w->in_core = true;
    if (setjmp(w->cut) != 0) {
        w->in_core = false;
        power_off(w);
        return false;
    }
    fn(w, &c);
    w->in_core = false;
    note_stored(w);
    return true;
}

static void power_on(world_t *w)
{
    w->chip_lost = w->chip_lost || (!w->links_perfect && w->n_cuts > 0 && uni(&w->rng) < CLOCK_LOST);
    for (int u = 0; u <= W_UNITS && w->chip_lost; u++) {
        w->must_flow[u] = -1; /* without a clock the box cannot know how old earlier votes are */
    }
    w->power = true;
    w->power_since = w->t;
    w->gw_tx_until = 0;
    if (!run_core(w, call_init, (call_t){ 0 })) {
        return;
    }
    /* the stranger waits for exactly this moment */
    w->next_replay = w->stranger ? w->t + uni(&w->rng) * 3.0 : 1e18;
}

static void deliver_frames(world_t *w)
{
    for (int i = 0; i < w->n_air;) {
        if (w->air[i].at > w->t) {
            i++;
            continue;
        }
        const air_t a = w->air[i];
        w->air[i] = w->air[--w->n_air];
        if (!w->power || w->t < w->gw_tx_until) {
            continue;
        }
        sn_msg_t m;
        const bool whole = a.genuine && sn_msg_decode(a.f, SN_FRAME_LEN, RADIO_KEY, &m);
        bool must = false;
        if (whole && !w->seen_frame[m.src][m.seq] && m.boot == w->u[m.src].boot) {
            w->seen_frame[m.src][m.seq] = true;
            w->frames_in++;
            if (judge_frame(w, &m, w->may_flow, 3.0)) {
                w->may_ring = w->t;
                if (w->first_call < 0 && !w->siren && (m.type == SN_T_STATE || rule_says(w, w->may_flow, m.src, -8.0))) {
                    w->first_call = w->t; /* clear of the edges of the time windows */
                }
            }
            /* The box may wait for a second vote of the same unit before it believes the first, and for a
             * third if a recording came in between. */
            if (w->voted[m.src] < w->power_since || w->t - w->voted[m.src] > 130.0) {
                w->n_voted[m.src] = 0;
            }
            const bool ahead = w->newest[m.src] < 0 || (int16_t)(m.seq - (uint16_t)w->newest[m.src]) > 0;
            must = w->n_voted[m.src] >= 2 && !a.stranger && ahead; /* one that was overtaken does not count */
            w->newest[m.src] = ahead ? m.seq : w->newest[m.src];
            if (m.type == SN_T_VOTE && m.u.vote.evidence != 0 && !a.stranger) {
                w->voted[m.src] = w->t;
                w->n_voted[m.src]++;
            }
        }
        if (!run_core(w, call_radio, (call_t){ .b = a.f, .n = SN_FRAME_LEN })) {
            continue;
        }
        if (whole && m.type == SN_T_VOTE && m.u.vote.vote == SN_VOTE_FLOW && (m.flags & SN_F_TEST) == 0) {
            w->ev[w->u[m.src].event].heard = true;
        }
        if (must && judge_frame(w, &m, w->must_flow, -8.0)) {
            w->siren_due++;
            if (!w->siren && w->due_since < 0) {
                w->due_since = w->t;
            }
        }
    }
    if (w->due_since >= 0 && w->t - w->due_since > 2.0) {
        w->siren_late++;
        if (getenv("TRACE") != NULL) {
            fprintf(stderr, "late siren t=%.1f due=%.1f on since %.1f core=%d refused=%u old=%u jumped=%u late=%u doubt=%d,%d has=%d rule=%d flow %.0f %.0f clock=%d utc_err=%.0f\n", w->t, w->due_since, w->power_since,
                    w->g->siren, w->g->refused, w->g->old_start, w->g->jumped, w->g->late, w->g->doubt[1].on, w->g->doubt[2].on, w->g->doubt[1].n,
                    w->cfg.rule, w->t - w->may_flow[1], w->t - w->may_flow[2], w->g->clock_valid, (double)gw_utc(w->g) - UTC0 - w->t);
        }
        w->due_since = -1;
    }
}

static void deliver_packets(world_t *w)
{
    for (int i = 0; i < w->n_fly;) {
        if (w->fly[i].at > w->t) {
            i++;
            continue;
        }
        const fly_t f = w->fly[i];
        w->fly[i] = w->fly[--w->n_fly];
        if (!f.down) {
            receive(w, f.link, f.b, f.n);
            continue;
        }
        bool silent;
        wmodem_t *m = &w->m[f.link];
        if (!w->power || !m->on || !m->ready || m->hung || !net_up(m, w->t, &silent)) {
            continue;
        }
        (void)run_core(w, call_packet, (call_t){ .b = f.b, .n = f.n, .link = f.link });
    }
}

static void start_event(world_t *w, event_t *e)
{
    const int other = e->first == 1 ? 2 : 1;
    const double lag = 1.0 + 20.0 * uni(&w->rng), river = 180.0 + 900.0 * uni(&w->rng);
    for (int i = 1; i <= W_UNITS; i++) {
        wunit_t *u = &w->u[i];
        const bool station = w->cfg.role[i] == GW_ROLE_STATION;
        if (e->drill ? false : station ? i != e->first && !(i == other && e->both) : !e->both) {
            continue;
        }
        u->vote_from = u->next_vote = e->drill ? w->t + i : i == e->first ? w->t : station ? w->t + lag : w->t + river + 120.0 * (i - 3);
        u->vote_to = u->vote_from + (e->drill ? 20.0 : e->lasts);
        u->event = (int)(e - w->ev);
        u->drill = e->drill;
        u->next_state = 0;
        u->stops = 0;
    }
    if (!e->drill && !w->links_perfect) {
        for (int l = 0; l < GW_LINKS; l++) {
            if (w->cfg.link[l].kind == GW_LINK_MOBILE && w->t < w->end - CALM_END_S && uni(&w->rng) < MOBILE_DIES_AFTER_ALARM) {
                const double from = w->t + 600.0 * uni(&w->rng), to = from + 3600.0 * (1.0 + 7.0 * uni(&w->rng));
                const double last = w->end - CALM_END_S;
                if (from < last) {
                    add_outage(&w->m[l], from, to < last ? to : last, uni(&w->rng) < 0.3);
                }
            }
        }
        if (w->cut_at < 1e17 && uni(&w->rng) < CUT_AFTER_ALARM && w->power) {
            w->cut_at = w->t + 60.0 * uni(&w->rng);
            w->back_at = w->cut_at + 1.0 + 119.0 * uni(&w->rng);
        }
    }
}

static void plan_cut(world_t *w)
{
    w->cut_at = w->t + expo(&w->rng, CUT_EVERY_H * 3600.0);
    w->back_at = w->cut_at + 1.0 + (CUT_MAX_S - 1.0) * uni(&w->rng);
    if (w->back_at > w->end - CALM_END_S) {
        w->cut_at = 1e17; /* no more */
    }
}

void world_run(world_t *w, double until)
{
    while (w->t < until) {
        double step = 1.0;
        for (int i = 0; i < w->n_ev; i++) {
            if (w->t >= w->ev[i].start - 1.0 && w->t < w->ev[i].start + 150.0) {
                step = 0.1;
            }
        }
        if (w->n_air > 0) {
            step = 0.1;
        }
        w->t += step;
        for (int i = 0; i < w->n_ev; i++) {
            if (w->ev[i].start > w->t - step && w->ev[i].start <= w->t) {
                start_event(w, &w->ev[i]);
            }
        }
        for (int i = 1; i <= W_UNITS; i++) {
            unit_step(w, i);
        }
        stranger_step(w);
        if (!w->power && w->t >= w->back_at) {
            power_on(w);
            if (w->power && w->cut_at > 1e17 && !w->links_perfect) {
                plan_cut(w);
            }
        }
        if (w->power && w->t >= w->cut_at) {
            if (uni(&w->rng) < CUT_IN_WRITE && w->budget < 0) {
                w->budget = (long)(uni(&w->rng) * 400.0); /* the next write is the last; the frame may be an alarm */
                w->cut_at += 60.0;
                w->back_at += 60.0;
            } else {
                power_off(w);
            }
        }
        for (int l = 0; l < GW_LINKS; l++) {
            modem_step(w, l);
        }
        deliver_frames(w);
        deliver_packets(w);
        if (w->siren && w->t - w->may_ring > w->cfg.siren_s + 3.0) {
            w->too_long++;
        }
        if (w->power) {
            bool told = false, silent;
            if (((uint64_t)(w->t * 10.0)) % 6000u < 10u) {
                for (int l = 0; l < GW_LINKS; l++) {
                    told = told || (w->m[l].ready && !w->m[l].hung && net_up(&w->m[l], w->t, &silent));
                }
            }
            (void)run_core(w, call_poll, (call_t){ .n = told });
        }
    }
}

/* ---- set-up ---- */

const char *world_set_name(int s)
{
    static const char *const n[W_SETS] = { "mobile", "mobile+nano", "mobile+iridium", "mobile+nano+iridium", "all four" };
    return n[s];
}

void world_cfg(gw_cfg_t *c, int set, int rule)
{
    static const char *const links[W_SETS] = {
        "link1=mobile\n", "link1=mobile\nlink2=nano\n", "link1=mobile\nlink3=iridium\n",
        "link1=mobile\nlink2=nano\nlink3=iridium\n", "link1=mobile\nlink2=nano\nlink3=iridium\nlink4=starlink\n" };
    static const char head[] = "radio_key=\"EXAMPLE-KEY-0000\"\nline_key=\"EXAMPLE-LINE-KEY\"\n"
        "packet_key=\"EXAMPLE-PACKET-KEY\"\nunit1=station\nunit2=station\nunit3=river\nunit4=river\nunit5=river\n";
    gw_cfg_default(c);
    if (gw_cfg_parse(c, head, sizeof head - 1) != 0 || gw_cfg_parse(c, links[set], strlen(links[set])) != 0) {
        abort();
    }
    c->rule = (uint8_t)rule;
    if (gw_cfg_problem(c) != NULL) {
        abort();
    }
}

static void touch(void *p, size_t n)
{
    volatile uint8_t *v = p;
    for (size_t i = 0; i < n; i += 512) {
        v[i] = 1;
        v[i] = 0;
    }
}

world_t *world_new(uint64_t seed, const gw_cfg_t *cfg, uint32_t sectors)
{
    world_t *w = calloc(1, sizeof *w);
    if (w == NULL || (w->g = calloc(1, sizeof *w->g)) == NULL || (w->flash = malloc(sectors * GW_SECTOR)) == NULL ||
        (w->seen = calloc(1, W_IDS)) == NULL || (w->made = calloc(W_IDS, sizeof *w->made)) == NULL) {
        abort();
    }
    /* touch every page now, so that growth seen later is real growth */
    touch(w, sizeof *w);
    touch(w->g, sizeof *w->g);
    touch(w->seen, W_IDS);
    touch(w->made, W_IDS * sizeof *w->made);
    touch(spare, sizeof spare);
    w->flaky = true;
    w->rng.s = seed * 1000003u + 99u;
    w->cfg = *cfg;
    w->mv = 13000;
    w->end = 1e18;
    w->chip_ppm = CLOCK_PPM * (2.0 * uni(&w->rng) - 1.0);
    memset(w->flash, 0xFF, sectors * GW_SECTOR);
    w->hal = (gw_hal_t){ .ctx = w, .millis = h_millis, .clock_get = h_clock, .clock_set = h_clock_set,
        .random32 = h_random, .battery_mv = h_mv, .temp_c = h_temp, .siren = h_siren, .flash_sectors = sectors,
        .flash_read = h_read, .flash_program = h_program, .flash_erase = h_erase, .radio_airtime_ms = h_air,
        .radio_busy = h_busy, .radio_send = h_send, .link_power = h_link_power, .link_state = h_link_state,
        .link_send = h_link_send };
    w->budget = -1;
    w->cut_at = 1e18;
    w->next_replay = w->next_forged = 0;
    w->stranger = true;
    w->may_ring = w->due_since = w->first_call = -1;
    for (int i = 0; i <= W_UNITS; i++) {
        w->u[i] = (wunit_t){ .alive = i > 0, .dies = -1, .boot = (uint16_t)(1 + (int)(uni(&w->rng) * 40)),
                             .seq = (uint16_t)next(&w->rng), .next_health = 600.0 * uni(&w->rng), .vote_from = -1 };
        w->newest[i] = -1;
        w->voted[i] = w->may_flow[i] = w->must_flow[i] = w->silent_at[i] = -1;
    }
    w->back_at = 0; /* power comes on in the first step */
    return w;
}

void world_free(world_t *w)
{
    free(w->g);
    free(w->flash);
    free(w->seen);
    free(w->made);
    free(w);
}
