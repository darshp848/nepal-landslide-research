/* Tests of the single parts. The scenarios with a whole valley are in scenarios.c. */
#include <math.h>
#include <string.h>

#include "check.h"
#include "sn_ads1220.h"
#include "sn_gate.h"
#include "sn_json.h"
#include "sn_site.h"
#include "sn_level.h"
#include "sn_link.h"
#include "sn_node.h"
#include "sn_radar.h"
#include "sn_rec.h"
#include "sn_seis.h"
#include "sn_sha256.h"
#include "sn_siphash.h"
#include "sn_vote.h"

static const uint8_t KEY[16] = "EXAMPLE-KEY-0000";

/* ---- a tiny hardware layer ---- */

typedef struct {
    uint32_t ms;
    bool busy;
    int sent;
    uint8_t last[SN_FRAME_LEN];
    bool last_wake;
    uint8_t nvm[64];
    bool nvm_ok;
    uint8_t reg[4];
    uint8_t flash[64][256];
    uint32_t flash_at[64];
    int flash_n;
    bool flash_bad;
    int32_t code;
} fake_t;

static uint32_t f_ms(void *c) { return ((fake_t *)c)->ms; }
static uint32_t f_air(void *c, size_t n, bool wake) { (void)c; (void)n; return wake ? 1400 : 250; }
static bool f_busy(void *c) { return ((fake_t *)c)->busy; }
static void f_delay(void *c, uint32_t us) { (void)c; (void)us; }

static bool f_send(void *c, const uint8_t *b, size_t n, bool wake)
{
    fake_t *f = c;
    memcpy(f->last, b, n);
    f->last_wake = wake;
    f->sent++;
    return true;
}

static bool f_nvm_read(void *c, void *b, size_t n)
{
    fake_t *f = c;
    memcpy(b, f->nvm, n);
    return f->nvm_ok;
}

static bool f_nvm_write(void *c, const void *b, size_t n)
{
    fake_t *f = c;
    memcpy(f->nvm, b, n);
    f->nvm_ok = true;
    return true;
}

static bool f_flash(void *c, uint32_t page, const uint8_t *d)
{
    fake_t *f = c;
    if (f->flash_n < 64) {
        memcpy(f->flash[f->flash_n], d, 256);
        f->flash_at[f->flash_n] = page;
        f->flash_n++;
    }
    return !f->flash_bad;
}

static void f_spi(void *c, const uint8_t *tx, uint8_t *rx, size_t n)
{
    fake_t *f = c;
    memset(rx, 0, n);
    if ((tx[0] & 0xF0) == 0x40) {
        memcpy(f->reg + ((tx[0] >> 2) & 3), tx + 1, n - 1);
    } else if ((tx[0] & 0xF0) == 0x20) {
        memcpy(rx + 1, f->reg + ((tx[0] >> 2) & 3), n - 1);
    } else if (n == 3) {
        rx[0] = (uint8_t)((uint32_t)f->code >> 16);
        rx[1] = (uint8_t)((uint32_t)f->code >> 8);
        rx[2] = (uint8_t)f->code;
    }
}

static sn_hal_t fake_hal(fake_t *f)
{
    memset(f, 0, sizeof *f);
    return (sn_hal_t){ .ctx = f, .millis = f_ms, .adc_spi = f_spi, .delay_us = f_delay,
        .radio_airtime_ms = f_air, .radio_busy = f_busy, .radio_send = f_send,
        .nvm_read = f_nvm_read, .nvm_write = f_nvm_write, .flash_write_page = f_flash,
        .flash_pages = 1000, .flash_start = 998 };
}

/* ---- published test values ---- */

static void test_hashes(void)
{
    uint8_t key[16], data[15], out[32];
    for (int i = 0; i < 16; i++) {
        key[i] = (uint8_t)i;
    }
    for (int i = 0; i < 15; i++) {
        data[i] = (uint8_t)i;
    }
    /* Aumasson and Bernstein, SipHash paper, appendix A; and the reference vectors for length 0 */
    CHECK(sn_siphash24(key, data, 15) == UINT64_C(0xa129ca6149be45e5));
    CHECK(sn_siphash24(key, data, 0) == UINT64_C(0x726fdb47dd0e0e31));

    /* RFC 4231, cases 1, 2 and 6 */
    static const uint8_t want1[4] = { 0xb0, 0x34, 0x4c, 0x61 }, end1[4] = { 0x2e, 0x32, 0xcf, 0xf7 };
    static const uint8_t want2[4] = { 0x5b, 0xdc, 0xc1, 0x46 }, end2[4] = { 0x64, 0xec, 0x38, 0x43 };
    static const uint8_t want6[4] = { 0x60, 0xe4, 0x31, 0x59 }, end6[4] = { 0x0e, 0xe3, 0x7f, 0x54 };
    uint8_t k1[20], k6[131];
    memset(k1, 0x0b, sizeof k1);
    memset(k6, 0xaa, sizeof k6);
    sn_hmac_sha256(k1, 20, (const uint8_t *)"Hi There", 8, out);
    CHECK(memcmp(out, want1, 4) == 0 && memcmp(out + 28, end1, 4) == 0);
    sn_hmac_sha256((const uint8_t *)"Jefe", 4, (const uint8_t *)"what do ya want for nothing?", 28, out);
    CHECK(memcmp(out, want2, 4) == 0 && memcmp(out + 28, end2, 4) == 0);
    sn_hmac_sha256(k6, 131, (const uint8_t *)"Test Using Larger Than Block-Size Key - Hash Key First", 54, out);
    CHECK(memcmp(out, want6, 4) == 0 && memcmp(out + 28, end6, 4) == 0);
}

