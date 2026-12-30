/* Made-up signals and faults. Whether the idea works on real ones is for replay/ to show. */
#include <math.h>
#include <stdio.h>
#include <string.h>

#include "hs_sim.h"
#include "sn_node.h"
#include "sn_site.h"

static int checks, failed;
#define CHECK(c) do { checks++; if (!(c)) { failed++; printf("FAILED %s:%d  %s\n", __func__, __LINE__, #c); } } while (0)

static const uint8_t KEY[] = "EXAMPLE-KEY-0000";

/* ---- signals: white noise whose strength follows an envelope, in um/s within the band ---- */

typedef double (*envelope_t)(double t);
static double quiet(double t) { (void)t; return 0.1; }
/* Grows over ten seconds, stays for forty, fades. */
static double collapse(double t) { return t < 0 ? 0.1 : t < 10 ? 0.1 * exp(t * 0.6) : t < 50 ? 40 : 40 * exp(-(t - 50) / 10) + 0.1; }
/* Two sharp waves, then a tail. */
static double quake(double t) { return t < 0 ? 0.1 : t < 6 ? 12 : 0.1 + 50 * exp(-(t - 6) / 12); }
/* The same shape, but so long that its top lasts: must be let through late. */
static double long_quake(double t) { return t < 0 ? 0.1 : t < 6 ? 30 : 0.1 + 60 * exp(-(t - 6) / 60); }
static double knock(double t) { return t >= 0 && t < 2 ? 80 : 0.1; }
static double truck(double t) { return 0.1 + 3 * exp(-t * t / 18); }
static double storm(double t) { return t < 0 ? 0.1 : 0.1 * exp((t < 3600 ? t : 3600) / 900); }
static double machine(double t) { return t < 0 ? 0.1 : 5; }

static double twice(double t) { return t < -200 ? collapse(t + 300) : collapse(t); }

static int32_t code_for(sim_t *s, double um_s)
{
    /* 1 to 12 Hz holds about 0.35 of white noise at 175 a second; one code is 1.06 nm/s. */
    return (int32_t)(sim_normal(s) * um_s * 1000.0 / 1.0597 / 0.35);
}

typedef struct {
    sim_t sim;
    hs_node_t node;
    uint64_t i;
} station_t;

static void station_init(station_t *s, uint8_t unit, uint8_t partner, uint32_t seed)
{
    hs_cfg_t cfg = { .net = 1, .unit = unit, .partner = partner };
    memcpy(cfg.key, KEY, 16);
    sim_init(&s->sim, seed);
    hs_node_init(&s->node, &s->sim.hal, &s->sim.store, &cfg);
    s->i = 0;
}

static void sample(station_t *s, double um_s)
{
    s->i++;
    s->sim.ms = 1000u + s->i * 1000u / 175u;
    s->sim.code = code_for(&s->sim, um_s);
    if (!s->sim.adc_dead) {
        hs_node_on_sample(&s->node);
    }
    hs_node_poll(&s->node);
}

static void run(station_t *s, envelope_t e, double from, double to)
{
    for (double t = from; t < to; t += 1.0 / 175) {
        sample(s, e(t));
    }
}

/* ---- detector ---- */

static int alarms_of(envelope_t e, double seconds, uint32_t *when, uint32_t seed)
{
    static hs_detect_t d;
    sim_t s;
    int n = 0;
    sim_init(&s, seed);
    hs_detect_init(&d);
    for (double t = -1200; t < seconds; t += 1.0 / 175) {
        if (hs_detect_push(&d, code_for(&s, e(t))) && d.alarm) {
            n++;
            *when = d.t - 1200u;
        }
    }
    return n;
}

