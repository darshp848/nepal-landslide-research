#include "hs_node.h"

#include <string.h>

#define GEO_FAULTS (SN_FAULT_ADC | SN_FAULT_GEO_OPEN | SN_FAULT_GEO_SHORT | SN_FAULT_GEO_STUCK | SN_FAULT_GEO_NOISY)
#define NVM_DAY(day) ((unsigned)((day) % HS_DAY_SLOTS))

static bool due(uint32_t now, uint32_t when)
{
    return (int32_t)(now - when) >= 0;
}

static uint16_t to_dums(uint32_t steps)
{
    const uint32_t v = hs_to_nm(steps) / 100u; /* nm/s to 0.1 um/s */
    return v > 65534u ? 65534u : (uint16_t)v;
}

static uint8_t flags(const hs_node_t *n)
{
    /* SN_F_LEVEL_OK stays clear: there is no radar here. Gateways then show "sensor B missing". */
    return (uint8_t)(((n->faults & GEO_FAULTS) == 0 ? SN_F_SEIS_OK : 0u) |
                     (n->det.learning ? SN_F_LEARNING : 0u) |
                     (n->hal->battery_mv(n->hal->ctx) < HS_BATT_LOW_MV ? SN_F_BATT_LOW : 0u) |
                     (n->det.clipped ? SN_F_CLIPPED : 0u));
}

static void blank(const hs_node_t *n, sn_msg_t *m, uint8_t type)
{
    memset(m, 0, sizeof *m);
    m->type = type;
    m->flags = flags(n);
}

static void receiver_update(hs_node_t *n)
{
    const sn_rx_mode_t want = n->off ? SN_RX_OFF : n->fast || n->watch ? SN_RX_CONTINUOUS : SN_RX_DUTY;
    if (want != n->rx_mode) {
        n->rx_mode = want;
        n->hal->radio_rx_mode(n->hal->ctx, want);
    }
}

static void listen_for(hs_node_t *n, uint32_t ms)
{
    n->fast = true;
    n->fast_until_ms = n->now + ms;
    receiver_update(n);
}

/* ---- second station ---- */

static bool partner_alive(const hs_node_t *n)
{
    /* A partner that talks but cannot feel has no vote to miss. */
    return n->cfg.partner != 0 && n->partner.heard && n->partner.fit && n->now - n->partner.heard_ms < HS_PARTNER_DEAD_MS;
}

static bool near(uint32_t a, uint32_t b)
{
    const int32_t d = (int32_t)(a - b);
    return (uint32_t)(d < 0 ? -d : d) <= HS_PAIR_WINDOW_MS;
}

static bool agree(const hs_node_t *n)
{
    const hs_partner_t *p = &n->partner;
    if (!n->voting || n->cfg.partner == 0 || !(p->collapse || (HS_PAIR_SUSPECT != 0 && p->loud)) ||
        n->now - p->said_ms > HS_PAIR_REMEMBER_MS) {
        return false;
    }
    /* While an earlier alarm is still being repeated, the newest shaking counts as well. */
    return near(p->onset_ms, n->onset_ms) || (n->loud && near(p->onset_ms, n->loud_onset_ms));
}

/* ---- messages ---- */

static void send_health(hs_node_t *n, bool goodbye)
{
    sn_msg_t m;
    blank(n, &m, SN_T_HEALTH);
    m.flags = (uint8_t)(m.flags | (goodbye ? SN_F_SHUTDOWN : 0u));
    m.u.health.faults = n->faults;
    m.u.health.batt_mv = n->hal->battery_mv(n->hal->ctx);
    m.u.health.temp_c = n->hal->temp_c(n->hal->ctx);
    m.u.health.peers = partner_alive(n) ? (uint8_t)(1u << (n->cfg.partner - 1u)) : 0u;
    m.u.health.background_dums = to_dums(n->det.background);
    m.u.health.distance_cm = SN_NONE_U16;
    m.u.health.uptime_h = (uint16_t)(n->uptime_s / 3600u);
    const uint32_t next = n->watch && n->watch_until_ms - n->now > 4u * HS_WATCH_HEALTH_MS ? HS_WATCH_HEALTH_MS : HS_HEALTH_MS;
    m.u.health.next_s = (uint16_t)(next / 1000u);
    m.u.health.fw_major = HS_FW_MAJOR;
    m.u.health.fw_minor = HS_FW_MINOR;
    sn_link_send(&n->link, &m, !n->watch || goodbye, NULL, n->now);
    /* Two seconds early: waiting for a free channel must not make the promise late. */
    n->health_due_ms = n->now + (n->watch ? HS_WATCH_HEALTH_MS : HS_HEALTH_MS) - 2000u;
}