/* ---- message ---- */

static sn_msg_t vote_msg(uint8_t src, uint16_t boot, uint16_t seq)
{
    sn_msg_t m;
    memset(&m, 0, sizeof m);
    m.type = SN_T_VOTE;
    m.net = 1;
    m.src = src;
    m.hops_left = 2;
    m.boot = boot;
    m.seq = seq;
    m.flags = SN_F_SEIS_OK | SN_F_LEVEL_OK;
    m.u.vote.vote = SN_VOTE_SUSPECT;
    m.u.vote.evidence = SN_E_SHAKE;
    m.u.vote.onset_ago_ds = 185;
    m.u.vote.rms_dums = 1234;
    m.u.vote.background_dums = 31;
    m.u.vote.rise_cm = -7;
    m.u.vote.distance_cm = 607;
    m.u.vote.duration_s = 18;
    m.u.vote.rise_ago_ds = SN_NONE_U16;
    return m;
}

static void test_message(void)
{
    uint8_t f[SN_FRAME_LEN], bad[SN_FRAME_LEN];
    sn_msg_t m = vote_msg(2, 7, 300), d;
    sn_msg_encode(&m, KEY, f);
    /* Bytes as written in docs/message.md. tools/read_messages.py --self-test checks the same frame. */
    static const uint8_t whole[SN_FRAME_LEN] = { 0x12, 0x01, 0x02, 0x02, 0x07, 0x00, 0x2c, 0x01, 0x06, 0x41, 0xb9, 0x00,
                                      0xd2, 0x04, 0x1f, 0x00, 0xf9, 0xff, 0x5f, 0x02, 0x12, 0x00, 0xff, 0xff,
                                                  0x22, 0x8f, 0x2b, 0x98 };
    CHECK(memcmp(f, whole, sizeof whole) == 0);
    CHECK(sn_msg_decode(f, SN_FRAME_LEN, KEY, &d));
    CHECK(memcmp(&d, &m, sizeof m) == 0);

    int accepted = 0;
    for (int bit = 0; bit < SN_FRAME_LEN * 8; bit++) {
        memcpy(bad, f, sizeof bad);
        bad[bit / 8] ^= (uint8_t)(1u << (bit % 8));
        accepted += sn_msg_decode(bad, SN_FRAME_LEN, KEY, &d) ? 1 : 0;
    }
    CHECK_EQ(accepted, 0);
    CHECK(!sn_msg_decode(f, SN_FRAME_LEN - 1, KEY, &d));
    CHECK(!sn_msg_decode(f, SN_FRAME_LEN, (const uint8_t *)"another-key-0000", &d));

    /* a relay adds the time it held the frame */
    CHECK(sn_msg_relay(f, KEY, 1640));
    CHECK(sn_msg_decode(f, SN_FRAME_LEN, KEY, &d));
    CHECK_EQ(d.hops_done, 1);
    CHECK_EQ(d.hops_left, 1);
    CHECK_EQ(d.u.vote.onset_ago_ds, 185 + 16);
    CHECK_EQ(d.u.vote.rise_ago_ds, SN_NONE_U16);
    CHECK(sn_msg_relay(f, KEY, 0));
    CHECK(!sn_msg_relay(f, KEY, 0));

    /* every type survives the trip */
    for (uint8_t t = SN_T_HEALTH; t <= SN_T_COMMAND; t++) {
        memset(&m, 0, sizeof m);
        m.type = t;
        m.net = 1;
        m.src = 3;
        if (t == SN_T_HEALTH) {
            m.u.health.batt_mv = 3210;
            m.u.health.temp_c = -21;
            m.u.health.next_s = 600;
            m.u.health.uptime_h = 700;
            m.u.health.fw_minor = 1;
        } else if (t == SN_T_STATE) {
            m.u.state.state = SN_ALARM;
            m.u.state.reason = SN_R_UPSTREAM;
            m.u.state.direction = SN_DIR_DOWNSTREAM;
            m.u.state.speed_dmps = 480;
        } else if (t == SN_T_TEST) {
            m.u.test.passed = 1;
            m.u.test.coil_ohm = 273;
        } else if (t == SN_T_COMMAND) {
            m.u.command.cmd = SN_CMD_WATCH;
            m.u.command.dst = SN_UNIT_ALL;
        }
        sn_msg_encode(&m, KEY, f);
        CHECK(sn_msg_decode(f, SN_FRAME_LEN, KEY, &d));
        CHECK(memcmp(&d, &m, sizeof m) == 0);
    }
    /* a signed frame with nonsense inside is refused */
    memset(&m, 0, sizeof m);
    m.type = SN_T_STATE;
    m.u.state.state = 5;
    sn_msg_encode(&m, KEY, f);
    CHECK(!sn_msg_decode(f, SN_FRAME_LEN, KEY, &d));
}