static void test_shapes(void)
{
    uint32_t w = 0;
    CHECK(alarms_of(collapse, 200, &w, 1) == 1 && w >= 15 && w <= 32);
    CHECK(alarms_of(quiet, 3600, &w, 2) == 0);
    CHECK(alarms_of(quake, 200, &w, 3) == 0);
    CHECK(alarms_of(long_quake, 400, &w, 4) == 1 && w >= 30);
    CHECK(alarms_of(knock, 200, &w, 5) == 0);
    CHECK(alarms_of(truck, 200, &w, 6) == 0);
    CHECK(alarms_of(storm, 7200, &w, 7) == 0);
    /* A machine that starts in one second is quake-shaped, then let through; it must not repeat for ever. */
    CHECK(alarms_of(machine, 20000, &w, 8) <= 2);
}

static void test_history(void)
{
    static hs_detect_t d, e;
    sim_t s;
    sim_init(&s, 9);
    hs_detect_init(&d);
    hs_detect_init(&e);
    for (uint32_t day = 0; day < 33; day++) { /* the filters are skipped: a minute at a time */
        for (uint32_t m = 0; m < 1440; m++) {
            d.minute_sum = 0;
            for (int k = 0; k < 60; k++) {
                d.sum = 0;
                d.n = HS_SPS - 1;
                d.hp = d.lp = (sn_biquad_t){ 0 };
                d.sum = (uint64_t)(1000 + day * 100) * (1000 + day * 100) * HS_SPS;
                (void)hs_detect_push(&d, 0);
            }
            if (d.day_done) {
                hs_day_t copy = *hs_detect_yesterday(&d);
                CHECK(copy.day == day && copy.minutes == 1440);
                CHECK(hs_detect_restore(&e, &copy));
                copy.bin[5]++;
                CHECK(!hs_detect_restore(&e, &copy)); /* damaged: refused */
            }
        }
    }
    CHECK(d.history == 30u * 1440u); /* the oldest days have gone */
    hs_detect_restored(&e);
    CHECK(e.background == d.background && e.history == d.history && e.today == 33);
    CHECK(d.background > 2300 && d.background < 2950); /* median of days 3 to 32: 2750 */
}

/* ---- one station ---- */

static const sn_msg_t *last_of(const station_t *s, uint8_t type, sn_msg_t *m, uint64_t *end)
{
    for (uint32_t k = s->sim.frames; k > 0 && s->sim.frames - k < SIM_FRAMES; k--) {
        const sim_frame_t *f = &s->sim.frame[(k - 1) % SIM_FRAMES];
        if (sn_msg_decode(f->b, SN_FRAME_LEN, KEY, m) && m->type == type) {
            *end = f->end_ms;
            return m;
        }
    }
    return NULL;
}

static void test_alone(void)
{
    static station_t s;
    sn_msg_t m;
    uint64_t end;
    station_init(&s, 7, 0, 11);
    run(&s, quiet, -1300, 0);
    CHECK(s.node.faults == 0 && s.node.coil_ohm > 330 && s.node.coil_ohm < 420 && s.node.ring_dmv > 400);
    CHECK(last_of(&s, SN_T_HEALTH, &m, &end) && m.flags == SN_F_SEIS_OK && m.u.health.next_s == 600);
    CHECK(!last_of(&s, SN_T_VOTE, &m, &end));
    run(&s, collapse, 0, 60);
    CHECK(s.node.alarms == 1);
    CHECK(last_of(&s, SN_T_VOTE, &m, &end) && m.u.vote.vote == SN_VOTE_FLOW &&
          m.u.vote.evidence == (SN_E_SHAKE | HS_E_COLLAPSE) && m.u.vote.rms_dums > 300);
    /* "Began so long ago" must fit the true start: loud from about 4 s on. */
    const double began = (double)(end - m.u.vote.onset_ago_ds * 100u - 1000u) / 1000.0 - 1300;
    CHECK(began > 2 && began < 9);
    CHECK(last_of(&s, SN_T_STATE, &m, &end) && m.u.state.state == SN_WATCH && m.u.state.reason == SN_R_SINGLE_ALONE);
    CHECK(!s.sim.siren && s.sim.rx == SN_RX_CONTINUOUS && s.sim.pages > 0);
    run(&s, quiet, 0, 1500);
    CHECK(!s.node.voting && s.sim.rx == SN_RX_DUTY && s.node.alarms == 1);
    CHECK(last_of(&s, SN_T_VOTE, &m, &end) && m.u.vote.vote == SN_VOTE_NONE && m.u.vote.evidence == 0);
}