static void send_vote(hs_node_t *n, sn_vote_t vote, uint8_t evidence, uint32_t onset_ms, bool wake)
{
    sn_msg_t m;
    blank(n, &m, SN_T_VOTE);
    m.flags = (uint8_t)(m.flags | (n->cfg.listen_only ? SN_F_TEST : 0u));
    m.u.vote.vote = (uint8_t)vote;
    m.u.vote.evidence = evidence;
    m.u.vote.rms_dums = to_dums(n->det.running && n->det.peak > n->det.rms ? n->det.peak : n->det.rms);
    m.u.vote.background_dums = to_dums(n->det.background);
    m.u.vote.distance_cm = SN_NONE_U16;
    m.u.vote.duration_s = (uint16_t)((n->now - onset_ms) / 1000u);
    const sn_when_t when = { .has_onset = evidence != 0, .onset_ms = onset_ms };
    sn_link_send(&n->link, &m, wake, &when, n->now);
}

/* What the station concludes. ALARM, which river units pass on to their sirens, only if two agree. */
static void send_state(hs_node_t *n, bool drill, bool wake)
{
    const uint8_t own = (uint8_t)(1u << (n->cfg.unit - 1u));
    const uint8_t other = n->cfg.partner != 0 ? (uint8_t)(1u << (n->cfg.partner - 1u)) : 0u;
    sn_msg_t m;
    blank(n, &m, SN_T_STATE);
    m.u.state.speed_dmps = SN_NONE_U16;
    m.u.state.alive_mask = (uint8_t)(own | (partner_alive(n) ? other : 0u));
    if (drill) {
        m.flags |= SN_F_TEST;
        m.u.state.state = SN_ALARM;
        m.u.state.reason = SN_R_AGREE;
        sn_link_send(&n->link, &m, true, NULL, n->now);
        return;
    }
    m.flags = (uint8_t)(m.flags | (n->cfg.listen_only ? SN_F_TEST : 0u));
    m.u.state.state = n->agreed ? SN_ALARM : n->voting ? SN_WATCH : SN_NORMAL;
    m.u.state.reason = n->agreed            ? SN_R_AGREE
                       : !n->voting         ? SN_R_NONE
                       : partner_alive(n)   ? SN_R_SINGLE : SN_R_SINGLE_ALONE;
    m.u.state.flow_mask = (uint8_t)((n->voting ? own : 0u) | (n->agreed && n->partner.collapse ? other : 0u));
    m.u.state.suspect_mask = n->agreed && !n->partner.collapse ? other : 0u;
    m.u.state.max_rms_dums = to_dums(n->det.peak);
    const sn_when_t when = { .has_onset = n->voting, .onset_ms = n->onset_ms };
    sn_link_send(&n->link, &m, wake, &when, n->now);
    n->state_due_ms = n->now + (n->now - n->voted_ms < 120000u ? 10000u : 60000u);
}

static void send_test(hs_node_t *n)
{
    sn_msg_t m;
    blank(n, &m, SN_T_TEST);
    m.u.test.faults = n->faults;
    m.u.test.passed = n->faults == 0 ? 1u : 0u;
    m.u.test.coil_ohm = n->coil_ohm;
    m.u.test.ring_dmv = n->ring_dmv;
    m.u.test.distance_cm = SN_NONE_U16;
    m.u.test.batt_mv = n->hal->battery_mv(n->hal->ctx);
    sn_link_send(&n->link, &m, false, NULL, n->now);
}

/* ---- geophone ---- */

/* Once a day: a current of 50 uA shows the resistance of the coil and pushes the mass aside;
 * switched off, the mass must swing. */
#define COIL_AVG 15u
#define COIL_SETTLE 42u
#define COIL_RING (HS_SPS - 2u * COIL_AVG - COIL_SETTLE) /* one second in all; long enough for the swing to die */
#define COIL_NOISE (HS_COIL_OHM * 1000000u / 610u / 20u) /* a twentieth of the step that is measured */
#define COIL_AGAIN_MS 60000u

