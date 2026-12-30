#include "sn_json.h"

#include <stdarg.h>
#include <stdio.h>

#include "sn_sha256.h"

typedef struct {
    char *p;
    size_t left;
    int total;
    bool bad;
} out_t;

static void put(out_t *o, const char *fmt, ...)
{
    va_list a;
    va_start(a, fmt);
    int k = o->bad ? -1 : vsnprintf(o->p, o->left, fmt, a);
    va_end(a);
    if (k < 0 || (size_t)k >= o->left) {
        o->bad = true;
        return;
    }
    o->p += k;
    o->left -= (size_t)k;
    o->total += k;
}

static void tenth(out_t *o, const char *name, unsigned v)
{
    if (v == SN_NONE_U16) {
        put(o, ",\"%s\":null", name);
    } else {
        put(o, ",\"%s\":%u.%u", name, v / 10u, v % 10u);
    }
}

static void metres(out_t *o, const char *name, unsigned cm)
{
    if (cm == SN_NONE_U16) {
        put(o, ",\"%s\":null", name);
    } else {
        put(o, ",\"%s\":%u.%02u", name, cm / 100u, cm % 100u);
    }
}

static void units(out_t *o, const char *name, unsigned mask)
{
    bool first = true;
    put(o, ",\"%s\":[", name);
    for (unsigned u = 1; u <= 8; u++) {
        if ((mask >> (u - 1)) & 1u) {
            put(o, first ? "%u" : ",%u", u);
            first = false;
        }
    }
    put(o, "]");
}

static void words(out_t *o, const char *name, unsigned bits, const char *const *w, unsigned n)
{
    bool first = true;
    put(o, ",\"%s\":[", name);
    for (unsigned i = 0; i < n; i++) {
        if ((bits >> i) & 1u) {
            put(o, first ? "\"%s\"" : ",\"%s\"", w[i]);
            first = false;
        }
    }
    put(o, "]");
}

static const char *b(unsigned v)
{
    return v != 0 ? "true" : "false";
}

/* The part every line has. */
static void head(out_t *o, uint8_t net, uint8_t unit, const sn_gate_t *g, const sn_line_t *l)
{
    static const char *const state[] = { "normal", "watch", "alarm" };
    const uint8_t both = SN_F_SEIS_OK | SN_F_LEVEL_OK;
    const bool is_unit = unit >= 1 && unit <= SN_GATE_UNITS;
    const sn_unit_view_t none = { .rms_dums = SN_NONE_U16 };
    const sn_unit_view_t *u = is_unit ? &g->u[unit - 1] : &none;
    const char *health = !is_unit                 ? "none"
                         : u->silent              ? "silent"
                         : (u->flags & both) == 0 ? "failed"
                         : (u->flags & both) != both || u->faults != 0 || (u->flags & SN_F_BATT_LOW) != 0
                             ? "degraded" : "ok";
    put(o, "{\"v\":1,\"site\":\"n%u-u%u\",\"time\":\"%s\",\"time_ok\":%s,\"line\":%lu", net, unit,
        l->time, l->time_ok ? "true" : "false", (unsigned long)l->line);
    put(o, ",\"state\":\"%s\"", state[g->state]);
    tenth(o, "signal_um_s", u->rms_dums);
    if (u->batt_mv == 0) {
        put(o, ",\"battery_mv\":null");
    } else {
        put(o, ",\"battery_mv\":%u", u->batt_mv);
    }
    put(o, ",\"health\":\"%s\"", health);
}

/* Close the line. The signature covers every byte before the comma in front of "sig". */
static int close_line(out_t *o, const char *buf, const sn_line_t *l)
{
    uint8_t mac[32];
    if (o->bad) {
        return -1;
    }
    sn_hmac_sha256(l->key, l->key_len, (const uint8_t *)buf, (size_t)o->total, mac);
    put(o, ",\"sig\":\"");
    for (int i = 0; i < 32; i++) {
        put(o, "%02x", mac[i]);
    }
    put(o, "\"}");
    return o->bad ? -1 : o->total;
}