/* Pass mark M3: 1,000 collapses go through the detector while others keep the channel busy 20 % of
 * the time and a river unit's frames wait to be passed on. Timed from the second in which the rule is met. */
static void test_latency(void)
{
    static station_t s;
    static sim_t other;
    static sn_link_t river;
    uint32_t worst = 0, sum = 0, missing = 0;
    const int trials = 1000;
    station_init(&s, 7, 0, 21);
    run(&s, quiet, -700, 0);
    static hs_day_t calm[HS_DAY_SLOTS];
    memcpy(calm, s.node.det.day, sizeof calm);
    const uint32_t usual = s.node.det.background;
    sim_init(&other, 22);
    sn_link_init(&river, &other.hal, 1, 2, KEY, 2, false);
    s.sim.busy_share = 0.2;
    s.sim.busy_to = s.sim.ms;
    for (int k = 0; k < trials; k++) {
        const uint32_t before = s.sim.frames;
        uint64_t decided = 0, sent = 0;
        uint32_t f = before;
        /* The noise of the last minutes is not the subject here: start each trial from a quiet one. */
        memset(s.node.det.recent, 0, sizeof s.node.det.recent);
        s.node.det.recent_mid = 0;
        memcpy(s.node.det.day, calm, sizeof calm);
        s.node.det.background = usual;
        const double length = 42 + 5 * sim_uniform(&s.sim), relay_at = 14 + 14 * sim_uniform(&s.sim);
        bool relayed = false;
        for (double t = 0; t < length + 24; t += 1.0 / 175) {
            sample(&s, t < length ? collapse(t) : 0.1);
            if (decided == 0 && s.node.det.collapse) {
                decided = s.sim.ms;
            }
            if (!relayed && t > relay_at) {
                sn_msg_t m = { .type = SN_T_HEALTH };
                relayed = true;
                other.ms += 5000;
                sn_link_send(&river, &m, true, NULL, (uint32_t)other.ms);
                other.ms += 5000;
                sn_link_poll(&river, (uint32_t)other.ms);
                hs_node_on_rx(&s.node, other.frame[(other.frames - 1) % SIM_FRAMES].b, SN_FRAME_LEN);
            }
            for (; f != s.sim.frames; f++) {
                sn_msg_t m;
                const sim_frame_t *x = &s.sim.frame[f % SIM_FRAMES];
                if (decided != 0 && sent == 0 && sn_msg_decode(x->b, SN_FRAME_LEN, KEY, &m) && m.src == 7 &&
                    m.type == SN_T_VOTE && m.u.vote.vote == SN_VOTE_FLOW && m.u.vote.duration_s < 40) {
                    sent = x->end_ms; /* a vote about this collapse, not a repeat about the one before */
                }
            }
        }
        missing += sent == 0;
        const uint32_t late = sent == 0 ? 0 : (uint32_t)(sent - decided);
        worst = late > worst ? late : worst;
        sum += late;
    }
    printf("alarm fully sent after the decision: mean %u ms, worst %u ms in %d trials, %u never sent\n", sum / trials, worst, trials, missing);
    CHECK(missing == 0 && worst <= 5000);
}

/* The small fall before the big one, and a cancelled alarm before a real one. */
static void test_again(void)
{
    static station_t s;
    sn_msg_t m;
    uint64_t end;
    for (int cancelled = 0; cancelled < 2; cancelled++) {
        station_init(&s, 7, 0, 25);
        run(&s, quiet, -700, 0);
        run(&s, collapse, 0, 100);
        CHECK(s.node.voting);
        if (cancelled) {
            static sim_t g;
            static sn_link_t gate;
            sn_msg_t c = { .type = SN_T_COMMAND, .u.command = { SN_CMD_CANCEL, 7 } };
            sim_init(&g, 26);
            sn_link_init(&gate, &g.hal, 1, SN_GATEWAY_ID, KEY, 2, false);
            sn_link_send(&gate, &c, true, NULL, (uint32_t)g.ms);
            g.ms += 5000;
            sn_link_poll(&gate, (uint32_t)g.ms);
            hs_node_on_rx(&s.node, g.frame[0].b, SN_FRAME_LEN);
            CHECK(!s.node.voting);
        }
        run(&s, quiet, 0, 300);
        run(&s, collapse, 0, 45);
        CHECK(s.node.alarms == 1); /* counted once */
        CHECK(s.node.voting && last_of(&s, SN_T_VOTE, &m, &end) && m.u.vote.vote == SN_VOTE_FLOW && m.u.vote.duration_s < 45);
    }
}