/* ---- link ---- */

static void test_link(void)
{
    fake_t fa, fb;
    sn_hal_t ha = fake_hal(&fa), hb = fake_hal(&fb);
    sn_link_t a, b;
    sn_msg_t m = vote_msg(0, 0, 0), d;
    sn_link_init(&a, &ha, 1, 1, KEY, 2, true);
    sn_link_init(&b, &hb, 1, 2, KEY, 2, true);

    /* the frame says how long ago the shaking began when its last bit has left */
    const sn_when_t when = { .has_onset = true, .onset_ms = 10000 };
    sn_link_send(&a, &m, true, &when, 30000);
    sn_link_poll(&a, 31000);
    CHECK_EQ(fa.sent, 1);
    CHECK(sn_link_receive(&b, fa.last, SN_FRAME_LEN, &d, 500000));
    CHECK_EQ(d.u.vote.onset_ago_ds, (31000 + 1400 - 10000) / 100);

    /* duplicate and replay */
    CHECK(!sn_link_receive(&b, fa.last, SN_FRAME_LEN, &d, 500010));
    uint8_t old[SN_FRAME_LEN];
    memcpy(old, fa.last, sizeof old);

    /* b relays it once, 2 s later, and the age grows with it */
    CHECK(sn_link_pending(&b));
    sn_link_poll(&b, 502000);
    CHECK_EQ(fb.sent, 1);
    CHECK(!sn_link_pending(&b));
    CHECK(sn_msg_decode(fb.last, SN_FRAME_LEN, KEY, &d));
    CHECK_EQ(d.src, 1);
    CHECK_EQ(d.hops_done, 1);
    CHECK_EQ(d.u.vote.onset_ago_ds, 224 + (2000 + 1400) / 100);
    CHECK(!sn_link_receive(&a, fb.last, SN_FRAME_LEN, &d, 600000)); /* own echo */

    /* a busy channel delays, it does not lose */
    fa.busy = true;
    sn_link_send(&a, &m, false, NULL, 40000);
    sn_link_poll(&a, 41000);
    CHECK_EQ(fa.sent, 1);
    fa.busy = false;
    sn_link_poll(&a, 42000);
    CHECK_EQ(fa.sent, 2);

    /* after a restart of the sender new frames pass and old ones do not */
    sn_link_init(&a, &ha, 1, 1, KEY, 2, true);
    CHECK_EQ(a.nvm.boot, 2);
    sn_link_send(&a, &m, false, NULL, 1000);
    sn_link_poll(&a, 2000);
    CHECK(sn_link_receive(&b, fa.last, SN_FRAME_LEN, &d, 700000));
    CHECK(!sn_link_receive(&b, old, SN_FRAME_LEN, &d, 700010));
    /* also after the receiver has restarted, because it remembers the sender's boot count */
    sn_link_init(&b, &hb, 1, 2, KEY, 2, true);
    CHECK(!sn_link_receive(&b, old, SN_FRAME_LEN, &d, 1000));

    /* another network, a stranger */
    sn_link_t c;
    fake_t fc;
    sn_hal_t hc = fake_hal(&fc);
    sn_link_init(&c, &hc, 2, 3, KEY, 2, true);
    sn_link_send(&c, &m, false, NULL, 0);
    sn_link_poll(&c, 1000);
    CHECK(!sn_link_receive(&b, fc.last, SN_FRAME_LEN, &d, 2000));

    /* a full queue drops relays before own news */
    for (int i = 0; i < SN_TXQ; i++) {
        sn_msg_t q = vote_msg(3, 1, (uint16_t)i);
        uint8_t f[SN_FRAME_LEN];
        sn_msg_encode(&q, KEY, f);
        CHECK(sn_link_receive(&b, f, SN_FRAME_LEN, &d, 3000));
    }
    sn_link_send(&b, &m, false, NULL, 3000);
    int own = 0;
    for (int i = 0; i < SN_TXQ; i++) {
        own += b.q[i].used && !b.q[i].raw ? 1 : 0;
    }
    CHECK_EQ(own, 1);
}

