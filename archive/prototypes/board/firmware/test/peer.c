/* The other side of the radio, built from the unchanged code in sensornode/firmware/src:
 * a gateway that checks frames and writes its signed lines, and units that send votes. */
#include <stdio.h>
#include <string.h>

#include "sn_gate.h"
#include "sn_json.h"
#include "sn_link.h"
#include "sn_msg.h"

static sn_link_t link_;
static sn_gate_t gate;
static uint8_t key[16];
static uint8_t last_sent[SN_FRAME_LEN];
static bool have_sent;
static uint32_t lines;

static bool nvm_read(void *c, void *b, size_t n) { (void)c; (void)b; (void)n; return false; }
static bool nvm_write(void *c, const void *b, size_t n) { (void)c; (void)b; (void)n; return true; }
static bool busy(void *c) { (void)c; return false; }
static uint32_t airtime(void *c, size_t n, bool wake) { (void)c; (void)n; return wake ? 1295 : 226; }
static bool send(void *c, const uint8_t *b, size_t n, bool wake)
{
    (void)c; (void)wake;
    memcpy(last_sent, b, n);
    have_sent = true;
    return true;
}
static const sn_hal_t hal = { .nvm_read = nvm_read, .nvm_write = nvm_write, .radio_busy = busy,
                              .radio_airtime_ms = airtime, .radio_send = send };

void gw_init(const uint8_t *k)
{
    memcpy(key, k, 16);
    sn_link_init(&link_, &hal, 1, SN_GATEWAY_ID, key, 2, false);
    sn_gate_init(&gate);
    lines = 0;
}

/* Returns the length of the gateway's JSON line, 0 if the frame is refused. */
int gw_receive(const uint8_t *frame, int len, uint32_t now_ms, char *text, int room)
{
    static const char line_key[] = "EXAMPLE-LINE-KEY";
    sn_msg_t m;
    if (!sn_link_receive(&link_, frame, len, &m, now_ms)) {
        return 0;
    }
    (void)sn_gate_on_msg(&gate, &m, now_ms);
    char when[32];
    snprintf(when, sizeof when, "2026-01-01T00:%02u:%02u.%03uZ", now_ms / 60000 % 60, now_ms / 1000 % 60, now_ms % 1000);
    const sn_line_t l = { .time = when, .time_ok = true, .line = ++lines, .rssi_dbm = -95, .snr_db = 5,
                          .key = (const uint8_t *)line_key, .key_len = sizeof line_key - 1 };
    return sn_json_message(&m, &gate, &l, text, (size_t)room);
}

/* v: type, src, flags, evidence, vote, state, reason, onset ago (0.1 s), passed, ohm, swing, distance, faults, boot, seq */
int decode(const uint8_t *frame, int len, const uint8_t *k, int *v)
{
    sn_msg_t m;
    if (!sn_msg_decode(frame, len, k, &m)) {
        return 0;
    }
    memset(v, 0, 16 * sizeof *v);
    v[0] = m.type; v[1] = m.src; v[2] = m.flags; v[13] = m.boot; v[14] = m.seq;
    if (m.type == SN_T_VOTE) {
        v[3] = m.u.vote.evidence; v[4] = m.u.vote.vote; v[7] = m.u.vote.onset_ago_ds; v[11] = m.u.vote.distance_cm;
        v[15] = m.u.vote.rms_dums;
    } else if (m.type == SN_T_STATE) {
        v[5] = m.u.state.state; v[6] = m.u.state.reason; v[7] = m.u.state.onset_ago_ds;
    } else if (m.type == SN_T_TEST) {
        v[8] = m.u.test.passed; v[9] = m.u.test.coil_ohm; v[10] = m.u.test.ring_dmv; v[11] = m.u.test.distance_cm;
        v[12] = m.u.test.faults;
    } else if (m.type == SN_T_HEALTH) {
        v[12] = m.u.health.faults; v[11] = m.u.health.distance_cm; v[15] = m.u.health.batt_mv;
        v[9] = m.u.health.temp_c;
    }
    return 1;
}

static void finish(sn_msg_t *m, int src, int seq, const uint8_t *k, uint8_t *out)
{
    m->net = 1;
    m->src = (uint8_t)src;
    m->boot = 3;
    m->seq = (uint16_t)seq;
    m->hops_left = 0;
    sn_msg_encode(m, k, out);
}

void make_state(int src, int seq, int state, int reason, const uint8_t *k, uint8_t *out)
{
    sn_msg_t m;
    memset(&m, 0, sizeof m);
    m.type = SN_T_STATE;
    m.flags = SN_F_SEIS_OK | SN_F_LEVEL_OK;
    m.u.state.state = (uint8_t)state;
    m.u.state.reason = (uint8_t)reason;
    m.u.state.flow_mask = 6;
    m.u.state.alive_mask = 7;
    m.u.state.onset_ago_ds = 300;
    m.u.state.speed_dmps = SN_NONE_U16;
    finish(&m, src, seq, k, out);
}

void make_vote(int src, int seq, int vote, int evidence, int onset_ds, int rise_ds, int rise_cm, const uint8_t *k, uint8_t *out)
{
    sn_msg_t m;
    memset(&m, 0, sizeof m);
    m.type = SN_T_VOTE;
    m.flags = SN_F_SEIS_OK | SN_F_LEVEL_OK;
    m.u.vote.vote = (uint8_t)vote;
    m.u.vote.evidence = (uint8_t)evidence;
    m.u.vote.onset_ago_ds = (uint16_t)onset_ds;
    m.u.vote.rise_ago_ds = (uint16_t)rise_ds;
    m.u.vote.rms_dums = 5000;
    m.u.vote.background_dums = 30;
    m.u.vote.rise_cm = (int16_t)rise_cm;
    m.u.vote.distance_cm = 450;
    m.u.vote.duration_s = 30;
    finish(&m, src, seq, k, out);
}

void make_command(int seq, int cmd, int dst, const uint8_t *k, uint8_t *out)
{
    sn_msg_t m;
    memset(&m, 0, sizeof m);
    m.type = SN_T_COMMAND;
    m.u.command.cmd = (uint8_t)cmd;
    m.u.command.dst = (uint8_t)dst;
    finish(&m, SN_GATEWAY_ID, seq, k, out);
}