/* A self test asked for while the ground shakes must not end in a false fault. */
static void test_shaken_selftest(void)
{
    static station_t s;
    station_init(&s, 7, 0, 27);
    run(&s, quiet, -700, 0);
    s.node.test_wanted = true;
    s.node.coil_due_ms = s.node.now;
    for (int k = 0; k < 175 * 300; k++) {
        s.i++;
        s.sim.ms = 1000u + s.i * 1000u / 175u;
        s.sim.code = (int32_t)(1.0e6 * sin(18.85 * k / 175.0)); /* 3 Hz, 1 mm/s */
        hs_node_on_sample(&s.node);
        hs_node_poll(&s.node);
    }
    CHECK(s.node.faults == 0);
    run(&s, quiet, 0, 1200);
    CHECK(s.node.faults == 0 && !s.node.test_wanted && s.node.coil_bad == 0);
}

static void test_faults(void)
{
    static station_t s;
    sn_msg_t m;
    uint64_t end;
    station_init(&s, 7, 0, 31);
    run(&s, quiet, 0, 100);
    s.sim.adc_dead = true;
    run(&s, quiet, 0, 100);
    CHECK((s.node.faults & SN_FAULT_ADC) != 0);
    CHECK(last_of(&s, SN_T_HEALTH, &m, &end) && (m.flags & SN_F_SEIS_OK) == 0 && (m.u.health.faults & SN_FAULT_ADC) != 0);
    s.sim.adc_dead = false;
    s.sim.coil_open = true;
    run(&s, quiet, 0, 250);
    CHECK((s.node.faults & SN_FAULT_ADC) == 0 && (s.node.faults & SN_FAULT_GEO_OPEN) != 0);
    s.sim.coil_open = false;
    s.sim.mass_stuck = true;
    s.node.coil_due_ms = s.node.now;
    run(&s, quiet, 0, 200);
    CHECK((s.node.faults & SN_FAULT_GEO_STUCK) != 0 && (s.node.faults & SN_FAULT_GEO_OPEN) == 0);
    s.sim.mass_stuck = false;
    s.node.coil_due_ms = s.node.now;
    run(&s, quiet, 0, 20);
    CHECK(s.node.faults == 0);

    /* Battery: goodbye, silence, return with a new start count. */
    s.sim.battery_mv = 2550;
    run(&s, quiet, 0, 200);
    CHECK(s.node.off && s.sim.rx == SN_RX_OFF);
    CHECK(last_of(&s, SN_T_HEALTH, &m, &end) && (m.flags & SN_F_SHUTDOWN) != 0);
    const uint16_t boot = m.boot;
    s.sim.battery_mv = 3300;
    run(&s, quiet, 0, 800);
    CHECK(!s.node.off);
    CHECK(last_of(&s, SN_T_HEALTH, &m, &end) && m.boot == boot + 1);

    /* Steady noise far above any firm ground: a bad cable. */
    station_init(&s, 7, 0, 32);
    run(&s, machine, -1, 0);
    s.i = 0;
    for (int k = 0; k < 175 * 900; k++) {
        sample(&s, 60);
    }
    CHECK((s.node.faults & SN_FAULT_GEO_NOISY) != 0);
}

/* ---- several units on one channel ---- */