/* ---- radar ---- */

static int push_all(sn_radar_parser_t *p, const uint8_t *b, int n, int32_t *mm)
{
    int got = 0;
    for (int i = 0; i < n; i++) {
        got += sn_radar_push(p, b[i], mm) ? 1 : 0;
    }
    return got;
}

static void test_radar(void)
{
    sn_radar_parser_t p;
    int32_t mm = -5;
    /* The example in the HLK-LD2413 manual: 2033.87 mm */
    const uint8_t ld[14] = { 0xF4, 0xF3, 0xF2, 0xF1, 4, 0, 0xFD, 0x3B, 0xFE, 0x44, 0xF8, 0xF7, 0xF6, 0xF5 };
    const uint8_t junk[5] = { 0xF4, 0x00, 0xF4, 0xF3, 0xF4 };
    sn_radar_init(&p, SN_RADAR_LD2413);
    CHECK_EQ(push_all(&p, ld, 14, &mm), 1);
    CHECK_EQ(mm, 2033);
    push_all(&p, junk, 5, &mm);
    mm = 0;
    int got = push_all(&p, ld, 14, &mm);
    got += push_all(&p, ld, 14, &mm);
    CHECK(got >= 1);
    CHECK_EQ(mm, 2033);

    /* Modbus, with the request printed in the DFRobot wiki */
    const uint8_t ask[8] = { 0x01, 0x03, 0x00, 0x01, 0x00, 0x01, 0xD5, 0xCA };
    uint8_t q[8];
    CHECK_EQ(sn_radar_request(SN_RADAR_SEN0676, q), 8);
    CHECK(memcmp(q, ask, 8) == 0);
    CHECK_EQ(sn_radar_request(SN_RADAR_LD2413, q), 0);
    /* 1234 mm; the CRC was worked out by a separate bitwise program */
    uint8_t reply[7] = { 1, 3, 2, 0x04, 0xD2, 0x3A, 0xD9 };
    sn_radar_init(&p, SN_RADAR_SEN0676);
    CHECK_EQ(push_all(&p, reply, 7, &mm), 1);
    CHECK_EQ(mm, 1234);
    reply[4] ^= 1;
    CHECK_EQ(push_all(&p, reply, 7, &mm), 0);
    reply[4] ^= 1;
    got = push_all(&p, reply, 7, &mm);
    got += push_all(&p, reply, 7, &mm);
    CHECK(got >= 1);
}

/* ---- level ---- */

static void test_level(void)
{
    sn_cfg_t c;
    sn_level_t l;
    sn_cfg_default(&c, 1);
    uint32_t t = 0;

    sn_level_init(&l, &c.level);
    for (int i = 0; i < 100; i++, t += 60000) { /* an ordinary flood: 2.5 m/h for 100 min */
        sn_level_update(&l, t, 8000 - (int32_t)(2500.0 * i / 60.0));
        CHECK(!l.high);
    }
    const int32_t at = l.distance_mm;
    sn_level_update(&l, t += 1000, at);
    sn_level_update(&l, t += 1000, at - 700);
    CHECK(l.high && !l.rise);
    const uint32_t first = t;
    sn_level_update(&l, t += 1000, at - 900);
    sn_level_update(&l, t += 1000, at - 1200);
    CHECK(l.rise && l.rise_sharp);
    CHECK_EQ(l.rise_ms, first);
    CHECK(l.rise_now_mm > 1150 && l.rise_now_mm <= 1200);
    for (int i = 0; i < 5; i++) {
        sn_level_update(&l, t += 1000, -1);
    }
    CHECK(l.lost && l.rise); /* drowned radar: the rise stands */
    sn_level_update(&l, t += 1000, at);
    CHECK(!l.lost && !l.rise);
    sn_level_update(&l, t += 60000, at - 900);
    CHECK(l.high && !l.rise_sharp); /* a minute since the last look: the moment is not known */

    const int32_t v[5] = { 9, 1, 5, 3, 7 };
    CHECK_EQ(sn_median(v, 5), 5);
    CHECK_EQ(sn_median(v, 0), -1);
}

/* ---- geophone ---- */

/* Feed a sine of the given ground RMS as the converter would see it; returns seconds with an episode. */
static int shake(sn_seis_t *s, double um_s, double hz, int seconds, int *k)
{
    int hits = 0;
    for (int i = 0; i < seconds * SN_ADC_SPS; i++, (*k)++) {
        double w = 2.0 * 3.14159265358979 * hz / SN_ADC_SPS;
        double code = um_s * 1.41421356 * 1000.0 / 1.457 * sin(w * *k) + ((*k * 7919) % 13 - 6);
        if (sn_seis_push(s, (int32_t)lround(code))) {
            hits += s->sustained ? 1 : 0;
        }
    }
    return hits;
}