static void coil_step(hs_node_t *n, int32_t code)
{
    n->coil_n++;
    if (n->coil == HS_COIL_ZERO) {
        n->coil_sum += code;
        n->coil_lo = n->coil_n == 1u || code < n->coil_lo ? code : n->coil_lo;
        n->coil_hi = n->coil_n == 1u || code > n->coil_hi ? code : n->coil_hi;
        if (n->coil_n == COIL_AVG && (uint32_t)(n->coil_hi - n->coil_lo) > COIL_NOISE) {
            n->coil = HS_COIL_IDLE; /* the ground shakes too much for a test: later */
            n->coil_due_ms = n->now + COIL_AGAIN_MS;
            hs_detect_restart(&n->det);
        } else if (n->coil_n == COIL_AVG) {
            n->coil_zero = (int32_t)(n->coil_sum / (int32_t)COIL_AVG);
            n->coil_sum = 0;
            n->coil_n = 0;
            n->coil = HS_COIL_ON;
            (void)sn_ads1220_set_idac(n->hal, SN_IDAC_50UA);
        }
    } else if (n->coil == HS_COIL_ON) {
        n->coil_sum += n->coil_n > COIL_SETTLE ? code : 0;
        if (n->coil_n == COIL_SETTLE + COIL_AVG) {
            n->coil_on = (int32_t)(n->coil_sum / (int32_t)COIL_AVG);
            n->coil_n = 0;
            n->coil_swing = 0;
            n->coil = HS_COIL_RING;
            (void)sn_ads1220_set_idac(n->hal, SN_IDAC_OFF);
        }
    } else {
        const int32_t d = code > n->coil_zero ? code - n->coil_zero : n->coil_zero - code;
        if (n->coil_n >= 2u && d > n->coil_swing) { /* the first result straddles the switching */
            n->coil_swing = d;
        }
        if (n->coil_n == COIL_RING) {
            const int64_t dc = (int64_t)n->coil_on - n->coil_zero;
            const uint64_t ohm = (uint64_t)(dc < 0 ? -dc : dc) * 610u / 1000000u; /* 30.52 nV / 50 uA */
            const uint64_t dmv = (uint64_t)(uint32_t)n->coil_swing * 3052u / 10000000u;
            n->coil_ohm = ohm > 65535u ? 65535u : (uint16_t)ohm;
            n->ring_dmv = dmv > 65535u ? 65535u : (uint16_t)dmv;
            const uint8_t bad = ohm > HS_COIL_OHM * 2u        ? SN_FAULT_GEO_OPEN
                         : ohm < HS_COIL_OHM / 2u      ? SN_FAULT_GEO_SHORT
                         : dmv < HS_RING_MIN_DMV       ? SN_FAULT_GEO_STUCK : 0u;
            n->coil_bad = (uint8_t)(bad == 0 ? 0u : n->coil_bad < 3u ? n->coil_bad + 1u : 3u);
            /* One bad test can be a tremor. Three in a row are a fault; then keep trying every minute. */
            if (bad == 0 || n->coil_bad == 3u) {
                n->faults &= (uint8_t)~(SN_FAULT_GEO_OPEN | SN_FAULT_GEO_SHORT | SN_FAULT_GEO_STUCK);
                n->faults |= bad;
            }
            n->coil = HS_COIL_IDLE;
            n->coil_due_ms = n->now + (bad == 0 ? HS_COIL_TEST_MS : COIL_AGAIN_MS);
            hs_detect_restart(&n->det);
            if (n->test_wanted && (bad == 0 || n->coil_bad == 3u)) {
                n->test_wanted = false;
                n->test_left = 2;
                n->test_due_ms = n->now;
            }
        }
    }
}

static void decide(hs_node_t *n)
{
    const hs_detect_t *d = &n->det;
    if (d->day_done && n->store != NULL) {
        const hs_day_t *day = hs_detect_yesterday(d);
        (void)n->store->write(n->store->ctx, NVM_DAY(day->day), day, sizeof *day);
    }
    if (d->running && d->loud_s >= 3u) {
        sn_rec_trigger(&n->rec, 30);
    }
    if ((n->faults & GEO_FAULTS) != 0) {
        return;
    }
    const uint32_t onset = n->now - (d->t - d->onset) * 1000u;
    if (d->loud_enough) {
        n->loud = true;
        n->loud_ms = n->now;
        n->loud_onset_ms = onset;
    }
    if (d->collapse) {
        n->met_ms = n->now;
    }
    n->alarms += d->alarm ? 1u : 0u;
    /* The detector counts shaking within ten minutes as one alarm. The radio may not: the small fall
     * before the big one must not swallow it. Every episode that meets the rule is voted on afresh. */
    if (d->collapse && !(n->reported && n->reported_t == d->onset)) {
        n->reported = true;
        n->reported_t = d->onset;
        n->decided_ms = n->now;
        n->onset_ms = onset;
        n->voting = true;
        n->voted_ms = n->now;
        n->votes_sent = 0;
        n->vote_due_ms = n->now;
    }
}

