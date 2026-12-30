/* Unit tests of the gateway core with a small fake box. Also run on an emulated Cortex-M4. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "gw_core.h"

static int failed, checks;
#define CHECK(x) do { checks++; if (!(x)) { failed++; printf("FAILED line %d: %s\n", __LINE__, #x); } } while (0)

#define SECTORS 8u
static struct {
    uint8_t flash[SECTORS * GW_SECTOR];
    uint64_t ms;
    uint32_t utc;
    bool clock_ok, flash_dead, flash_stuck, siren, up[GW_LINKS], ready[GW_LINKS];
    uint16_t mv;
    int sirens, sent[GW_LINKS], pings;
    uint8_t last[GW_LINKS][GW_PKT_MAX];
    size_t last_n[GW_LINKS];
    uint32_t rec_size, rand;
    uint64_t asked[9];
} b;
static gw_t g;
static gw_cfg_t cfg;
static gw_hal_t hal;
static uint16_t seq[9];

static uint64_t f_ms(void *c) { (void)c; return b.ms; }
static bool f_clock(void *c, uint32_t *t) { (void)c; *t = b.utc + (uint32_t)(b.ms / 1000u); return b.clock_ok; }
static void f_clock_set(void *c, uint32_t t) { (void)c; b.utc = t - (uint32_t)(b.ms / 1000u); b.clock_ok = true; }
static uint32_t f_rand(void *c) { (void)c; return 0x12345678u + b.rand; }
static uint16_t f_mv(void *c) { (void)c; return b.mv; }
static int8_t f_temp(void *c) { (void)c; return -20; }
static void f_siren(void *c, bool on) { (void)c; b.sirens += on && !b.siren ? 1 : 0; b.siren = on; }
static bool f_read(void *c, uint32_t a, void *p, size_t n) { (void)c; memcpy(p, b.flash + a, n); return !b.flash_dead; }
static bool f_prog(void *c, uint32_t a, const void *p, size_t n)
{
    (void)c;
    if (b.flash_stuck) {
        return false;
    }
    for (size_t i = 0; i < n && !b.flash_dead; i++) {
        b.flash[a + i] &= ((const uint8_t *)p)[i];
    }
    return !b.flash_dead;
}
static bool f_erase(void *c, uint32_t s) { (void)c; if (b.flash_stuck) { return false; } if (!b.flash_dead) { memset(b.flash + s * GW_SECTOR, 0xFF, GW_SECTOR); } return !b.flash_dead; }
static uint32_t f_air(void *c, size_t n, bool w) { (void)c; (void)n; return w ? 1295 : 226; }
static bool f_busy(void *c) { (void)c; return false; }
static bool f_send(void *c, const uint8_t *p, size_t n, bool w)
{
    sn_msg_t m;
    (void)c; (void)w;
    if (sn_msg_decode(p, (int)n, cfg.radio_key, &m) && m.type == SN_T_COMMAND) {
        b.pings++;
        b.asked[m.u.command.dst] = b.ms;
    }
    return true;
}
static void f_power(void *c, int l, bool on) { (void)c; b.up[l] = on; }
static gw_link_state_t f_state(void *c, int l) { (void)c; return !b.up[l] ? GW_LS_OFF : b.ready[l] ? GW_LS_READY : GW_LS_STARTING; }
static bool f_link(void *c, int l, const uint8_t *p, size_t n)
{
    (void)c;
    b.sent[l]++;
    memcpy(b.last[l], p, n);
    b.last_n[l] = n;
    return true;
}
static bool f_rec_next(void *c, uint32_t *name, uint32_t *size) { (void)c; *name = 7; *size = b.rec_size; return b.rec_size > 0; }
static size_t f_rec_read(void *c, uint32_t name, uint32_t off, uint8_t *p, size_t n)
{
    (void)c; (void)name;
    n = off + n > b.rec_size ? b.rec_size - off : n;
    memset(p, 0x55, n);
    return n;
}
static void f_rec_done(void *c, uint32_t name) { (void)c; (void)name; b.rec_size = 0; }

static const char TEXT[] = "# test\nnet = 1\ngateway = 7\nradio_key = \"EXAMPLE-KEY-0000\"\nline_key = \"EXAMPLE-LINE-KEY\"\n"
    "packet_key = 000102030405060708090a0b0c0d0e0f  # hexadecimal\nunit1 = station\nunit2 = station\nunit3 = river\n"
    "siren_rule = one_station\nlink1 = mobile\nlink2 = nano\nlink4 = starlink\n";

static void fresh(uint8_t rule)
{
    memset(&b, 0, sizeof b);
    memset(b.flash, 0xFF, sizeof b.flash);
    b.utc = 1798000000u;
    b.clock_ok = true;
    b.mv = 13000;
    b.ready[0] = b.ready[1] = true;
    memset(seq, 0, sizeof seq);
    gw_cfg_default(&cfg);
    CHECK(gw_cfg_parse(&cfg, TEXT, sizeof TEXT - 1) == 0);
    cfg.rule = rule;
    hal = (gw_hal_t){ .millis = f_ms, .clock_get = f_clock, .clock_set = f_clock_set, .random32 = f_rand, .battery_mv = f_mv,
        .temp_c = f_temp, .siren = f_siren, .flash_sectors = SECTORS, .flash_read = f_read, .flash_program = f_prog,
        .flash_erase = f_erase, .radio_airtime_ms = f_air, .radio_busy = f_busy, .radio_send = f_send, .link_power = f_power,
        .link_state = f_state, .link_send = f_link, .rec_next = f_rec_next, .rec_read = f_rec_read, .rec_done = f_rec_done };
    CHECK(gw_init(&g, &cfg, &hal));
}

static void run(uint32_t ms) { for (uint32_t t = 0; t < ms; t += 100) { b.ms += 100; gw_poll(&g); } }

static void restart(void)
{
    b.utc += (uint32_t)(b.ms / 1000u); /* the clock chip goes on, the counter starts at 0 */
    b.ms = 0;
    b.siren = false;
    memset(b.asked, 0, sizeof b.asked);
    CHECK(gw_init(&g, &cfg, &hal));
}