static void test_seis(void)
{
    sn_cfg_t c;
    sn_seis_t s;
    int k = 0;
    sn_cfg_default(&c, 1);
    sn_seis_init(&s, &c.seis);
    CHECK_EQ(shake(&s, 3.0, 15.0, 120, &k), 0);
    CHECK(sn_seis_background_nm(&s) > 2500 && sn_seis_background_nm(&s) < 3300);
    CHECK_EQ(shake(&s, 100.0, 15.0, 10, &k), 0);     /* 10 s is too short */
    CHECK(s.active);
    CHECK_EQ(shake(&s, 3.0, 15.0, 60, &k), 0);
    CHECK(shake(&s, 100.0, 15.0, 40, &k) >= 20);     /* 40 s is long enough */
    CHECK(s.rms_nm > 90000 && s.rms_nm < 105000);    /* the scale is right in the pass band */
    CHECK(s.onset_age_s >= 38 && s.onset_age_s <= 41);
    CHECK(!s.strong);
    shake(&s, 1500.0, 15.0, 6, &k);
    CHECK(s.strong);

    /* 1 Hz swell and 80 Hz rain are outside the band */
    sn_seis_init(&s, &c.seis);
    k = 0;
    shake(&s, 3.0, 15.0, 120, &k);
    CHECK_EQ(shake(&s, 60.0, 1.0, 60, &k), 0);
    CHECK_EQ(shake(&s, 40.0, 80.0, 60, &k), 0);

    /* clipping is reported */
    CHECK(!s.clipped);
    for (int i = 0; i < SN_ADC_SPS; i++) {
        sn_seis_push(&s, i % 2 ? SN_ADC_FS_CODE : -SN_ADC_FS_CODE - 1);
    }
    CHECK(s.clipped);
}

/* ---- converter and recorder ---- */

static void test_adc_and_recorder(void)
{
    fake_t f;
    sn_hal_t h = fake_hal(&f);
    CHECK(sn_ads1220_start(&h));
    CHECK_EQ(f.reg[0], 0x06); /* AIN0-AIN1, gain 8 */
    CHECK_EQ(f.reg[1], 0x64); /* 175 samples/s, continuous */
    CHECK(sn_ads1220_set_idac(&h, SN_IDAC_50UA));
    CHECK_EQ(f.reg[2], 2);
    CHECK_EQ(f.reg[3], 0x60); /* leaves through AIN2 */
    f.code = -2;
    CHECK_EQ(sn_ads1220_read(&h), -2);
    f.code = 0x7fffff;
    CHECK_EQ(sn_ads1220_read(&h), 0x7fffff);

    static sn_rec_t r;
    sn_rec_init(&r, &h, 3, 9);
    int x = 0;
    for (; x < 120 * 10; x++) {
        sn_rec_push(&r, x * 100, (uint32_t)x);
    }
    CHECK_EQ(f.flash_n, 0);
    sn_rec_trigger(&r, 1);
    for (int i = 0; i < 120 * 6; i++, x++) {
        sn_rec_push(&r, x * 100, (uint32_t)x);
    }
    CHECK_EQ(f.flash_n, 12); /* ten pages from before the trigger and two after it */
    CHECK_EQ(f.flash_at[0], 998);
    CHECK_EQ(f.flash_at[2], 0); /* wraps round */
    bool good = true;
    for (int p = 0; p < f.flash_n; p++) {
        sn_rec_page_t g;
        memcpy(&g, f.flash[p], sizeof g);
        good = good && g.magic == SN_REC_MAGIC && g.unit == 3 && g.boot == 9 && g.index == (uint32_t)p;
        for (int i = 0; i < SN_REC_SAMPLES; i++) {
            int want = (p * 120 + i) * 100, have = g.v[i] * (1 << g.shift);
            good = good && have <= want && want - have < (1 << g.shift);
        }
    }
    CHECK(good);
    f.flash_bad = true;
    sn_rec_trigger(&r, 1);
    for (int i = 0; i < 240; i++) {
        sn_rec_push(&r, 1, 0);
    }
    CHECK(r.failed);
}

/* ---- voting ---- */

static void cast(sn_net_t *n, int unit, uint8_t ev, uint32_t onset, uint32_t now)
{
    const sn_cast_t v = { .evidence = ev, .has_onset = (ev & SN_E_SHAKE) != 0, .onset_ms = onset,
                          .rms_dums = 3000, .rise_cm = (ev & SN_E_RISE) != 0 ? 120 : 0 };
    sn_vote_heard(n, (uint8_t)unit, SN_F_SEIS_OK | SN_F_LEVEL_OK, now);
    sn_vote_cast(n, (uint8_t)unit, &v, now);
    sn_vote_eval(n, now);
}