/* Only at the end of a detector second, so that the test costs one second and not parts of three. */
static void coil_start(hs_node_t *n)
{
    if (due(n->now, n->coil_due_ms) && !n->voting && !n->det.running) {
        n->coil = HS_COIL_ZERO;
        n->coil_n = 0;
        n->coil_sum = 0;
    }
}

void hs_node_on_sample(hs_node_t *n)
{
    if (n->off) {
        return;
    }
    const int32_t code = sn_ads1220_read(n->hal);
    n->now = n->hal->millis(n->hal->ctx);
    n->samples++;
    n->same_codes = code == n->last_code ? n->same_codes + 1u : 0u;
    n->last_code = code;
    if (n->coil != HS_COIL_IDLE) {
        coil_step(n, code);
        return;
    }
    sn_rec_push(&n->rec, code, n->now);
    if (hs_detect_push(&n->det, code)) {
        decide(n);
        coil_start(n);
    }
}

static void supervise_geophone(hs_node_t *n)
{
    const bool silent = n->samples - n->tick_samples < HS_SPS / 2u;
    n->tick_samples = n->samples;
    if (silent || n->same_codes >= HS_SPS) {
        if ((n->faults & SN_FAULT_ADC) == 0) {
            n->faults |= SN_FAULT_ADC;
            n->adc_retry_ms = n->now;
            n->coil = HS_COIL_IDLE;
            hs_detect_restart(&n->det);
        }
        if (due(n->now, n->adc_retry_ms)) {
            (void)sn_ads1220_start(n->hal);
            n->adc_retry_ms = n->now + 60000u;
        }
    } else if ((n->faults & SN_FAULT_ADC) != 0) {
        n->faults &= (uint8_t)~SN_FAULT_ADC;
        n->coil_due_ms = n->now; /* prove the sensor before trusting it again */
    }
    if (!n->det.learning && hs_to_nm(n->det.background) > HS_BG_MAX_NM) {
        n->faults |= SN_FAULT_GEO_NOISY;
    } else {
        n->faults &= (uint8_t)~SN_FAULT_GEO_NOISY;
    }
}

/* ---- battery: as in the river unit, three goodbyes, then sleep until the sun has done its work ---- */

static void battery_poll(hs_node_t *n)
{
    const uint16_t mv = n->hal->battery_mv(n->hal->ctx);
    if (n->off) {
        n->batt_full_s = mv >= HS_BATT_ON_MV ? n->batt_full_s + 1u : 0u;
        return;
    }
    if (mv >= HS_BATT_OFF_MV || n->voting) {
        n->batt_empty_s = 0;
        n->goodbyes = 0;
        return;
    }
    n->batt_empty_s++;
    if (n->batt_empty_s < 60u + n->goodbyes * 10u) {
        return;
    }
    if (n->goodbyes < 3u) {
        send_health(n, true);
        n->goodbyes++;
    } else if (!sn_link_pending(&n->link)) {
        n->off = true;
        n->watch = n->fast = false;
        n->batt_full_s = 0;
        n->hal->pin_set(n->hal->ctx, SN_PIN_ALARM_OUT, false);
        sn_ads1220_sleep(n->hal);
        receiver_update(n);
    }
}

/* ---- every pass: an alarm does not wait for the next whole second ---- */