static void frame(uint8_t unit, uint8_t type, uint8_t vote, uint8_t flags, uint16_t lasts, uint8_t out[SN_FRAME_LEN])
{
    sn_msg_t m;
    memset(&m, 0, sizeof m);
    m.net = 1;
    m.src = unit;
    m.type = type;
    m.boot = 3;
    m.seq = seq[unit]++;
    m.flags = (uint8_t)(flags | SN_F_SEIS_OK | SN_F_LEVEL_OK);
    if (type == SN_T_HEALTH) {
        m.u.health.next_s = 604;
        m.u.health.batt_mv = 3300;
    } else if (type == SN_T_VOTE) {
        m.u.vote.vote = vote;
        m.u.vote.evidence = vote != 0 ? SN_E_SHAKE : 0;
        m.u.vote.onset_ago_ds = 50;
        m.u.vote.rms_dums = 1234;
        m.u.vote.background_dums = 31;
        m.u.vote.duration_s = lasts;
    } else {
        m.u.state.state = SN_ALARM;
        m.u.state.reason = SN_R_AGREE;
        m.u.state.onset_ago_ds = lasts != 0 ? (uint16_t)(lasts * 10u) : SN_NONE_U16;
    }
    sn_msg_encode(&m, cfg.radio_key, out);
}

static void say(uint8_t unit, uint8_t type, uint8_t vote, uint8_t flags, uint16_t lasts)
{
    uint8_t f[SN_FRAME_LEN];
    frame(unit, type, vote, flags, lasts, f);
    gw_on_radio(&g, f, sizeof f);
}

/* Two signs of life in a row; the second answers a question of the box: from then on it trusts a first vote. */
static void settle(void)
{
    for (int k = 0; k < 2; k++) {
        for (uint8_t u = 1; u <= 3; u++) {
            say(u, SN_T_HEALTH, 0, 0, 0);
        }
        run(5000);
    }
    for (int k = 0; k < 450; k++) { /* answer when asked, 2 s later */
        run(100);
        for (uint8_t u = 1; u <= 3; u++) {
            if (b.asked[u] != 0 && b.ms >= b.asked[u] + 2000u) {
                b.asked[u] = 0;
                say(u, SN_T_HEALTH, 0, 0, 0);
            }
        }
    }
}

