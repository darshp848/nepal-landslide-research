#include "sn_msg.h"

#include <string.h>

#include "sn_siphash.h"

static void p16(uint8_t *p, uint16_t v)
{
    p[0] = (uint8_t)(v & 0xffu);
    p[1] = (uint8_t)(v >> 8);
}

static uint16_t g16(const uint8_t *p)
{
    return (uint16_t)(p[0] | ((unsigned)p[1] << 8));
}

static int16_t s16(uint16_t v)
{
    return (int16_t)(v < 0x8000u ? (int32_t)v : (int32_t)v - 0x10000);
}

static uint32_t tag(const uint8_t *frame, const uint8_t key[16])
{
    return (uint32_t)(sn_siphash24(key, frame, SN_FRAME_LEN - 4) & 0xffffffffu);
}

static void sign(uint8_t *frame, const uint8_t key[16])
{
    uint32_t t = tag(frame, key);
    p16(frame + 24, (uint16_t)(t & 0xffffu));
    p16(frame + 26, (uint16_t)(t >> 16));
}

void sn_msg_encode(const sn_msg_t *m, const uint8_t key[16], uint8_t o[SN_FRAME_LEN])
{
    memset(o, 0, SN_FRAME_LEN);
    o[0] = (uint8_t)((SN_MSG_VERSION << 4) | (m->type & 0x0f));
    o[1] = m->net;
    o[2] = m->src;
    o[3] = (uint8_t)((m->hops_done << 4) | (m->hops_left & 0x0f));
    p16(o + 4, m->boot);
    p16(o + 6, m->seq);
    o[8] = m->flags;
    switch (m->type) {
    case SN_T_HEALTH:
        o[9] = m->u.health.faults;
        p16(o + 10, m->u.health.batt_mv);
        o[12] = (uint8_t)m->u.health.temp_c;
        o[13] = m->u.health.peers;
        p16(o + 14, m->u.health.background_dums);
        p16(o + 16, m->u.health.distance_cm);
        p16(o + 18, m->u.health.uptime_h);
        p16(o + 20, m->u.health.next_s);
        o[22] = (uint8_t)((m->u.health.fw_major << 4) | (m->u.health.fw_minor & 0x0f));
        break;
    case SN_T_VOTE:
        o[9] = (uint8_t)((m->u.vote.vote << 6) | (m->u.vote.evidence & 0x3f));
        p16(o + 10, m->u.vote.onset_ago_ds);
        p16(o + 12, m->u.vote.rms_dums);
        p16(o + 14, m->u.vote.background_dums);
        p16(o + 16, (uint16_t)m->u.vote.rise_cm);
        p16(o + 18, m->u.vote.distance_cm);
        p16(o + 20, m->u.vote.duration_s);
        p16(o + 22, m->u.vote.rise_ago_ds);
        break;
    case SN_T_STATE:
        o[9] = (uint8_t)((m->u.state.state << 4) | (m->u.state.reason & 0x0f));
        o[10] = m->u.state.flow_mask;
        o[11] = m->u.state.suspect_mask;
        o[12] = m->u.state.alive_mask;
        o[13] = m->u.state.direction;
        p16(o + 14, m->u.state.onset_ago_ds);
        p16(o + 16, m->u.state.speed_dmps);
        p16(o + 18, m->u.state.max_rise_cm);
        p16(o + 20, m->u.state.max_rms_dums);
        break;
    case SN_T_TEST:
        o[9] = m->u.test.passed;
        o[10] = m->u.test.faults;
        p16(o + 12, m->u.test.coil_ohm);
        p16(o + 14, m->u.test.ring_dmv);
        p16(o + 16, m->u.test.distance_cm);
        p16(o + 18, m->u.test.batt_mv);
        break;
    case SN_T_COMMAND:
        o[9] = m->u.command.cmd;
        o[10] = m->u.command.dst;
        break;
    default:
        break;
    }
    sign(o, key);
}

