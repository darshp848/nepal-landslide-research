#include "gw_wire.h"

#include <stdio.h>
#include <string.h>

#include "sn_sha256.h"

void gw_p16(uint8_t *p, uint16_t v)
{
    p[0] = (uint8_t)(v & 0xffu);
    p[1] = (uint8_t)(v >> 8);
}

void gw_p32(uint8_t *p, uint32_t v)
{
    gw_p16(p, (uint16_t)(v & 0xffffu));
    gw_p16(p + 2, (uint16_t)(v >> 16));
}

uint16_t gw_g16(const uint8_t *p) { return (uint16_t)(p[0] | ((unsigned)p[1] << 8)); }
uint32_t gw_g32(const uint8_t *p) { return gw_g16(p) | ((uint32_t)gw_g16(p + 2) << 16); }

void gw_line_pack(const gw_line_t *l, uint8_t o[GW_LINE_LEN])
{
    o[0] = l->net;
    o[1] = l->unit;
    gw_p32(o + 2, l->seq);
    gw_p32(o + 6, l->t);
    o[10] = l->state;
    gw_p32(o + 11, l->level_d);
    gw_p16(o + 15, l->interval);
    gw_p16(o + 17, l->batt_mv);
    o[19] = l->health;
    memcpy(o + 20, l->sig, 16);
}

void gw_line_unpack(const uint8_t in[GW_LINE_LEN], gw_line_t *l)
{
    l->net = in[0];
    l->unit = in[1];
    l->seq = gw_g32(in + 2);
    l->t = gw_g32(in + 6);
    l->state = in[10];
    l->level_d = gw_g32(in + 11);
    l->interval = gw_g16(in + 15);
    l->batt_mv = gw_g16(in + 17);
    l->health = in[19];
    memcpy(l->sig, in + 20, 16);
}

static const char *const STATE[] = { "OK", "WATCH", "FLOW", "FAULT", "TEST" };

/* v / 10^digits, no zeros at the end: every JSON library prints it the same way again. */
static void number(char *out, size_t n, uint32_t v, unsigned digits)
{
    uint32_t div = 1;
    for (unsigned i = 0; i < digits; i++) {
        div *= 10u;
    }
    for (; digits > 0 && v % 10u == 0; digits--) {
        v /= 10u;
        div /= 10u;
    }
    if (digits == 0) {
        snprintf(out, n, "%lu", (unsigned long)v);
    } else {
        snprintf(out, n, "%lu.%0*lu", (unsigned long)(v / div), (int)digits, (unsigned long)(v % div));
    }
}

/* Days since 1970 to a date and back (civil calendar, valid 1970 to 2099). */
static void date(uint32_t days, unsigned *y, unsigned *m, unsigned *d)
{
    const uint32_t z = days + 719468u, era = z / 146097u, doe = z - era * 146097u;
    const uint32_t yoe = (doe - doe / 1460u + doe / 36524u - doe / 146096u) / 365u;
    const uint32_t doy = doe - (365u * yoe + yoe / 4u - yoe / 100u), mp = (5u * doy + 2u) / 153u;
    *d = (unsigned)(doy - (153u * mp + 2u) / 5u + 1u);
    *m = (unsigned)(mp < 10u ? mp + 3u : mp - 9u);
    *y = (unsigned)(yoe + era * 400u + (*m <= 2u ? 1u : 0u));
}

static uint32_t days_from(unsigned y, unsigned m, unsigned d)
{
    const uint32_t yy = y - (m <= 2u ? 1u : 0u), era = yy / 400u, yoe = yy - era * 400u;
    const uint32_t doy = (153u * (m > 2u ? m - 3u : m + 9u) + 2u) / 5u + d - 1u;
    return era * 146097u + yoe * 365u + yoe / 4u - yoe / 100u + doy - 719468u;
}