static void acknowledge(int l)
{
    uint8_t p[GW_PKT_MAX];
    const uint8_t *in = b.last[l] + GW_PKT_HEAD, *end = b.last[l] + b.last_n[l] - GW_PKT_TAG;
    size_t n = gw_pkt_begin(p, GW_P_ACK, 7, g.kb.journal);
    for (; in + GW_ITEM_HEAD <= end; in += GW_ITEM_HEAD + in[5]) {
        if (gw_g32(in) != 0) {
            memcpy(p + n, in, 4);
            n += 4;
        }
    }
    n = gw_pkt_end(p, n, cfg.packet_key, cfg.packet_key_len);
    gw_on_packet(&g, l, p, n);
}

static void test_settings(void)
{
    gw_cfg_t c;
    gw_cfg_default(&c);
    CHECK(gw_cfg_parse(&c, "net = 1\nrubbish\n", 16) == 2);
    CHECK(gw_cfg_parse(&c, "net = 300", 9) == 1);
    CHECK(gw_cfg_parse(&c, "radio_key = 0011", 16) == 1); /* too short */
    CHECK(gw_cfg_parse(&c, "siren_s = 70000", 15) == 1);
    CHECK(gw_cfg_parse(&c, TEXT, sizeof TEXT - 1) == 0 && gw_cfg_problem(&c) == NULL);
    CHECK(c.role[1] == GW_ROLE_STATION && c.role[3] == GW_ROLE_RIVER && c.link[3].kind == GW_LINK_STARLINK && !c.link[3].standby);
    c.role[2] = GW_ROLE_NONE;
    c.rule = GW_RULE_TWO_STATIONS;
    CHECK(gw_cfg_problem(&c) != NULL); /* a rule that could never ring */
    c.rule = GW_RULE_ONE_STATION;
    c.packet_key_len = 0;
    CHECK(gw_cfg_problem(&c) != NULL);
}

static void test_line(void)
{
    /* the example of valleyalarm/docs/sensor_message.md, with a unit's name, both ways */
    static const char text[] = "{\"batt\":3.71,\"health\":0,\"interval\":60,\"level\":18.2,\"seq\":4711,\"site\":\"n1-u2\","
        "\"state\":\"FLOW\",\"t\":\"2026-08-26T02:55:40Z\",\"unit\":\"ratio\",\"v\":1,\"sig\":\"00112233445566778899aabbccddeeff\"}";
    gw_line_t l, k;
    uint8_t p[GW_LINE_LEN];
    char out[256];
    CHECK(gw_line_read(text, &l));
    CHECK(l.seq == 4711 && l.batt_mv == 3710 && l.level_d == 182 && l.state == GW_S_FLOW && l.t == 1787712940u);
    gw_line_pack(&l, p);
    gw_line_unpack(p, &k);
    CHECK(gw_line_json(&k, out, sizeof out) > 0 && strcmp(out, text) == 0);
    for (uint32_t t = 1767225600u; t < 1767225600u + 1500u * 86400u; t += 86399u) { /* dates, leap days included */
        l.t = t;
        CHECK(gw_line_json(&l, out, sizeof out) > 0 && gw_line_read(out, &k) && k.t == t);
    }
    gw_line_sign(&l, (const uint8_t *)"key", 3);
    CHECK(gw_line_check(&l, (const uint8_t *)"key", 3) && !gw_line_check(&l, (const uint8_t *)"kez", 3));
    l.seq++;
    CHECK(!gw_line_check(&l, (const uint8_t *)"key", 3));
}

