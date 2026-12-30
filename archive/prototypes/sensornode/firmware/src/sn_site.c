#include "sn_site.h"

#include <stdio.h>
#include <string.h>

#include "sn_sha256.h"

enum { H_BATTERY = 1, H_GEOPHONE = 2, H_RADAR = 4, H_CLOCK = 8, H_STORAGE = 32, H_RESTART = 64, H_OTHER = 128 };

void sn_site_init(sn_site_t *s)
{
    memset(s, 0, sizeof *s);
}

/* v / 10^digits without zeros at the end, so that any JSON library prints the same number again:
 * the signature is computed over the re-printed message. */
static void number(char out[16], uint32_t v, unsigned digits)
{
    uint32_t div = 1;
    for (unsigned i = 0; i < digits; i++) {
        div *= 10u;
    }
    while (digits > 0 && v % 10u == 0) {
        v /= 10u;
        div /= 10u;
        digits--;
    }
    if (digits == 0) {
        snprintf(out, 16, "%lu", (unsigned long)v);
    } else {
        snprintf(out, 16, "%lu.%0*lu", (unsigned long)(v / div), (int)digits, (unsigned long)(v % div));
    }
}

/* Calendar date from days since 1970 (valid to 2099). */
static void utc_text(char out[24], uint32_t t)
{
    static const uint8_t len[] = { 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31 };
    uint32_t days = t / 86400u, y = 1970, m = 0;
    const uint32_t s = t % 86400u;
    for (; days >= (y % 4u == 0 ? 366u : 365u); y++) {
        days -= y % 4u == 0 ? 366u : 365u;
    }
    for (; m < 11u; m++) {
        const uint32_t k = len[m] + (m == 1 && y % 4u == 0 ? 1u : 0u);
        if (days < k) {
            break;
        }
        days -= k;
    }
    snprintf(out, 24, "%04u-%02u-%02uT%02u:%02u:%02uZ", (unsigned)(y % 10000u), (unsigned)(m + 1u),
             (unsigned)(days + 1u), (unsigned)(s / 3600u), (unsigned)(s / 60u % 60u), (unsigned)(s % 60u));
}

int sn_site_line(sn_site_t *s, const sn_gate_t *g, const sn_msg_t *m, const sn_site_clock_t *c,
                 char *out, size_t n)
{
    if (m->src < 1 || m->src > SN_GATE_UNITS || m->type == SN_T_COMMAND) {
        return 0;
    }
    const unsigned i = m->src - 1u;
    const sn_unit_view_t *u = &g->u[i];
    const bool geo = (u->flags & SN_F_SEIS_OK) != 0, radar = (u->flags & SN_F_LEVEL_OK) != 0;
    const bool restarted = !s->u[i].begun || s->u[i].boot != m->boot;
    const bool agreed = g->state == SN_ALARM ||
                        (g->reason == SN_R_SINGLE_ALONE && u->vote == SN_VOTE_FLOW);
    const char *state = (u->flags & SN_F_TEST) != 0 ? "TEST"
                        : !geo && !radar            ? "FAULT"
                        : u->vote == SN_VOTE_NONE   ? "OK"
                        : agreed                    ? "FLOW" : "WATCH";
    const bool flow = state[0] == 'F' && state[1] == 'L';

    /* The first FLOW carries the time at which the signal began at this unit. */
    uint32_t t = c->utc_s;
    if (flow && !s->u[i].flow && !restarted && u->has_onset) {
        t -= (u->heard_ms - u->onset_ms) / 1000u;
    }
    char when[24], level[16] = "null", batt[16] = "null";
    utc_text(when, t);
    if (u->vote != SN_VOTE_NONE && u->background_dums > 0 && u->background_dums != SN_NONE_U16) {
        number(level, (u->rms_dums * 10u + u->background_dums / 2u) / u->background_dums, 1);
    }
    if (u->batt_mv != 0) {
        number(batt, u->batt_mv, 3);
    }
    const unsigned health = ((u->flags & SN_F_BATT_LOW) != 0 ? H_BATTERY : 0u) | (geo ? 0u : H_GEOPHONE) |
                            (radar ? 0u : H_RADAR) | (c->time_ok ? 0u : H_CLOCK) |
                            ((u->faults & SN_FAULT_FLASH) != 0 ? H_STORAGE : 0u) | (restarted ? H_RESTART : 0u) |
                            ((u->flags & (SN_F_SHUTDOWN | SN_F_LEARNING)) != 0 ? H_OTHER : 0u);
    uint32_t interval = (u->limit_ms + 2999u) / 3000u; /* the reader waits three of these */
    interval = interval < 1u ? 1u : interval > 3600u ? 3600u : interval;

    /* Names in alphabetical order and no spaces: the signature covers exactly these bytes. */
    int k = snprintf(out, n, "{\"batt\":%s,\"health\":%u,\"interval\":%lu,\"level\":%s,\"seq\":%lu,"
                     "\"site\":\"n%u-u%u\",\"state\":\"%s\",\"t\":\"%s\",\"unit\":\"ratio\",\"v\":1}",
                     batt, health, (unsigned long)interval, level, (unsigned long)s->u[i].seq, m->net, m->src,
                     state, when);
    if (k < 0 || (size_t)k >= n) {
        return -1;
    }
    char sig[33] = "";
    if (c->key != NULL) {
        uint8_t mac[32];
        sn_hmac_sha256(c->key, c->key_len, (const uint8_t *)out, (size_t)k, mac);
        for (unsigned b = 0; b < 16; b++) {
            snprintf(sig + 2u * b, 3, "%02x", mac[b]);
        }
    }
    const int more = snprintf(out + k - 1, n - (size_t)k + 1u, ",\"sig\":\"%s\"}", sig);
    k += more - 1;
    if (more < 0 || (size_t)k >= n || k > SN_SITE_MAX) {
        return -1;
    }
    s->u[i].begun = true;
    s->u[i].boot = m->boot;
    s->u[i].seq++;
    s->u[i].flow = flow;
    return k;
}