int gw_line_text(const gw_line_t *l, char *out, size_t n)
{
    char level[24] = "null", batt[24] = "null", unit[8] = "gw";
    unsigned y, m, d;
    if (l->state > GW_S_TEST) {
        return -1;
    }
    if (l->level_d != UINT32_MAX) {
        number(level, sizeof level, l->level_d, 1);
    }
    if (l->batt_mv != 0) {
        number(batt, sizeof batt, l->batt_mv, 3);
    }
    if (l->unit != 0) {
        snprintf(unit, sizeof unit, "u%u", l->unit);
    }
    date(l->t / 86400u, &y, &m, &d);
    const uint32_t s = l->t % 86400u;
    const int k = snprintf(out, n, "{\"batt\":%s,\"health\":%u,\"interval\":%u,\"level\":%s,\"seq\":%lu,"
                           "\"site\":\"n%u-%s\",\"state\":\"%s\",\"t\":\"%04u-%02u-%02uT%02u:%02u:%02uZ\","
                           "\"unit\":\"ratio\",\"v\":1}",
                           batt, l->health, l->interval, level, (unsigned long)l->seq, l->net, unit,
                           STATE[l->state], y, m, d, (unsigned)(s / 3600u), (unsigned)(s / 60u % 60u),
                           (unsigned)(s % 60u));
    return k < 0 || (size_t)k >= n ? -1 : k;
}

int gw_line_json(const gw_line_t *l, char *out, size_t n)
{
    int k = gw_line_text(l, out, n);
    if (k < 0 || (size_t)k + 42u >= n) {
        return -1;
    }
    k += snprintf(out + k - 1, n - (size_t)k + 1u, ",\"sig\":\"") - 1;
    for (unsigned i = 0; i < 16; i++) {
        k += snprintf(out + k, n - (size_t)k, "%02x", l->sig[i]);
    }
    return k + snprintf(out + k, n - (size_t)k, "\"}");
}

static bool mac_of(const gw_line_t *l, const uint8_t *key, size_t key_len, uint8_t mac[32])
{
    char text[256];
    const int k = gw_line_text(l, text, sizeof text);
    if (k < 0) {
        return false;
    }
    sn_hmac_sha256(key, key_len, (const uint8_t *)text, (size_t)k, mac);
    return true;
}

void gw_line_sign(gw_line_t *l, const uint8_t *key, size_t key_len)
{
    uint8_t mac[32] = { 0 };
    (void)mac_of(l, key, key_len, mac);
    memcpy(l->sig, mac, 16);
}

static bool same(const uint8_t *a, const uint8_t *b, size_t n)
{
    uint8_t diff = 0;
    for (size_t i = 0; i < n; i++) {
        diff |= (uint8_t)(a[i] ^ b[i]);
    }
    return diff == 0;
}

bool gw_line_check(const gw_line_t *l, const uint8_t *key, size_t key_len)
{
    uint8_t mac[32];
    return mac_of(l, key, key_len, mac) && same(mac, l->sig, 16);
}

/* Digits, with at most `digits` behind the point, as a whole number of 10^-digits. */
static const char *scaled(const char *p, unsigned digits, uint32_t *v)
{
    const char *start = p;
    for (*v = 0; *p >= '0' && *p <= '9'; p++) {
        *v = *v * 10u + (uint32_t)(*p - '0');
    }
    if (p == start) {
        return NULL;
    }
    if (*p == '.') {
        for (p++; *p >= '0' && *p <= '9' && digits > 0; p++, digits--) {
            *v = *v * 10u + (uint32_t)(*p - '0');
        }
    }
    for (; digits > 0; digits--) {
        *v *= 10u;
    }
    return p;
}

static const char *skip(const char *p, const char *text)
{
    const size_t n = strlen(text);
    return p != NULL && strncmp(p, text, n) == 0 ? p + n : NULL;
}