static void test_siren_rules(void)
{
    fresh(GW_RULE_ONE_STATION);
    settle();
    say(3, SN_T_VOTE, SN_VOTE_FLOW, 0, 5);
    CHECK(!b.siren); /* a river unit is not a station */
    say(1, SN_T_VOTE, SN_VOTE_SUSPECT, 0, 5);
    CHECK(!b.siren);
    say(1, SN_T_VOTE, SN_VOTE_FLOW, SN_F_TEST, 5);
    CHECK(!b.siren); /* a drill */
    say(1, SN_T_VOTE, SN_VOTE_FLOW, 0, 5);
    CHECK(b.siren);
    gw_button(&g);
    CHECK(!b.siren);
    run(5000);
    say(1, SN_T_VOTE, SN_VOTE_FLOW, 0, 10);
    CHECK(!b.siren); /* the button holds for this event */

    fresh(GW_RULE_TWO_STATIONS);
    settle();
    say(1, SN_T_VOTE, SN_VOTE_FLOW, 0, 5);
    say(1, SN_T_VOTE, SN_VOTE_FLOW, 0, 6);
    CHECK(!b.siren);
    run(121000);
    say(2, SN_T_VOTE, SN_VOTE_FLOW, 0, 5);
    CHECK(!b.siren); /* too late for a pair */
    say(1, SN_T_VOTE, SN_VOTE_FLOW, 0, 127);
    CHECK(b.siren);
    run(601000);
    CHECK(!b.siren); /* its time is over */

    fresh(GW_RULE_STATION_AND_RIVER);
    settle();
    say(1, SN_T_VOTE, SN_VOTE_FLOW, 0, 5);
    say(2, SN_T_VOTE, SN_VOTE_FLOW, 0, 5);
    CHECK(!b.siren);
    run(20000);
    say(3, SN_T_VOTE, SN_VOTE_FLOW, 0, 5);
    CHECK(b.siren);

    fresh(GW_RULE_OFF);
    settle();
    say(3, SN_T_STATE, 0, 0, 0);
    CHECK(b.siren); /* the river group's own alarm */
    CHECK(b.sirens == 1);
}

static void test_repeats(void)
{
    uint8_t f[SN_FRAME_LEN], old[SN_FRAME_LEN], missed[SN_FRAME_LEN];
    fresh(GW_RULE_ONE_STATION);
    settle();
    frame(1, SN_T_VOTE, SN_VOTE_FLOW, 0, 5, f);
    memcpy(old, f, sizeof f);
    f[12] ^= 1;
    gw_on_radio(&g, f, sizeof f);
    CHECK(!b.siren); /* broken */
    gw_on_radio(&g, old, 27);
    CHECK(!b.siren);
    gw_on_radio(&g, old, sizeof old);
    CHECK(b.siren);
    run(700000);
    CHECK(!b.siren);
    gw_on_radio(&g, old, sizeof old);
    CHECK(!b.siren); /* repeated */
    restart();
    gw_on_radio(&g, old, sizeof old);
    CHECK(!b.siren); /* repeated after a power cut */

    settle();
    frame(1, SN_T_VOTE, SN_VOTE_FLOW, 0, 5, missed); /* the box misses this one, a stranger records it */
    say(1, SN_T_HEALTH, 0, 0, 0);
    run(60000);
    gw_on_radio(&g, missed, sizeof missed);
    CHECK(!b.siren);

    frame(1, SN_T_VOTE, SN_VOTE_FLOW, 0, 5, missed); /* sent while the box is off, played back after */
    restart();
    gw_on_radio(&g, missed, sizeof missed);
    CHECK(!b.siren);
    CHECK(g.n_pend > 0); /* but it is reported */
    run(5000);
    say(1, SN_T_VOTE, SN_VOTE_FLOW, 0, 10); /* a second one that fits in time */
    CHECK(b.siren);

    fresh(GW_RULE_ONE_STATION);
    settle();
    seq[1] = (uint16_t)(seq[1] + 20000u); /* half-way round the circle of numbers */
    say(1, SN_T_VOTE, SN_VOTE_FLOW, 0, 5);
    CHECK(!b.siren && g.jumped == 1);
}

static void test_restart(void)
{
    fresh(GW_RULE_ONE_STATION);
    b.ready[0] = b.ready[1] = false;
    settle();
    say(1, SN_T_VOTE, SN_VOTE_FLOW, 0, 5);
    CHECK(b.siren && g.n_pend == 2); /* the unit's line and the box's own */
    const uint32_t id = g.pend[0].id, line = g.ku[1].line_seq;
    run(3000);
    restart();
    CHECK(b.siren); /* it goes on */
    CHECK(g.n_pend == 2 && g.pend[0].id == id && g.ku[1].line_seq > line);
    b.ready[0] = true;
    run(3000);
    CHECK(b.sent[0] >= 1);
    acknowledge(0);
    CHECK(g.n_pend == 0);
    restart();
    CHECK(g.n_pend == 0);
    b.utc += 3600;
    restart();
    CHECK(!b.siren); /* an hour later it does not */

    b.clock_ok = false; /* clock chip lost: time goes on from the newest note, and is marked as not set */
    restart();
    CHECK(!gw_time_ok(&g) && gw_utc(&g) >= 1798000000u);
}