static void report(hs_node_t *n)
{
    n->agreed = n->agreed ? n->voting : agree(n);
    if (n->voting && due(n->now, n->vote_due_ms)) {
        const uint8_t e = (uint8_t)(SN_E_SHAKE | HS_E_COLLAPSE);
        if (n->now - n->met_ms > HS_VOTE_FAST_FOR_MS) { /* ten minutes after the rule was last met */
            n->voting = false;
            n->clear_left = 3;
            n->vote_due_ms = n->now;
            send_state(n, false, false);
        } else {
            const bool first = n->votes_sent == 0;
            send_vote(n, SN_VOTE_FLOW, e, n->onset_ms, n->votes_sent < 2u || n->votes_sent % 12u == 0u);
            n->votes_sent = (uint8_t)(n->votes_sent < 252u ? n->votes_sent + 1u : 241u);
            if (first) {
                send_state(n, false, false);
            }
            const bool early = n->now - n->voted_ms < HS_VOTE_FAST_FOR_MS;
            n->vote_due_ms = n->now + (early ? HS_VOTE_FAST_MS : HS_VOTE_SLOW_MS);
            listen_for(n, 2u * HS_VOTE_SLOW_MS);
        }
    } else if (!n->voting && n->clear_left > 0 && due(n->now, n->vote_due_ms)) {
        send_vote(n, SN_VOTE_NONE, 0, n->now, false); /* "it is over", so that silence is not read as loss */
        n->clear_left--;
        n->vote_due_ms = n->now + HS_VOTE_FAST_MS;
    }
    if (n->answer_due && !n->voting) {
        send_vote(n, SN_VOTE_SUSPECT, SN_E_SHAKE, n->loud_onset_ms, false);
        n->clear_left = 1; /* one "it is over" later */
        n->vote_due_ms = n->now + HS_VOTE_SLOW_MS;
    }
    n->answer_due = false;
    if (n->agreed != n->told_agreed) {
        n->told_agreed = n->agreed;
        n->hal->pin_set(n->hal->ctx, SN_PIN_ALARM_OUT, n->agreed && !n->cfg.listen_only);
        if (n->agreed) {
            send_state(n, false, true);
        }
    } else if (n->voting && due(n->now, n->state_due_ms)) {
        send_state(n, false, false);
    }
}

/* Is the first message of an alarm still waiting to leave? */
static bool urgent(const hs_node_t *n)
{
    for (unsigned i = 0; n->voting && n->votes_sent == 1u && i < SN_TXQ; i++) {
        if (n->link.q[i].used && !n->link.q[i].raw && n->link.q[i].msg.type == SN_T_VOTE) {
            return true;
        }
    }
    return false;
}

static void tick(hs_node_t *n)
{
    n->uptime_s++;
    supervise_geophone(n);
    if (n->partner.heard && n->now - n->partner.heard_ms >= HS_PARTNER_DEAD_MS) {
        n->partner.heard = false; /* or it would seem alive again when the clock comes round */
    }
    if (n->loud && n->now - n->loud_ms > HS_PAIR_REMEMBER_MS) {
        n->loud = false;
    }
    if (n->watch && due(n->now, n->watch_until_ms)) {
        n->watch = false;
        n->health_due_ms = n->now;
    }
    if (n->fast && due(n->now, n->fast_until_ms)) {
        n->fast = false;
    }
    receiver_update(n);
    if (n->test_left > 0 && due(n->now, n->test_due_ms)) {
        send_test(n);
        n->test_left--;
        n->test_due_ms = n->now + 10000u;
    }
    if (n->rec.failed) {
        n->faults |= SN_FAULT_FLASH;
    }
    if (due(n->now, n->health_due_ms) || n->faults != n->told_faults) {
        n->told_faults = n->faults;
        send_health(n, false);
    }
    battery_poll(n);
}

static void command(hs_node_t *n, const sn_msg_t *m)
{
    if (m->src != SN_GATEWAY_ID || (m->u.command.dst != n->cfg.unit && m->u.command.dst != SN_UNIT_ALL)) {
        return;
    }
    switch (m->u.command.cmd) {
    case SN_CMD_PING:
        send_health(n, false);
        break;
    case SN_CMD_SELFTEST:
        n->test_wanted = true;
        n->coil_due_ms = n->now;
        if ((n->faults & SN_FAULT_ADC) != 0) {
            n->test_wanted = false;
            n->test_left = 2;
            n->test_due_ms = n->now;
        }
        break;
    case SN_CMD_DRILL:
        send_state(n, true, true);
        break;
    case SN_CMD_CANCEL:
        if (n->voting) {
            n->voting = n->agreed = false; /* this shaking only: the next episode votes again */
            n->clear_left = 3;
            n->vote_due_ms = n->now;
        }
        n->partner.collapse = n->partner.loud = false;
        break;
    case SN_CMD_WATCH:
        n->watch = true;
        n->watch_until_ms = n->now + HS_WATCH_MS;
        n->health_due_ms = n->now;
        receiver_update(n);
        break;
    default:
        break;
    }
}