static const char *field(const char *p, const char *name, unsigned digits, uint32_t none, uint32_t *v)
{
    p = skip(p, name);
    if (p == NULL) {
        return NULL;
    }
    if (strncmp(p, "null", 4) == 0) {
        *v = none;
        return p + 4;
    }
    return scaled(p, digits, v);
}

static int hex(char c)
{
    return c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10 : -1;
}

bool gw_line_read(const char *json, gw_line_t *l)
{
    uint32_t batt, health, interval, net, unit, y, mo, d, h, mi, s;
    const char *p = field(json, "{\"batt\":", 3, 0, &batt);
    p = field(p, ",\"health\":", 0, 0, &health);
    p = field(p, ",\"interval\":", 0, 0, &interval);
    p = field(p, ",\"level\":", 1, UINT32_MAX, &l->level_d);
    p = field(p, ",\"seq\":", 0, 0, &l->seq);
    p = field(p, ",\"site\":\"n", 0, 0, &net);
    p = field(p, "-u", 0, 0, &unit);
    p = skip(p, "\",\"state\":\"");
    if (p == NULL) {
        return false;
    }
    l->state = 255;
    for (uint8_t i = 0; i <= GW_S_TEST; i++) {
        const size_t n = strlen(STATE[i]);
        if (strncmp(p, STATE[i], n) == 0 && p[n] == '"') {
            l->state = i;
            p += n;
            break;
        }
    }
    p = field(p, "\",\"t\":\"", 0, 0, &y);
    p = field(p, "-", 0, 0, &mo);
    p = field(p, "-", 0, 0, &d);
    p = field(p, "T", 0, 0, &h);
    p = field(p, ":", 0, 0, &mi);
    p = field(p, ":", 0, 0, &s);
    p = skip(p, "Z\",\"unit\":\"ratio\",\"v\":1,\"sig\":\"");
    if (p == NULL || l->state > GW_S_TEST) {
        return false;
    }
    for (unsigned i = 0; i < 16; i++) {
        const int a = hex(p[2 * i]), b = a < 0 ? -1 : hex(p[2 * i + 1]);
        if (b < 0) {
            return false;
        }
        l->sig[i] = (uint8_t)(a * 16 + b);
    }
    l->batt_mv = (uint16_t)batt;
    l->health = (uint8_t)health;
    l->interval = (uint16_t)interval;
    l->net = (uint8_t)net;
    l->unit = (uint8_t)unit;
    l->t = days_from(y, mo, d) * 86400u + h * 3600u + mi * 60u + s;
    return strcmp(p + 32, "\"}") == 0;
}

size_t gw_pkt_begin(uint8_t *buf, uint8_t kind, uint16_t gateway, uint32_t journal)
{
    buf[0] = 'G';
    buf[1] = (uint8_t)(0x10u | kind);
    gw_p16(buf + 2, gateway);
    gw_p32(buf + 4, journal);
    return GW_PKT_HEAD;
}

size_t gw_pkt_end(uint8_t *buf, size_t len, const uint8_t *key, size_t key_len)
{
    uint8_t mac[32];
    sn_hmac_sha256(key, key_len, buf, len, mac);
    memcpy(buf + len, mac, GW_PKT_TAG);
    return len + GW_PKT_TAG;
}

bool gw_pkt_open(const uint8_t *buf, size_t n, const uint8_t *key, size_t key_len, uint8_t *kind,
                 uint16_t *gateway, uint32_t *journal, size_t *len)
{
    uint8_t mac[32];
    if (n < GW_PKT_MIN || buf[0] != 'G' || (buf[1] >> 4) != 1u) {
        return false;
    }
    sn_hmac_sha256(key, key_len, buf, n - GW_PKT_TAG, mac);
    if (!same(mac, buf + n - GW_PKT_TAG, GW_PKT_TAG)) {
        return false;
    }
    *kind = buf[1] & 0x0fu;
    *gateway = gw_g16(buf + 2);
    *journal = gw_g32(buf + 4);
    *len = n - GW_PKT_MIN;
    return true;
}