static void deliver(station_t *from, uint32_t *seen, station_t *to, sn_node_t *river, sn_gate_t *gate, sn_site_t *site, char *line)
{
    while (*seen != from->sim.frames) {
        const sim_frame_t *f = &from->sim.frame[*seen % SIM_FRAMES];
        if (from->sim.ms < f->end_ms) {
            return;
        }
        (*seen)++;
        /* A sleeping receiver hears only frames with the long preamble. */
        if (to != NULL && (f->wake || to->sim.rx == SN_RX_CONTINUOUS)) {
            hs_node_on_rx(&to->node, f->b, SN_FRAME_LEN);
        }
        if (river != NULL) {
            sn_node_on_rx(river, f->b, SN_FRAME_LEN);
        }
        sn_msg_t m;
        if (gate != NULL && sn_msg_decode(f->b, SN_FRAME_LEN, KEY, &m)) {
            const uint32_t now = (uint32_t)from->sim.ms;
            (void)sn_gate_on_msg(gate, &m, now);
            const sn_site_clock_t clock = { .utc_s = 1787000000u + now / 1000u, .time_ok = true };
            char text[256];
            if (sn_site_line(site, gate, &m, &clock, text, sizeof text) > 0 && m.type != SN_T_HEALTH && line[0] != 'F') {
                strcpy(line, strstr(text, "\"FLOW\"") != NULL ? "FLOW" : strstr(text, "\"WATCH\"") != NULL ? "WATCH" : "OK");
            }
        }
    }
}

enum { NOTHING, DEAF, TRIAL };

/* Two head stations 6 km apart, an unchanged river unit and an unchanged gateway. Returns the best site line. */
static void pair(envelope_t ea, envelope_t eb, double shift, bool b_dead, station_t *a, station_t *b, sn_node_t *river,
                 sim_t *rs, char *line, int special)
{
    static sn_gate_t gate;
    static sn_site_t site;
    uint32_t sa = 0, sb = 0;
    sn_cfg_t rc;
    station_init(a, 7, 8, 41);
    station_init(b, 8, 7, 42);
    b->sim.coil_open = special == DEAF;
    a->node.cfg.listen_only = b->node.cfg.listen_only = special == TRIAL;
    sim_init(rs, 43);
    sn_cfg_default(&rc, 1);
    sn_node_init(river, &rs->hal, &rc);
    sn_gate_init(&gate);
    sn_site_init(&site);
    line[0] = 0;
    for (double t = -1300; t < 200; t += 1.0 / 175) {
        sample(a, ea(t));
        if (!(b_dead && t > -1250)) {
            sample(b, eb(t - shift));
        }
        rs->ms = a->sim.ms;
        rs->code = code_for(rs, 1);
        sn_node_on_sample(river);
        sn_node_poll(river);
        deliver(a, &sa, b_dead ? NULL : b, river, &gate, &site, line);
        deliver(b, &sb, a, river, &gate, &site, line);
    }
}

static void test_pair(void)
{
    static station_t a, b;
    static sn_node_t river;
    static sim_t rs;
    char line[8];

    pair(collapse, collapse, 3, false, &a, &b, &river, &rs, line, 0);
    CHECK(a.node.agreed && b.node.agreed && a.sim.siren && b.sim.siren);
    CHECK(rs.siren);                        /* the river unit takes over an alarm of two */
    CHECK(strcmp(line, "FLOW") == 0);

    pair(collapse, quake, 3, false, &a, &b, &river, &rs, line, 0); /* shaken as well, other shape: counts */
    CHECK(a.node.agreed && a.sim.siren && b.node.alarms == 0);

    pair(collapse, quiet, 3, false, &a, &b, &river, &rs, line, 0); /* the other is well and feels nothing */
    CHECK(a.node.alarms == 1 && !a.node.agreed && !a.sim.siren && !rs.siren);
    CHECK(strcmp(line, "WATCH") == 0);
    CHECK(river.watch);                     /* but the river unit is awake now */

    pair(collapse, collapse, 60, false, &a, &b, &river, &rs, line, 0); /* a minute apart: not the same event */
    CHECK(a.node.alarms == 1 && b.node.alarms == 1 && !a.node.agreed && !b.node.agreed && !rs.siren);

    pair(twice, collapse, 0, false, &a, &b, &river, &rs, line, NOTHING); /* a fall at one, five minutes before */
    CHECK(a.node.agreed && b.node.agreed && a.sim.siren && b.sim.siren);

    pair(collapse, collapse, 3, false, &a, &b, &river, &rs, line, DEAF); /* b talks but cannot feel */
    CHECK(b.node.alarms == 0 && !a.sim.siren && strcmp(line, "FLOW") == 0);

    pair(collapse, collapse, 3, false, &a, &b, &river, &rs, line, TRIAL);
    CHECK(a.node.agreed && b.node.agreed && !a.sim.siren && !b.sim.siren && !rs.siren && strcmp(line, "FLOW") != 0);

    pair(quiet, quiet, 0, false, &a, &b, &river, &rs, line, 0);
    CHECK(a.node.partner.heard && b.node.partner.heard && !rs.siren && !river.watch);
}