static void test_vote(void)
{
    sn_cfg_t c;
    sn_net_t n;
    sn_cfg_default(&c, 1);
    const uint8_t S = SN_E_SHAKE, STRONG = SN_E_SHAKE | SN_E_STRONG, RISE = SN_E_SHAKE | SN_E_RISE;
    const uint32_t T = 1000000;

    /* one unit alone, however sure, is not an alarm */
    sn_vote_init(&n, &c.vote, 1);
    cast(&n, 1, STRONG | SN_E_RISE, T, T);
    CHECK(n.state == SN_WATCH && n.reason == SN_R_SINGLE_ALONE);
    sn_vote_heard(&n, 2, 0, T);
    sn_vote_eval(&n, T);
    CHECK(n.reason == SN_R_SINGLE);

    /* two that only shake: soft. Firm evidence in one of them: alarm, with speed */
    cast(&n, 2, S, T + 100000, T + 120000);
    CHECK(n.state == SN_ALARM && n.reason == SN_R_AGREE);
    CHECK(n.direction == SN_DIR_DOWNSTREAM);
    CHECK_EQ(n.speed_dmps, 100); /* 1000 m in 100 s */
    sn_vote_init(&n, &c.vote, 1);
    cast(&n, 1, S, T, T);
    cast(&n, 2, S, T + 100000, T + 120000);
    CHECK(n.state == SN_WATCH && n.reason == SN_R_SOFT);

    /* the same firm evidence in upstream order: no alarm */
    sn_vote_init(&n, &c.vote, 1);
    cast(&n, 2, STRONG, T, T + 20000);
    cast(&n, 1, STRONG, T + 100000, T + 120000);
    CHECK(n.state == SN_WATCH && n.reason == SN_R_UPSTREAM && n.direction == SN_DIR_UPSTREAM);
    /* but not if the water rises as well */
    cast(&n, 1, RISE, T + 100000, T + 125000);
    CHECK(n.state == SN_ALARM);

    /* all at once: earthquake, until it has lasted too long */
    sn_vote_init(&n, &c.vote, 1);
    for (uint32_t t = 0; t <= 85000; t += 5000) {
        cast(&n, 1, STRONG, T, T + t);
        cast(&n, 2, STRONG, T + 1000, T + t);
        cast(&n, 3, STRONG, T + 2000, T + t);
        CHECK(n.state == SN_WATCH && n.reason == SN_R_COMMON && n.direction == SN_DIR_TOGETHER);
    }
    cast(&n, 1, STRONG, T, T + 95000);
    cast(&n, 2, STRONG, T + 1000, T + 95000);
    CHECK(n.state == SN_ALARM);

    /* a rise during an earthquake is never discounted */
    sn_vote_init(&n, &c.vote, 1);
    cast(&n, 1, SN_E_RISE, 0, T);
    cast(&n, 2, SN_E_RISE, 0, T + 200000);
    CHECK(n.state == SN_ALARM);

    /* a neighbour that shakes and then falls silent is firm evidence, a goodbye is not */
    for (int goodbye = 0; goodbye < 2; goodbye++) {
        sn_vote_init(&n, &c.vote, 2);
        cast(&n, 1, S, T, T + 20000);
        cast(&n, 2, S, T + 60000, T + 30000);
        CHECK(n.reason == SN_R_SOFT);
        if (goodbye != 0) {
            sn_vote_heard(&n, 1, SN_F_SHUTDOWN, T + 31000);
        }
        for (uint32_t t = 35000; t <= 65000; t += 5000) {
            cast(&n, 2, S, T + 60000, T + t);
        }
        CHECK_EQ(n.state, goodbye != 0 ? SN_WATCH : SN_ALARM);
        CHECK_EQ(n.alive_mask, goodbye != 0 ? 2 : 3);
    }
    /* silence after weak shaking may be a lost radio frame: not firm */
    sn_vote_init(&n, &c.vote, 2);
    const sn_cast_t weak = { .evidence = S, .has_onset = true, .onset_ms = T, .rms_dums = 400 };
    sn_vote_heard(&n, 1, 0, T + 20000);
    sn_vote_cast(&n, 1, &weak, T + 20000);
    cast(&n, 2, S, T + 60000, T + 80000);
    CHECK(n.reason == SN_R_SOFT);
    /* a unit that votes once a minute is not lost after 20 s */
    sn_vote_init(&n, &c.vote, 2);
    const sn_cast_t slow = { .evidence = S, .has_onset = true, .onset_ms = T, .rms_dums = 3000, .duration_s = 700 };
    sn_vote_heard(&n, 1, 0, T + 700000);
    sn_vote_cast(&n, 1, &slow, T + 700000);
    cast(&n, 2, S, T + 600000, T + 745000);
    CHECK(n.reason == SN_R_SOFT);

    /* cancel, and a new episode afterwards */
    sn_vote_init(&n, &c.vote, 1);
    cast(&n, 1, STRONG, T, T);
    cast(&n, 2, STRONG, T + 60000, T + 80000);
    CHECK(n.state == SN_ALARM);
    sn_vote_cancel(&n, T + 90000);
    cast(&n, 1, STRONG, T, T + 95000);
    cast(&n, 2, STRONG, T + 60000, T + 95000);
    CHECK(n.state == SN_NORMAL && n.reason == SN_R_CANCELLED);
    cast(&n, 1, STRONG, T + 200000, T + 220000);
    cast(&n, 2, STRONG, T + 260000, T + 280000);
    CHECK(n.state == SN_ALARM);

    /* clocks wrap after 49 days */
    sn_vote_init(&n, &c.vote, 1);
    const uint32_t W = 0xFFFFFFFFu - 50000u;
    cast(&n, 1, STRONG, W, W + 20000);
    cast(&n, 2, S, W + 100000, W + 120000);
    CHECK(n.state == SN_ALARM && n.speed_dmps == 100);
}