int sn_json_message(const sn_msg_t *m, const sn_gate_t *g, const sn_line_t *l, char *buf, size_t n)
{
    static const char *const type[] = { "?", "health", "vote", "state", "test", "command" };
    static const char *const vote[] = { "none", "suspect", "flow", "?" };
    static const char *const state[] = { "normal", "watch", "alarm" };
    static const char *const reason[] = { "none", "single", "single_alone", "soft",
                                          "common_start", "agree", "cancelled", "upstream" };
    static const char *const dir[] = { "unknown", "downstream", "upstream", "together" };
    static const char *const evidence[] = { "shake", "strong", "long", "rise", "echo_lost" };
    static const char *const fault[] = { "adc", "geophone_open", "geophone_short", "geophone_stuck",
                                         "geophone_noisy", "radar_silent", "radar_echo", "flash" };
    static const char *const cmd[] = { "?", "ping", "selftest", "drill", "cancel", "watch" };
    out_t o = { buf, n, 0, false };

    head(&o, m->net, m->src, g, l);
    put(&o, ",\"type\":\"%s\",\"test\":%s,\"net\":%u,\"unit\":%u,\"boot\":%u,\"seq\":%u",
        type[m->type <= SN_T_COMMAND ? m->type : 0], b(m->flags & SN_F_TEST), m->net, m->src,
        m->boot, m->seq);
    put(&o, ",\"hops\":%u,\"rssi_dbm\":%d,\"snr_db\":%d", m->hops_done, l->rssi_dbm, l->snr_db);
    put(&o, ",\"geophone_ok\":%s,\"radar_ok\":%s,\"learning\":%s,\"battery_low\":%s,\"clipped\":%s",
        b(m->flags & SN_F_SEIS_OK), b(m->flags & SN_F_LEVEL_OK), b(m->flags & SN_F_LEARNING),
        b(m->flags & SN_F_BATT_LOW), b(m->flags & SN_F_CLIPPED));
    switch (m->type) {
    case SN_T_HEALTH:
        words(&o, "faults", m->u.health.faults, fault, 8);
        put(&o, ",\"switching_off\":%s,\"next_s\":%u,\"temp_c\":%d", b(m->flags & SN_F_SHUTDOWN),
            m->u.health.next_s, m->u.health.temp_c);
        units(&o, "units_heard", m->u.health.peers);
        tenth(&o, "background_um_s", m->u.health.background_dums);
        metres(&o, "distance_m", m->u.health.distance_cm);
        put(&o, ",\"uptime_h\":%u,\"fw\":\"%u.%u\"", m->u.health.uptime_h, m->u.health.fw_major,
            m->u.health.fw_minor);
        break;
    case SN_T_VOTE:
        put(&o, ",\"vote\":\"%s\"", vote[m->u.vote.vote & 3u]);
        words(&o, "evidence", m->u.vote.evidence, evidence, 5);
        tenth(&o, "onset_ago_s", m->u.vote.onset_ago_ds);
        tenth(&o, "background_um_s", m->u.vote.background_dums);
        put(&o, ",\"rise_m\":%s%d.%02d", m->u.vote.rise_cm < 0 ? "-" : "",
            (m->u.vote.rise_cm < 0 ? -m->u.vote.rise_cm : m->u.vote.rise_cm) / 100,
            (m->u.vote.rise_cm < 0 ? -m->u.vote.rise_cm : m->u.vote.rise_cm) % 100);
        metres(&o, "distance_m", m->u.vote.distance_cm);
        tenth(&o, "rise_ago_s", m->u.vote.rise_ago_ds);
        put(&o, ",\"duration_s\":%u", m->u.vote.duration_s);
        break;
    case SN_T_STATE:
        put(&o, ",\"unit_state\":\"%s\",\"reason\":\"%s\",\"direction\":\"%s\"", state[m->u.state.state],
            reason[m->u.state.reason], dir[m->u.state.direction & 3u]);
        units(&o, "units_flow", m->u.state.flow_mask);
        units(&o, "units_suspect", m->u.state.suspect_mask);
        units(&o, "units_alive", m->u.state.alive_mask);
        tenth(&o, "onset_ago_s", m->u.state.onset_ago_ds);
        tenth(&o, "front_speed_m_s", m->u.state.speed_dmps);
        metres(&o, "max_rise_m", m->u.state.max_rise_cm);
        tenth(&o, "max_rms_um_s", m->u.state.max_rms_dums);
        break;
    case SN_T_TEST:
        put(&o, ",\"passed\":%s", b(m->u.test.passed));
        words(&o, "faults", m->u.test.faults, fault, 8);
        put(&o, ",\"coil_ohm\":%u", m->u.test.coil_ohm);
        tenth(&o, "ring_mv", m->u.test.ring_dmv);
        metres(&o, "distance_m", m->u.test.distance_cm);
        break;
    case SN_T_COMMAND:
        put(&o, ",\"command\":\"%s\",\"for_unit\":%u",
            cmd[m->u.command.cmd <= SN_CMD_WATCH ? m->u.command.cmd : 0], m->u.command.dst);
        break;
    default:
        break;
    }
    return close_line(&o, buf, l);
}

int sn_json_link(uint8_t net, uint8_t unit, const sn_gate_t *g, const sn_line_t *l, uint32_t silent_s,
                 char *buf, size_t n)
{
    out_t o = { buf, n, 0, false };
    if (unit < 1 || unit > SN_GATE_UNITS) {
        return -1;
    }
    const sn_unit_view_t *u = &g->u[unit - 1];
    head(&o, net, unit, g, l);
    put(&o, ",\"type\":\"link\",\"test\":false,\"net\":%u,\"unit\":%u,\"silent\":%s,\"silent_s\":%lu,"
            "\"why\":\"%s\"", net, unit, b(u->silent), (unsigned long)silent_s, sn_gone_text(u->gone));
    return close_line(&o, buf, l);
}