void hs_node_on_rx(hs_node_t *n, const uint8_t *buf, int len)
{
    sn_msg_t m;
    n->now = n->hal->millis(n->hal->ctx);
    if (n->off || !sn_link_receive(&n->link, buf, len, &m, n->now)) {
        return;
    }
    if (m.type == SN_T_COMMAND) {
        command(n, &m);
        return;
    }
    if (n->cfg.partner == 0 || m.src != n->cfg.partner) {
        return;
    }
    n->partner.heard = (m.flags & SN_F_SHUTDOWN) == 0;
    n->partner.heard_ms = n->now;
    n->partner.fit = (m.flags & SN_F_SEIS_OK) != 0 && (m.flags & SN_F_LEARNING) == 0;
    if ((m.flags & SN_F_TEST) != 0 && !n->cfg.listen_only) {
        return;
    }
    if (m.type == SN_T_STATE && m.u.state.state == SN_ALARM && (m.u.state.flow_mask & (1u << (n->cfg.unit - 1u))) != 0) {
        n->agreed = n->agreed || n->voting; /* it has counted our vote */
    }
    if (m.type != SN_T_VOTE) {
        return;
    }
    const bool shaken = (m.u.vote.evidence & SN_E_SHAKE) != 0 && m.u.vote.onset_ago_ds != SN_NONE_U16;
    n->partner.collapse = shaken && m.u.vote.vote == SN_VOTE_FLOW && (m.u.vote.evidence & HS_E_COLLAPSE) != 0;
    n->partner.loud = shaken;
    if (shaken) {
        n->partner.said_ms = n->now;
        n->partner.onset_ms = n->now - m.u.vote.onset_ago_ds * 100u;
        n->answer_due = n->partner.collapse && n->loud;
        listen_for(n, 2u * HS_VOTE_SLOW_MS);
    }
}

void hs_node_poll(hs_node_t *n)
{
    n->now = n->hal->millis(n->hal->ctx);
    n->hal->watchdog_kick(n->hal->ctx);
    const bool second = due(n->now, n->tick_ms);
    if (second) {
        n->tick_ms += 1000u;
        if (due(n->now, n->tick_ms)) {
            n->tick_ms = n->now + 1000u;
        }
    }
    if (n->off) {
        if (second) {
            battery_poll(n);
            if (n->batt_full_s >= 600u) {
                const hs_cfg_t cfg = n->cfg;
                hs_node_init(n, n->hal, n->store, &cfg);
            }
        }
        return;
    }
    report(n);
    if (second) {
        tick(n);
    }
    /* sn_link steps back by up to a second each time the channel is busy, which is fair but slow.
     * The first message of an alarm waits right at the door instead. */
    if (urgent(n) && n->hal->radio_busy(n->hal->ctx)) {
        return;
    }
    sn_link_poll(&n->link, n->now);
}

void hs_node_init(hs_node_t *n, const sn_hal_t *hal, const hs_store_t *store, const hs_cfg_t *cfg)
{
    const hs_cfg_t c = *cfg;
    memset(n, 0, sizeof *n);
    n->hal = hal;
    n->store = store;
    n->cfg = c;
    n->now = hal->millis(hal->ctx);
    hs_detect_init(&n->det);
    if (store != NULL) {
        hs_day_t day;
        bool any = false;
        for (unsigned i = 0; i < HS_DAY_SLOTS; i++) {
            any = (store->read(store->ctx, i, &day, sizeof day) && hs_detect_restore(&n->det, &day)) || any;
        }
        if (any) {
            hs_detect_restored(&n->det);
        }
    }
    sn_link_init(&n->link, hal, c.net, c.unit, n->cfg.key, HS_HOPS, true);
    sn_rec_init(&n->rec, hal, c.unit, n->link.nvm.boot);
    n->tick_ms = n->now + 1000u;
    n->coil_due_ms = n->now + 10000u;
    n->health_due_ms = n->now + 20000u + c.unit * 3000u;
    hal->pin_set(hal->ctx, SN_PIN_ALARM_OUT, false);
    hal->pin_set(hal->ctx, SN_PIN_RADAR_POWER, false);
    n->rx_mode = SN_RX_DUTY;
    hal->radio_rx_mode(hal->ctx, SN_RX_DUTY);
    if (!sn_ads1220_start(hal)) {
        n->faults |= SN_FAULT_ADC;
        n->adc_retry_ms = n->now + 60000u;
    }
}