/* ---- gateway ---- */

static void test_gate(void)
{
    sn_gate_t g;
    sn_msg_t m;
    memset(&m, 0, sizeof m);
    m.net = 1;
    m.type = SN_T_HEALTH;
    m.flags = SN_F_SEIS_OK | SN_F_LEVEL_OK;
    m.u.health.next_s = 600;
    m.u.health.batt_mv = 3300;
    sn_gate_init(&g);
    for (uint8_t u = 1; u <= 3; u++) {
        m.src = u;
        CHECK(!sn_gate_on_msg(&g, &m, 1000));
    }
    CHECK_EQ(sn_gate_poll(&g, 1000 + 1800000), 0);
    m.src = 2; /* unit 2 says goodbye */
    m.flags |= SN_F_SHUTDOWN | SN_F_BATT_LOW;
    sn_gate_on_msg(&g, &m, 1700000);
    CHECK_EQ(sn_gate_poll(&g, 1761000), 2);
    CHECK_EQ(g.u[1].gone, SN_GONE_BATTERY);
    sn_msg_t v = vote_msg(3, 1, 1); /* unit 3 shakes, then nothing */
    sn_gate_on_msg(&g, &v, 1770000);
    CHECK_EQ(sn_gate_poll(&g, 1799000), 0);
    CHECK_EQ(sn_gate_poll(&g, 1801000), 3);
    CHECK_EQ(g.u[2].gone, SN_GONE_AFTER_SHAKING);
    CHECK_EQ(sn_gate_poll(&g, 1801000), 0);
    m.src = 3;
    m.flags = SN_F_SEIS_OK | SN_F_LEVEL_OK;
    CHECK(sn_gate_on_msg(&g, &m, 1810000)); /* it is back */
    sn_gate_init(&g);
    m.src = 1;
    sn_gate_on_msg(&g, &m, 0);
    CHECK_EQ(sn_gate_poll(&g, 1811000), 1);
    CHECK_EQ(g.u[0].gone, SN_GONE_SUDDEN);
}

static void test_json(void)
{
    sn_gate_t g;
    char s[1024], shorty[300];
    sn_msg_t m = vote_msg(2, 7, 300);
    sn_gate_init(&g);
    sn_gate_on_msg(&g, &m, 0);
    const sn_line_t l = { .time = "2026-01-01T00:00:00.000Z", .time_ok = true, .line = 1, .rssi_dbm = -95,
                          .snr_db = 5, .key = (const uint8_t *)"EXAMPLE-LINE-KEY", .key_len = 16 };
    int n = sn_json_message(&m, &g, &l, s, sizeof s);
    CHECK_EQ(n, strlen(s));
    CHECK(strstr(s, "\"site\":\"n1-u2\"") != NULL);
    CHECK(strstr(s, "\"signal_um_s\":123.4,") != NULL);
    CHECK(strstr(s, "\"rise_m\":-0.07") != NULL);
    CHECK(strstr(s, "\"onset_ago_s\":18.5") != NULL);
    CHECK(strstr(s, "\"rise_ago_s\":null") != NULL);
    char *sig = strstr(s, ",\"sig\":\"");
    CHECK(sig != NULL && strlen(sig) == 8 + 64 + 2);
    CHECK_EQ(sn_json_message(&m, &g, &l, shorty, sizeof shorty), -1);
    CHECK(sn_json_link(1, 2, &g, &l, 77, s, sizeof s) > 0);
    CHECK(strstr(s, "\"silent_s\":77") != NULL);
}