/* The second station falls silent. After 35 min the first speaks for itself. */
static void test_silent_partner(void)
{
    static station_t a, b;
    static sn_node_t river;
    static sim_t rs;
    char line[8];
    sn_msg_t m;
    uint64_t end;
    pair(collapse, quiet, 0, true, &a, &b, &river, &rs, line, 0);
    CHECK(a.node.alarms == 1 && !a.node.agreed);
    run(&a, quiet, 0, 2200);
    run(&a, collapse, 0, 60);
    CHECK(a.node.alarms == 2);
    CHECK(last_of(&a, SN_T_STATE, &m, &end) && m.u.state.state == SN_WATCH && m.u.state.reason == SN_R_SINGLE_ALONE);
    CHECK(!a.sim.siren);
}

static void test_commands(void)
{
    static station_t s;
    static sim_t g;
    static sn_link_t gate;
    sn_msg_t m = { .type = SN_T_COMMAND };
    uint64_t end;
    station_init(&s, 7, 0, 51);
    run(&s, quiet, 0, 60);
    sim_init(&g, 52);
    sn_link_init(&gate, &g.hal, 1, SN_GATEWAY_ID, KEY, 2, false);
    static const uint8_t cmd[] = { SN_CMD_SELFTEST, SN_CMD_WATCH, SN_CMD_DRILL };
    for (unsigned k = 0; k < 3; k++) {
        m.u.command.cmd = cmd[k];
        m.u.command.dst = 7;
        sn_link_send(&gate, &m, true, NULL, (uint32_t)g.ms);
        g.ms += 5000;
        sn_link_poll(&gate, (uint32_t)g.ms);
        CHECK(g.frames == k + 1);
        hs_node_on_rx(&s.node, g.frame[k].b, SN_FRAME_LEN);
        hs_node_on_rx(&s.node, g.frame[k].b, SN_FRAME_LEN); /* the same again: refused */
        run(&s, quiet, 0, 40);
    }
    CHECK(last_of(&s, SN_T_TEST, &m, &end) && m.u.test.passed == 1 && m.u.test.coil_ohm > 330);
    CHECK(last_of(&s, SN_T_HEALTH, &m, &end) && m.u.health.next_s == 30);
    CHECK(last_of(&s, SN_T_STATE, &m, &end) && (m.flags & SN_F_TEST) != 0);
    CHECK(!s.sim.siren && !s.node.voting);
    s.sim.frame[0] = g.frame[0];
    s.sim.frame[0].b[9] ^= 1; /* forged */
    const uint32_t bad = s.node.link.rejected;
    hs_node_on_rx(&s.node, s.sim.frame[0].b, SN_FRAME_LEN);
    CHECK(s.node.link.rejected == bad + 1);
}

int main(void)
{
    test_shapes();
    test_history();
    test_alone();
    test_latency();
    test_again();
    test_shaken_selftest();
    test_faults();
    test_pair();
    test_silent_partner();
    test_commands();
    printf("%d checks, %d failed\n", checks, failed);
    return failed == 0 ? 0 : 1;
}
