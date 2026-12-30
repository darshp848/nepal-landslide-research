#include "gw_cfg.h"

#include <string.h>

/* Sensible values for each kind of link. Reasons and sources: docs/LINKS.md. */
static const gw_link_cfg_t KIND[] = {
    [GW_LINK_NONE] = { 0 },
    [GW_LINK_MOBILE] = { .kind = GW_LINK_MOBILE, .cost = 1, .fast = true, .standby = true, .mtu = 1200,
                         .start_s = 120, .ack_s = 10, .life_s = 120, .update_s = 10 },
    [GW_LINK_NANO] = { .kind = GW_LINK_NANO, .cost = 3, .standby = true, .mtu = 340,
                       .start_s = 600, .ack_s = 60, .life_s = 3600, .update_s = 60 },
    [GW_LINK_IRIDIUM] = { .kind = GW_LINK_IRIDIUM, .cost = 4, .standby = true, .mtu = 340,
                          .start_s = 900, .ack_s = 60, .life_s = 3600, .update_s = 60 },
    [GW_LINK_STARLINK] = { .kind = GW_LINK_STARLINK, .cost = 2, .fast = true, .standby = false, .mtu = 1200,
                           .start_s = 900, .ack_s = 10, .life_s = 120, .update_s = 10 },
};

void gw_cfg_default(gw_cfg_t *c)
{
    memset(c, 0, sizeof *c);
    c->net = 1;
    c->gateway = 1;
    c->rule = GW_RULE_TWO_STATIONS;
    c->river_group = true;
    c->pair_window_s = 120;
    c->river_window_s = 3600;
    c->siren_s = 600;
    c->silent_margin_s = 60;
    c->silent_max_s = 1380;
    c->ping_s = 30;
    c->batt_low_mv = 12800;
    c->batt_save_mv = 12400;
    c->batt_bulk_mv = 13200;
}

typedef struct { const char *p; size_t n; } word_t;

static bool is(word_t w, const char *s) { return strlen(s) == w.n && memcmp(w.p, s, w.n) == 0; }

static word_t trim(const char *a, const char *b)
{
    while (a < b && (*a == ' ' || *a == '\t' || *a == '\r')) {
        a++;
    }
    while (b > a && (b[-1] == ' ' || b[-1] == '\t' || b[-1] == '\r')) {
        b--;
    }
    return (word_t){ a, (size_t)(b - a) };
}

static bool number(word_t w, uint32_t max, uint32_t *v)
{
    *v = 0;
    for (size_t i = 0; i < w.n; i++) {
        if (w.p[i] < '0' || w.p[i] > '9' || *v > max) {
            return false;
        }
        *v = *v * 10u + (uint32_t)(w.p[i] - '0');
    }
    return w.n > 0 && *v <= max;
}

static bool choose(word_t w, const char *const *names, unsigned n, uint8_t *out)
{
    for (unsigned i = 0; i < n; i++) {
        if (is(w, names[i])) {
            *out = (uint8_t)i;
            return true;
        }
    }
    return false;
}

static int hex(char c)
{
    return c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10 : c >= 'A' && c <= 'F' ? c - 'A' + 10 : -1;
}

/* Keys are written as hexadecimal digits, or as text in quotes for examples. */
static bool key(word_t w, uint8_t *out, size_t max, uint8_t *len)
{
    if (w.n >= 2 && w.p[0] == '"' && w.p[w.n - 1] == '"') {
        if (w.n - 2 > max) {
            return false;
        }
        memcpy(out, w.p + 1, w.n - 2);
        *len = (uint8_t)(w.n - 2);
        return true;
    }
    if (w.n % 2 != 0 || w.n / 2 > max) {
        return false;
    }
    for (size_t i = 0; i < w.n / 2; i++) {
        const int a = hex(w.p[2 * i]), b = hex(w.p[2 * i + 1]);
        if (a < 0 || b < 0) {
            return false;
        }
        out[i] = (uint8_t)(a * 16 + b);
    }
    *len = (uint8_t)(w.n / 2);
    return true;
}