static void test_links(void)
{
    fresh(GW_RULE_ONE_STATION);
    settle();
    CHECK(b.up[0] && b.up[1] && !b.up[3]);
    acknowledge(0);
    const int nano = b.sent[1];
    say(3, SN_T_VOTE, SN_VOTE_SUSPECT, 0, 5); /* not an alarm: cheapest link only */
    run(1000);
    CHECK(b.sent[1] == nano);
    acknowledge(0);
    say(1, SN_T_VOTE, SN_VOTE_FLOW, 0, 5);
    run(200);
    CHECK(b.sent[1] == nano + 1); /* alarm: all at once */
    CHECK(b.last[0][GW_PKT_HEAD + 4] % 16 == GW_C_FLOW);
    const int before = b.sent[0];
    run(11000);
    CHECK(b.sent[0] > before); /* again, without an acknowledgement */
    run(20000);
    CHECK(b.up[3]); /* nobody has answered: Starlink is switched on */
    b.last[0][20] ^= 1;
    uint8_t bad[32] = { 'G', 0x13 };
    const uint32_t n = g.n_pend;
    gw_on_packet(&g, 0, bad, sizeof bad);
    CHECK(g.n_pend == n); /* a forged acknowledgement */

    fresh(GW_RULE_ONE_STATION); /* recordings wait for a fast link and stop for nothing but an alarm */
    b.rec_size = 3000;
    b.ready[0] = false;
    settle();
    run(100000);
    for (int l = 0; l < 2; l++) {
        CHECK(b.sent[l] == 0 || (b.last[l][1] & 15) != GW_P_PART);
    }
    b.ready[0] = true;
    for (int k = 0; k < 100 && b.rec_size > 0; k++) {
        run(1000);
        if ((b.last[0][1] & 15) == GW_P_PART) {
            const uint8_t *q = b.last[0] + GW_PKT_HEAD;
            uint8_t p[64];
            size_t at = gw_pkt_begin(p, GW_P_PART_ACK, 7, g.kb.journal);
            gw_p32(p + at, gw_g32(q));
            gw_p32(p + at + 4, gw_g32(q + 8) + (uint32_t)(b.last_n[0] - GW_PKT_MIN - 12u));
            at = gw_pkt_end(p, at + 8, cfg.packet_key, cfg.packet_key_len);
            gw_on_packet(&g, 0, p, at);
        } else {
            acknowledge(0);
        }
    }
    CHECK(b.rec_size == 0);
}

static void test_silence(void)
{
    fresh(GW_RULE_ONE_STATION);
    settle();
    const uint32_t n = g.n_pend;
    run(720000);
    CHECK(b.pings >= 3);
    CHECK(!g.gate.u[0].silent);
    run(300000);
    CHECK(g.gate.u[0].silent && g.gate.u[2].silent);
    CHECK(g.n_pend == n + 3);
    say(1, SN_T_HEALTH, 0, 0, 0);
    CHECK(g.gate.u[0].silent); /* perhaps a recording: it is asked first */
    settle();
    CHECK(!g.gate.u[0].silent && g.n_pend == n + 6); /* all three came back */
    /* a unit that never spoke at all is reported too */

    fresh(GW_RULE_ONE_STATION);
    run(1500000);
    CHECK(g.gate.u[1].silent);
    /* a replaced unit starts counting at 1 again: refused until the owner says so */
    fresh(GW_RULE_ONE_STATION);
    settle();
    g.radio.nvm.peer_boot[1] = 40;
    g.radio.seen[1].boot = 40;
    say(1, SN_T_HEALTH, 0, 0, 0);
    CHECK(g.old_start == 1);
    gw_forget(&g, 1);
    say(1, SN_T_HEALTH, 0, 0, 0);
    CHECK(g.old_start == 1 && g.radio.seen[1].boot == 3);
}

static void test_dead_flash(void)
{
    fresh(GW_RULE_ONE_STATION);
    settle();
    acknowledge(0);
    b.flash_dead = true;
    b.sent[0] = 0;
    say(1, SN_T_VOTE, SN_VOTE_FLOW, 0, 5);
    CHECK(b.siren); /* siren and message work without it */
    run(200);
    CHECK(b.sent[0] >= 1 && g.n_pend == 2);
    acknowledge(0);
    CHECK(g.n_pend == 0);
    CHECK(gw_init(&g, &cfg, &hal)); /* and it starts without it */
    settle();
    say(1, SN_T_VOTE, SN_VOTE_FLOW, 0, 20);
    CHECK(b.siren);
}