/* The format of the alarm software. The two expected lines were made with Python's json and hmac. */
static void test_site(void)
{
    sn_gate_t g;
    sn_site_t w;
    char s[SN_SITE_MAX + 1], small[100];
    sn_msg_t v = vote_msg(2, 7, 300), a;
    sn_site_clock_t c = { .utc_s = 1835481590u, .time_ok = true, .key = (const uint8_t *)"EXAMPLE-LINE-KEY", .key_len = 16 };
    v.flags = SN_F_SEIS_OK | SN_F_LEVEL_OK;
    v.u.vote.vote = SN_VOTE_FLOW;
    v.u.vote.duration_s = 20;
    v.u.vote.onset_ago_ds = 98;
    sn_gate_init(&g);
    sn_site_init(&w);
    sn_gate_on_msg(&g, &v, 50000);
    CHECK_EQ(sn_site_line(&w, &g, &v, &c, small, sizeof small), -1);
    CHECK(sn_site_line(&w, &g, &v, &c, s, sizeof s) > 0); /* sure, but the others have not agreed */
    CHECK(strcmp(s, "{\"batt\":null,\"health\":64,\"interval\":10,\"level\":39.8,\"seq\":0,\"site\":\"n1-u2\",\"state\":\"WATCH\",\"t\":\"2028-02-29T23:59:50Z\",\"unit\":\"ratio\",\"v\":1,\"sig\":\"83b9ff1833dd5b1b4b2e0ce398b9cfea\"}") == 0);
    memset(&a, 0, sizeof a);
    a.type = SN_T_STATE;
    a.net = 1;
    a.src = 3;
    a.flags = SN_F_SEIS_OK | SN_F_LEVEL_OK;
    a.u.state.state = SN_ALARM;
    a.u.state.reason = SN_R_AGREE;
    sn_gate_on_msg(&g, &a, 50100);
    CHECK(sn_site_line(&w, &g, &v, &c, s, sizeof s) > 0); /* agreed: FLOW, at the time it began */
    CHECK(strcmp(s, "{\"batt\":null,\"health\":0,\"interval\":10,\"level\":39.8,\"seq\":1,\"site\":\"n1-u2\",\"state\":\"FLOW\",\"t\":\"2028-02-29T23:59:41Z\",\"unit\":\"ratio\",\"v\":1,\"sig\":\"1b5dbfc22d0f68a875198461fa2e8d83\"}") == 0);
    CHECK(sn_site_line(&w, &g, &v, &c, s, sizeof s) > 0);
    CHECK(strstr(s, "\"state\":\"FLOW\",\"t\":\"2028-02-29T23:59:50Z\"") != NULL);
    CHECK(sn_site_line(&w, &g, &a, &c, s, sizeof s) > 0); /* unit 3 itself feels nothing */
    CHECK(strstr(s, "\"site\":\"n1-u3\",\"state\":\"OK\"") != NULL);

    a.u.state.state = SN_WATCH; /* later: together with the neighbour, so an earthquake */
    a.u.state.reason = SN_R_COMMON;
    sn_gate_on_msg(&g, &a, 400000);
    sn_gate_on_msg(&g, &v, 400000);
    CHECK(sn_site_line(&w, &g, &v, &c, s, sizeof s) > 0 && strstr(s, "WATCH") != NULL);
    a.u.state.reason = SN_R_SINGLE_ALONE; /* no neighbour alive */
    sn_gate_on_msg(&g, &a, 400000);
    CHECK(sn_site_line(&w, &g, &v, &c, s, sizeof s) > 0 && strstr(s, "FLOW") != NULL);
    v.flags |= SN_F_TEST;
    sn_gate_on_msg(&g, &v, 400000);
    c.utc_s++;
    CHECK(sn_site_line(&w, &g, &v, &c, s, sizeof s) > 0);
    CHECK(strstr(s, "\"state\":\"TEST\",\"t\":\"2028-02-29T23:59:51Z\"") != NULL);
    v.flags = SN_F_BATT_LOW;
    v.boot++;
    c.time_ok = false;
    c.utc_s += 9; /* the 29th of February has passed */
    sn_gate_on_msg(&g, &v, 400000);
    CHECK(sn_site_line(&w, &g, &v, &c, s, sizeof s) > 0);
    CHECK(strstr(s, "\"health\":79,") != NULL); /* battery, geophone, radar, clock, restarted */
    CHECK(strstr(s, "\"state\":\"FAULT\",\"t\":\"2028-03-01T00:00:00Z\"") != NULL);
    a.type = SN_T_COMMAND;
    CHECK_EQ(sn_site_line(&w, &g, &a, &c, s, sizeof s), 0);
}

int main(void)
{
    test_site();
    test_hashes();
    test_message();
    test_link();
    test_radar();
    test_level();
    test_seis();
    test_adc_and_recorder();
    test_vote();
    test_gate();
    test_json();
    printf("units: %d checks, %d failed; one unit needs %u bytes of RAM\n", checks_run, checks_failed,
           (unsigned)sizeof(sn_node_t));
    return checks_failed == 0 ? 0 : 1;
}