bool sn_msg_decode(const uint8_t *in, int len, const uint8_t key[16], sn_msg_t *m)
{
    if (len != SN_FRAME_LEN || (in[0] >> 4) != SN_MSG_VERSION) {
        return false;
    }
    uint32_t t = tag(in, key);
    if ((uint32_t)g16(in + 24) != (t & 0xffffu) || (uint32_t)g16(in + 26) != (t >> 16)) {
        return false;
    }
    memset(m, 0, sizeof *m);
    m->type = in[0] & 0x0f;
    m->net = in[1];
    m->src = in[2];
    m->hops_done = in[3] >> 4;
    m->hops_left = in[3] & 0x0f;
    m->boot = g16(in + 4);
    m->seq = g16(in + 6);
    m->flags = in[8];
    switch (m->type) {
    case SN_T_HEALTH:
        m->u.health.faults = in[9];
        m->u.health.batt_mv = g16(in + 10);
        m->u.health.temp_c = (int8_t)(in[12] < 0x80 ? in[12] : in[12] - 0x100);
        m->u.health.peers = in[13];
        m->u.health.background_dums = g16(in + 14);
        m->u.health.distance_cm = g16(in + 16);
        m->u.health.uptime_h = g16(in + 18);
        m->u.health.next_s = g16(in + 20);
        m->u.health.fw_major = in[22] >> 4;
        m->u.health.fw_minor = in[22] & 0x0f;
        return true;
    case SN_T_VOTE:
        m->u.vote.vote = in[9] >> 6;
        m->u.vote.evidence = in[9] & 0x3f;
        m->u.vote.onset_ago_ds = g16(in + 10);
        m->u.vote.rms_dums = g16(in + 12);
        m->u.vote.background_dums = g16(in + 14);
        m->u.vote.rise_cm = s16(g16(in + 16));
        m->u.vote.distance_cm = g16(in + 18);
        m->u.vote.duration_s = g16(in + 20);
        m->u.vote.rise_ago_ds = g16(in + 22);
        return m->u.vote.vote <= SN_VOTE_FLOW;
    case SN_T_STATE:
        m->u.state.state = in[9] >> 4;
        m->u.state.reason = in[9] & 0x0f;
        m->u.state.flow_mask = in[10];
        m->u.state.suspect_mask = in[11];
        m->u.state.alive_mask = in[12];
        m->u.state.direction = in[13];
        m->u.state.onset_ago_ds = g16(in + 14);
        m->u.state.speed_dmps = g16(in + 16);
        m->u.state.max_rise_cm = g16(in + 18);
        m->u.state.max_rms_dums = g16(in + 20);
        return m->u.state.state <= SN_ALARM && m->u.state.reason <= SN_R_UPSTREAM &&
               m->u.state.direction <= SN_DIR_TOGETHER;
    case SN_T_TEST:
        m->u.test.passed = in[9];
        m->u.test.faults = in[10];
        m->u.test.coil_ohm = g16(in + 12);
        m->u.test.ring_dmv = g16(in + 14);
        m->u.test.distance_cm = g16(in + 16);
        m->u.test.batt_mv = g16(in + 18);
        return m->u.test.passed <= 1;
    case SN_T_COMMAND:
        m->u.command.cmd = in[9];
        m->u.command.dst = in[10];
        return m->u.command.cmd >= SN_CMD_PING && m->u.command.cmd <= SN_CMD_WATCH;
    default:
        return false;
    }
}

static void older(uint8_t *field, uint32_t held_ms)
{
    uint32_t v = g16(field);
    if (v != SN_NONE_U16) {
        v += (held_ms + 50u) / 100u;
        p16(field, v > 65534u ? 65534u : (uint16_t)v);
    }
}

bool sn_msg_relay(uint8_t frame[SN_FRAME_LEN], const uint8_t key[16], uint32_t held_ms)
{
    unsigned done = frame[3] >> 4, left = frame[3] & 0x0f;
    if (left == 0 || done == 15) {
        return false;
    }
    frame[3] = (uint8_t)(((done + 1) << 4) | (left - 1));
    if ((frame[0] & 0x0f) == SN_T_VOTE) {
        older(frame + 10, held_ms);
        older(frame + 22, held_ms);
    } else if ((frame[0] & 0x0f) == SN_T_STATE) {
        older(frame + 14, held_ms);
    }
    sign(frame, key);
    return true;
}