static void test_full(void)
{
    /* No link for weeks and one event after the other: alarms push out notices, and it stays stable. */
    fresh(GW_RULE_OFF);
    cfg.link[0].kind = GW_LINK_NONE;
    CHECK(gw_init(&g, &cfg, &hal));
    b.ready[1] = false;
    for (int k = 0; k < 1100; k++) {
        say(1, SN_T_VOTE, SN_VOTE_FLOW, 0, 5);
        for (int i = 0; i < 700; i++) {
            b.ms += 1000;
            if (i % 50 == 0) {
                gw_poll(&g);
            }
        }
        gw_poll(&g);
    }
    CHECK(g.n_pend <= GW_PEND);
    CHECK(g.lost == 0 || g.n_pend > 100); /* small flash here: 8 sectors hold about 200 alarms */
    CHECK(g.pend[0].cls <= GW_C_NOTICE);
}

/* What a reviewer found, each once as a failure. */
static void test_review(void)
{
    uint8_t f[SN_FRAME_LEN], h[SN_FRAME_LEN];
    /* flash that can be read but not written: each start must use a journal of its own */
    fresh(GW_RULE_ONE_STATION);
    settle();
    b.flash_stuck = true;
    b.rand = 1;
    restart();
    const uint32_t first = g.kb.journal;
    b.rand = 2;
    restart();
    CHECK(g.kb.journal != first);

    /* a recorded sign of life and one recorded vote */
    fresh(GW_RULE_ONE_STATION);
    settle();
    frame(1, SN_T_HEALTH, 0, 0, 0, h);
    frame(1, SN_T_VOTE, SN_VOTE_FLOW, 0, 5, f);
    restart();
    gw_on_radio(&g, h, sizeof h);
    run(4000);
    gw_on_radio(&g, f, sizeof f);
    CHECK(!b.siren);

    /* the clock chip has lost the time: a vote of days ago is not "just now" */
    fresh(GW_RULE_TWO_STATIONS);
    settle();
    say(2, SN_T_VOTE, SN_VOTE_FLOW, 0, 5);
    b.utc += 3 * 86400;
    b.clock_ok = false;
    restart();
    settle();
    say(1, SN_T_VOTE, SN_VOTE_FLOW, 0, 5);
    CHECK(!b.siren);

    /* a wrong time from the network, put right later: the unit must still be heard */
    fresh(GW_RULE_ONE_STATION);
    settle();
    gw_on_time(&g, 1798000100u);
    gw_on_time(&g, 1800600000u);
    run(60000);
    gw_on_time(&g, 1800600060u);
    say(1, SN_T_HEALTH, 0, 0, 0);
    gw_on_time(&g, 1798000300u);
    run(60000);
    gw_on_time(&g, 1798000360u);
    CHECK(gw_utc(&g) < 1798001000u);
    seq[1] = (uint16_t)(seq[1] + 80u);
    run(420000);
    say(1, SN_T_VOTE, SN_VOTE_FLOW, 0, 420);
    run(5000);
    say(1, SN_T_VOTE, SN_VOTE_FLOW, 0, 425);
    CHECK(b.siren);

    /* a dead unit: its last sign of life, which the box missed, is played back an hour later */
    fresh(GW_RULE_ONE_STATION);
    settle();
    frame(1, SN_T_HEALTH, 0, 0, 0, h);
    frame(1, SN_T_HEALTH, 0, 0, 0, h);
    run(1000000);
    gw_on_radio(&g, h, sizeof h);
    run(400000);
    CHECK(g.gate.u[0].silent);

    /* a missed vote played back 40 s later must not prolong the siren */
    fresh(GW_RULE_ONE_STATION);
    settle();
    say(1, SN_T_VOTE, SN_VOTE_FLOW, 0, 580);
    frame(1, SN_T_VOTE, SN_VOTE_FLOW, 0, 600, f);
    const uint64_t until = g.siren_until;
    run(60000);
    gw_on_radio(&g, f, sizeof f);
    CHECK(b.siren && g.siren_until == until);

    /* the same with a group alarm */
    fresh(GW_RULE_OFF);
    settle();
    say(3, SN_T_STATE, 0, 0, 100);
    CHECK(b.siren);
    run(60000);
    say(3, SN_T_STATE, 0, 0, 160);
    const uint64_t then = g.siren_until;
    frame(3, SN_T_STATE, 0, 0, 165, f);
    run(55000);
    gw_on_radio(&g, f, sizeof f);
    CHECK(b.siren && g.siren_until == then);

    /* a siren that rang when power and clock were lost does not start again by itself */
    b.clock_ok = false;
    restart();
    CHECK(!b.siren);

    /* a second event of the same unit, minutes after the first, is an item of its own */
    fresh(GW_RULE_ONE_STATION);
    settle();
    say(1, SN_T_VOTE, SN_VOTE_FLOW, 0, 5);
    run(5000);
    say(1, SN_T_VOTE, SN_VOTE_NONE, 0, 0);
    const uint32_t n = g.n_pend;
    run(200000);
    say(1, SN_T_VOTE, SN_VOTE_FLOW, 0, 5);
    CHECK(g.n_pend == n + 1);

    /* the button: holds over a power cut, but not for another station */
    gw_button(&g);
    CHECK(!b.siren);
    restart();
    settle();
    CHECK(!b.siren);
    say(1, SN_T_VOTE, SN_VOTE_FLOW, 0, 90);
    CHECK(!b.siren);
    say(2, SN_T_VOTE, SN_VOTE_FLOW, 0, 5);
    CHECK(b.siren);

    /* one failed write, then a good flash, then a cut: the alarm must be there */
    fresh(GW_RULE_ONE_STATION);
    b.ready[0] = b.ready[1] = false;
    settle();
    b.flash_stuck = true;
    say(1, SN_T_VOTE, SN_VOTE_FLOW, 0, 5);
    CHECK(g.pend[0].addr == 0xFFFFFFFFu);
    b.flash_stuck = false;
    run(10000);
    restart();
    CHECK(g.n_pend == 2);

    /* broken flash, no link, all places full of notices: the alarm still gets one */
    fresh(GW_RULE_ONE_STATION);
    b.ready[0] = b.ready[1] = false;
    settle();
    b.flash_stuck = true;
    for (int k = 0; k < 30; k++) {
        say(3, SN_T_VOTE, 0, SN_F_TEST, 0);
        run(61000);
    }
    say(1, SN_T_VOTE, SN_VOTE_FLOW, 0, 5);
    run(5000);
    say(1, SN_T_VOTE, SN_VOTE_FLOW, 0, 10);
    int flows = 0;
    for (int i = 0; i < GW_SLOTS; i++) {
        flows += g.slot[i].used && g.slot[i].cls == GW_C_FLOW ? 1 : 0;
    }
    CHECK(flows == 2);

    /* one damaged item in flash does not hold up the others */
    fresh(GW_RULE_ONE_STATION);
    b.ready[0] = b.ready[1] = false;
    settle();
    for (int k = 0; k < 40; k++) {
        say(3, SN_T_VOTE, 0, SN_F_TEST, 0);
        run(61000);
    }
    CHECK(g.n_pend >= 40);
    b.flash[g.pend[8].addr] ^= 0xFF;
    b.ready[0] = true;
    for (int k = 0; k < 40; k++) {
        run(11000);
        acknowledge(0);
    }
    CHECK(g.n_pend <= 1);
}

static void test_clock(void)
{
    fresh(GW_RULE_OFF);
    CHECK(!gw_time_ok(&g)); /* never set by a network */
    gw_on_time(&g, 1798000005u);
    CHECK(gw_time_ok(&g));
    gw_on_time(&g, 1700000000u);
    gw_on_time(&g, 1799000000u); /* a surprise is not believed at once */
    CHECK(gw_utc(&g) < 1798000100u);
    run(60000);
    gw_on_time(&g, 1799000060u);
    CHECK(gw_utc(&g) >= 1799000059u); /* twice the same is */
}

int main(void)
{
    test_settings();
    test_line();
    test_siren_rules();
    test_repeats();
    test_restart();
    test_links();
    test_silence();
    test_dead_flash();
    test_full();
    test_clock();
    test_review();
    printf("%d checks, %d failed\n", checks, failed);
    return failed != 0;
}