static bool put(gw_cfg_t *c, word_t name, word_t v)
{
    static const char *const roles[] = { "none", "station", "river" };
    static const char *const rules[] = { "off", "one_station", "two_stations", "station_and_river" };
    static const char *const kinds[] = { "none", "mobile", "nano", "iridium", "starlink" };
    static const char *const yes[] = { "no", "yes" };
    const struct { const char *name; uint16_t *at; } small[] = {
        { "gateway", &c->gateway }, { "pair_window_s", &c->pair_window_s }, { "river_window_s", &c->river_window_s },
        { "siren_s", &c->siren_s }, { "silent_margin_s", &c->silent_margin_s }, { "silent_max_s", &c->silent_max_s },
        { "ping_s", &c->ping_s }, { "battery_low_mv", &c->batt_low_mv }, { "battery_save_mv", &c->batt_save_mv },
        { "battery_recordings_mv", &c->batt_bulk_mv },
    };
    uint32_t x;
    uint8_t e, n;
    for (size_t i = 0; i < sizeof small / sizeof small[0]; i++) {
        if (is(name, small[i].name)) {
            const bool ok = number(v, 65535, &x);
            *small[i].at = (uint16_t)x;
            return ok;
        }
    }
    if (is(name, "net")) {
        const bool ok = number(v, 255, &x);
        c->net = (uint8_t)x;
        return ok;
    }
    if (is(name, "radio_key")) {
        return key(v, c->radio_key, 16, &n) && n == 16;
    }
    if (is(name, "line_key")) {
        return key(v, c->line_key, 32, &c->line_key_len) && c->line_key_len >= 16;
    }
    if (is(name, "packet_key")) {
        return key(v, c->packet_key, 32, &c->packet_key_len) && c->packet_key_len >= 16;
    }
    if (is(name, "siren_rule")) {
        return choose(v, rules, 4, &c->rule);
    }
    if (is(name, "siren_river_group")) {
        const bool ok = choose(v, yes, 2, &e);
        c->river_group = ok && e == 1;
        return ok;
    }
    if (name.n == 5 && memcmp(name.p, "unit", 4) == 0 && name.p[4] >= '1' && name.p[4] <= '8') {
        return choose(v, roles, 3, &c->role[name.p[4] - '0']);
    }
    if (name.n >= 5 && memcmp(name.p, "link", 4) == 0 && name.p[4] >= '1' && name.p[4] < '1' + GW_LINKS) {
        gw_link_cfg_t *l = &c->link[name.p[4] - '1'];
        const word_t what = { name.p + 5, name.n - 5 };
        if (what.n == 0) {
            if (!choose(v, kinds, 5, &e)) {
                return false;
            }
            *l = KIND[e];
            return true;
        }
        if (is(what, "_standby") || is(what, "_fast")) {
            if (!choose(v, yes, 2, &e)) {
                return false;
            }
            *(is(what, "_fast") ? &l->fast : &l->standby) = e == 1;
            return true;
        }
        if (is(what, "_cost")) {
            const bool ok = number(v, 255, &x);
            l->cost = (uint8_t)x;
            return ok;
        }
        const struct { const char *name; uint16_t *at; } per[] = {
            { "_mtu", &l->mtu }, { "_start_s", &l->start_s }, { "_ack_s", &l->ack_s }, { "_life_s", &l->life_s },
            { "_update_s", &l->update_s },
        };
        for (size_t i = 0; i < sizeof per / sizeof per[0]; i++) {
            if (is(what, per[i].name)) {
                const bool ok = number(v, 65535, &x);
                *per[i].at = (uint16_t)x;
                return ok;
            }
        }
    }
    return false;
}

int gw_cfg_parse(gw_cfg_t *c, const char *text, size_t len)
{
    const char *end = text + len;
    for (int line = 1; text < end; line++) {
        const char *stop = memchr(text, '\n', (size_t)(end - text));
        stop = stop != NULL ? stop : end;
        const char *hash = memchr(text, '#', (size_t)(stop - text));
        const char *last = hash != NULL ? hash : stop;
        const char *eq = memchr(text, '=', (size_t)(last - text));
        if (eq != NULL ? !put(c, trim(text, eq), trim(eq + 1, last)) : trim(text, last).n > 0) {
            return line;
        }
        text = stop + 1;
    }
    return 0;
}

const char *gw_cfg_problem(const gw_cfg_t *c)
{
    unsigned stations = 0, river = 0, links = 0;
    for (int u = 1; u <= GW_UNITS; u++) {
        stations += c->role[u] == GW_ROLE_STATION ? 1u : 0u;
        river += c->role[u] == GW_ROLE_RIVER ? 1u : 0u;
    }
    if (c->rule == GW_RULE_ONE_STATION && stations < 1) {
        return "siren rule needs a head station and none is listed: the siren could never ring";
    }
    if (c->rule == GW_RULE_TWO_STATIONS && stations < 2) {
        return "siren rule needs two head stations: the siren could never ring by it";
    }
    if (c->rule == GW_RULE_STATION_AND_RIVER && (stations < 1 || river < 1)) {
        return "siren rule needs a head station and a river unit: the siren could never ring by it";
    }
    if (c->rule > GW_RULE_STATION_AND_RIVER) {
        return "unknown siren rule";
    }
    static const uint8_t no_key[sizeof c->radio_key];
    if (memcmp(c->radio_key, no_key, sizeof no_key) == 0) {
        return "radio_key is missing: every message of the units would be refused";
    }
    if (c->line_key_len < 16 || c->packet_key_len < 16) {
        return "a key is missing or shorter than 16 bytes";
    }
    if (c->siren_s < 10 || c->pair_window_s < 1 || c->river_window_s < c->pair_window_s) {
        return "siren times make no sense";
    }
    if (c->silent_max_s < 60 || c->silent_max_s > 3600 || c->ping_s < 20) {
        return "silence times make no sense";
    }
    for (int l = 0; l < GW_LINKS; l++) {
        const gw_link_cfg_t *k = &c->link[l];
        if (k->kind == GW_LINK_NONE) {
            continue;
        }
        links++;
        if (k->mtu < 160 || k->ack_s < 1 || k->start_s < 10 || k->life_s < 10 || k->life_s > 3600 || k->update_s < 5) {
            return "a link has a value that makes no sense";
        }
        for (int j = 0; j < l; j++) {
            if (c->link[j].kind != GW_LINK_NONE && c->link[j].cost == k->cost) {
                return "two links have the same cost";
            }
        }
    }
    return links == 0 ? "no link" : NULL;
}
