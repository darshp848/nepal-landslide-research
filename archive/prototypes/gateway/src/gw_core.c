#include "gw_core.h"

#include <string.h>

#include "sn_sha256.h"
#include "sn_vote.h"

#define KEEP_VERSION 1u
#define NOWHERE 0xFFFFFFFFu
#define ITEM_HEAD 8u /* in flash: number, class, content, site, length */
#define PART_UNIT 1u
#define PART_BOX 2u
#define PART_ITEM 3u
#define FIRST_UTC 1767225600u /* 2026-01-01: any earlier time is wrong */
#define LAST_UTC 4000000000u
#define DAY_S 86400u
#define REPEAT_S 12u
#define LATE_MS 8000u
#define LATE_NUMBERS 2
#define QUESTIONS 8u
#define PAUSE_MS 30000u
#define ANSWER_MS 4000u
#define MUTE_MOST_MS 3600000u
enum { H_BATTERY = 1, H_SENSOR_A = 2, H_SENSOR_B = 4, H_CLOCK = 8, H_STORAGE = 32, H_RESTART = 64, H_OTHER = 128 };

/* Far from 0, so that moments before the last start can be written down and 0 can mean "never". */
#define EPOCH_MS ((uint64_t)1 << 33)
static uint64_t now64(const gw_t *g) { return g->hal->millis(g->hal->ctx) + EPOCH_MS; }

/* ---- time of day ---- */

uint32_t gw_utc(const gw_t *g)
{
    return g->utc0 + (uint32_t)((now64(g) - g->utc0_ms) / 1000u);
}

bool gw_time_ok(const gw_t *g)
{
    const uint32_t t = gw_utc(g);
    return g->clock_valid && g->kb.clock_set_utc != 0 && t - g->kb.clock_set_utc <= DAY_S;
}

/* How long ago, in ms, by the clock that survives a power cut. No clock: just now. */
static uint64_t age_ms(const gw_t *g, uint32_t utc)
{
    const uint32_t t = gw_utc(g);
    return g->clock_valid && t > utc ? (uint64_t)(t - utc) * 1000u : 0;
}

/* Is a moment noted before the last start usable? Not without a clock, and not if it lies ahead. */
static bool known_time(const gw_t *g, uint32_t utc)
{
    return g->clock_valid && utc != 0 && utc <= gw_utc(g) + 2u;
}

/* When the next message of a unit is due, in ms after the last one. In an event: half the time allowed. */
static uint32_t due_ms(const gw_t *g, uint8_t unit)
{
    const uint32_t limit = g->gate.u[unit - 1].limit_ms;
    return limit > 700000u && g->next_ms[unit] != 0 ? g->next_ms[unit] : limit / 2u;
}

/* ---- transactions: everything in one record becomes true at once ---- */

static void txn_begin(gw_t *g)
{
    g->txn_len = 0;
    g->txn_items = 0;
}

static void txn_part(gw_t *g, uint8_t kind, uint8_t index, const void *data, size_t n)
{
    if (g->txn_len + 2u + n > sizeof g->txn) {
        return; /* cannot happen: see the static assertion below */
    }
    g->txn[g->txn_len] = kind;
    g->txn[g->txn_len + 1u] = index;
    memcpy(g->txn + g->txn_len + 2u, data, n);
    g->txn_len += 2u + n;
}

#define TXN_ITEMS 3u
_Static_assert(2u + sizeof(gw_keep_unit_t) + 2u + sizeof(gw_keep_box_t) +
               TXN_ITEMS * (2u + ITEM_HEAD + GW_ITEM_MAX) <= GW_REC_MAX, "a transaction fits one record");
_Static_assert(GW_UNITS * (2u + sizeof(gw_keep_unit_t)) + 2u + sizeof(gw_keep_box_t) <= GW_REC_MAX,
               "a snapshot fits one record");

static uint32_t txn_item(gw_t *g, uint8_t cls, uint8_t coding, uint8_t site, const uint8_t *data, uint8_t len)
{
    uint8_t it[ITEM_HEAD + GW_ITEM_MAX];
    if (g->txn_items >= TXN_ITEMS) {
        return 0;
    }
    const uint32_t id = g->kb.next_id++;
    gw_p32(it, id);
    it[4] = cls;
    it[5] = coding;
    it[6] = site;
    it[7] = len;
    memcpy(it + ITEM_HEAD, data, len);
    txn_part(g, PART_ITEM, 0, it, ITEM_HEAD + (size_t)len);
    g->txn_items++;
    return id;
}

/* Length of the part at p, without its two leading bytes; 0 if it makes no sense. */
static size_t part_len(const uint8_t *p, size_t left)
{
    size_t n = 0;
    if (left >= 2u) {
        n = p[0] == PART_UNIT ? sizeof(gw_keep_unit_t) : p[0] == PART_BOX ? sizeof(gw_keep_box_t)
            : p[0] == PART_ITEM && left >= 2u + ITEM_HEAD && p[2 + 7] <= GW_ITEM_MAX ? ITEM_HEAD + (size_t)p[2 + 7] : 0;
    }
    return left < 2u + n ? 0 : n;
}

/* ---- list of waiting items ---- */

static int find(const gw_t *g, uint32_t id)
{
    for (uint32_t i = 0; i < g->n_pend; i++) {
        if (g->pend[i].id == id) {
            return (int)i;
        }
    }
    return -1;
}

static void drop_slot(gw_t *g, uint32_t id)
{
    for (int i = 0; i < GW_SLOTS; i++) {
        if (g->slot[i].used && g->slot[i].id == id) {
            g->slot[i].used = false;
        }
    }
}

static void remove_at(gw_t *g, uint32_t i)
{
    drop_slot(g, g->pend[i].id);
    memmove(&g->pend[i], &g->pend[i + 1u], (g->n_pend - i - 1u) * sizeof g->pend[0]);
    g->n_pend--;
}

/* Which item goes when the list is full: the oldest notice, then the oldest WATCH. When there
 * are only alarms: the second oldest, so that the beginning and the newest news stay. */
static bool make_space(gw_t *g, uint8_t cls)
{
    uint32_t victim = 1;
    uint8_t worst = GW_C_FLOW;
    for (uint32_t i = 0; i < g->n_pend; i++) {
        if (g->pend[i].cls > worst) {
            worst = g->pend[i].cls;
            victim = i;
        }
    }
    g->lost++;
    if (worst == GW_C_FLOW && cls != GW_C_FLOW) {
        return false; /* no alarm goes to make room for a notice */
    }
    uint8_t rec[4];
    gw_p32(rec, g->pend[victim].id);
    remove_at(g, victim);
    if (g->store_ok && !g->starting) {
        (void)gw_store_add(&g->store, GW_REC_ACK, rec, sizeof rec, NULL);
    }
    return true;
}

static void pend_put(gw_t *g, uint32_t id, uint8_t cls, uint8_t site, uint32_t addr)
{
    const int at = find(g, id);
    if (at >= 0) {
        g->pend[at].addr = addr;
        return;
    }
    if (g->n_pend == GW_PEND && !make_space(g, cls)) {
        return;
    }
    uint32_t i = g->n_pend++;
    for (; i > 0 && g->pend[i - 1u].id > id; i--) { /* by number: a copy may be read back late */
        g->pend[i] = g->pend[i - 1u];
    }
    g->pend[i] = (gw_pend_t){ .id = id, .addr = addr, .cls = cls, .site = site };
}

/* More urgent first: alarms before the rest, and the newest first, because it is about now. */
static bool before(uint8_t cls_a, uint32_t id_a, uint8_t cls_b, uint32_t id_b)
{
    return cls_a != cls_b ? cls_a < cls_b : id_a > id_b;
}

static void slot_fill(gw_t *g, const uint8_t *it)
{
    gw_slot_t *s = NULL;
    for (int i = 0; i < GW_SLOTS; i++) {
        gw_slot_t *k = &g->slot[i];
        if (!k->used) {
            s = k;
            break;
        }
        if (s == NULL || before(s->cls, s->id, k->cls, k->id)) {
            s = k; /* the least urgent so far */
        }
    }
    if (s->used) {
        const int at = find(g, s->id);
        const bool only_here = at >= 0 && g->pend[at].addr == NOWHERE;
        if (!before(it[4], gw_g32(it), s->cls, s->id) || (only_here && (it[4] != GW_C_FLOW || s->cls == GW_C_FLOW))) {
            return; /* stays in flash and gets its turn later */
        }
        if (only_here) { /* flash is broken and all places are taken: an alarm is worth more than a notice */
            g->lost++;
            remove_at(g, (uint32_t)at);
        }
    }
    memset(s, 0, sizeof *s);
    s->used = true;
    s->id = gw_g32(it);
    s->cls = it[4];
    s->coding = it[5];
    s->len = it[7];
    memcpy(s->data, it + ITEM_HEAD, s->len);
    s->born = now64(g);
}

static void refill(gw_t *g)
{
    uint32_t used = 0;
    for (int i = 0; i < GW_SLOTS; i++) {
        used += g->slot[i].used ? 1u : 0u;
    }
    while (used < GW_SLOTS && used < g->n_pend) {
        int best = -1;
        for (uint32_t i = 0; i < g->n_pend; i++) {
            bool in = g->pend[i].addr == NOWHERE || g->pend[i].bad;
            for (int k = 0; k < GW_SLOTS && !in; k++) {
                in = g->slot[k].used && g->slot[k].id == g->pend[i].id;
            }
            if (!in && (best < 0 || before(g->pend[i].cls, g->pend[i].id, g->pend[best].cls, g->pend[best].id))) {
                best = (int)i;
            }
        }
        uint8_t it[ITEM_HEAD + GW_ITEM_MAX];
        if (best < 0) {
            return;
        }
        if (!g->hal->flash_read(g->hal->ctx, g->pend[best].addr, it, ITEM_HEAD) ||
            gw_g32(it) != g->pend[best].id || it[7] > GW_ITEM_MAX ||
            !g->hal->flash_read(g->hal->ctx, g->pend[best].addr + ITEM_HEAD, it + ITEM_HEAD, it[7])) {
            g->pend[best].bad = true; /* one damaged item must not hold up the others */
            g->flash_fails++;
            continue;
        }
        slot_fill(g, it);
        used++;
    }
}

/* Store what the transaction says, then let its items go out. If the flash fails they go out all the same. */
static void txn_commit(gw_t *g)
{
    if (g->box_dirty) {
        txn_part(g, PART_BOX, 0, &g->kb, sizeof g->kb);
    }
    uint32_t addr = NOWHERE;
    const bool good = g->store_ok && gw_store_add(&g->store, GW_REC_EVENT, g->txn, g->txn_len, &addr);
    g->flash_fails += good ? 0u : 1u;
    g->box_dirty = !good;
    if (!good && !g->behind) {
        g->behind = true;
        g->behind_ms = now64(g);
    }
    for (size_t at = 0; at < g->txn_len;) {
        const size_t n = part_len(g->txn + at, g->txn_len - at);
        const uint8_t *it = g->txn + at + 2u;
        if (n == 0) {
            break;
        }
        if (g->txn[at] == PART_UNIT && good) {
            memcpy(&g->cu[g->txn[at + 1u]], it, n);
        } else if (g->txn[at] == PART_BOX && good) {
            memcpy(&g->cb, it, n);
        } else if (g->txn[at] == PART_ITEM) {
            if (it[4] == GW_C_FLOW) {
                for (int l = 0; l < GW_LINKS; l++) { /* no link sits out its waiting time now */
                    g->link[l].off_until = 0;
                    g->link[l].cycles = 0;
                }
            }
            pend_put(g, gw_g32(it), it[4], it[6], good ? addr + (uint32_t)at + 2u : NOWHERE);
            slot_fill(g, it);
            if (!good) { /* only the slot holds it: without one it cannot be sent */
                bool held = false;
                for (int k = 0; k < GW_SLOTS; k++) {
                    held = held || (g->slot[k].used && g->slot[k].id == gw_g32(it));
                }
                const int p = held ? -1 : find(g, gw_g32(it));
                if (p >= 0) {
                    remove_at(g, (uint32_t)p);
                    g->lost++;
                }
            }
        }
        at += 2u + n;
    }
}

/* Flash failed once and may work again: write down what it should know. Items first: a state that
 * says "this alarm was noted" must not come before the alarm. */
static void catch_up(gw_t *g, uint64_t now)
{
    if (!g->behind || !g->store_ok || now - g->behind_ms < 5000u) {
        return;
    }
    g->behind_ms = now;
    for (int i = 0; i < GW_SLOTS; i++) {
        const gw_slot_t *s = &g->slot[i];
        const int at = s->used ? find(g, s->id) : -1;
        uint8_t rec[2u + ITEM_HEAD + GW_ITEM_MAX] = { PART_ITEM };
        uint32_t addr;
        if (at < 0 || g->pend[at].addr != NOWHERE) {
            continue;
        }
        gw_p32(rec + 2, s->id);
        rec[6] = s->cls;
        rec[7] = s->coding;
        rec[8] = g->pend[at].site;
        rec[9] = s->len;
        memcpy(rec + 10, s->data, s->len);
        if (!gw_store_add(&g->store, GW_REC_COPY, rec, 10u + s->len, &addr)) {
            return;
        }
        g->pend[at].addr = addr + 2u;
    }
    for (uint8_t u = 1; u <= GW_UNITS; u++) {
        txn_begin(g);
        txn_part(g, PART_UNIT, u, &g->ku[u], sizeof g->ku[u]);
        if (!gw_store_add(&g->store, GW_REC_EVENT, g->txn, g->txn_len, NULL)) {
            return;
        }
        g->cu[u] = g->ku[u];
    }
    txn_begin(g);
    txn_part(g, PART_BOX, 0, &g->kb, sizeof g->kb);
    if (gw_store_add(&g->store, GW_REC_EVENT, g->txn, g->txn_len, NULL)) {
        g->cb = g->kb;
        g->box_dirty = false;
        g->behind = false;
    }
}

/* ---- callbacks of the journal ---- */

static size_t cb_snapshot(void *ctx, uint8_t *buf, size_t max)
{
    gw_t *g = ctx;
    size_t n = 0;
    (void)max;
    g->cb.oldest_id = g->n_pend > 0 ? g->pend[0].id : g->cb.next_id;
    for (uint8_t u = 0; u <= GW_UNITS; u++) {
        const void *src = u == 0 ? (const void *)&g->cb : (const void *)&g->cu[u];
        const size_t len = u == 0 ? sizeof g->kb : sizeof g->ku[u];
        buf[n] = u == 0 ? PART_BOX : PART_UNIT;
        buf[n + 1u] = u;
        memcpy(buf + n + 2u, src, len);
        n += 2u + len;
    }
    return n;
}

static void cb_replay(void *ctx, uint8_t type, const uint8_t *data, size_t len, uint32_t addr)
{
    gw_t *g = ctx;
    if (type == GW_REC_ACK) {
        for (size_t i = 0; i + 4u <= len; i += 4u) {
            const int at = find(g, gw_g32(data + i));
            if (at >= 0) {
                remove_at(g, (uint32_t)at);
            }
        }
        return;
    }
    for (size_t at = 0; at < len;) {
        const size_t n = part_len(data + at, len - at);
        const uint8_t *p = data + at + 2u;
        if (n == 0) {
            break;
        }
        if (data[at] == PART_UNIT && data[at + 1u] >= 1u && data[at + 1u] <= GW_UNITS) {
            memcpy(&g->cu[data[at + 1u]], p, n);
        } else if (data[at] == PART_BOX) {
            memcpy(&g->cb, p, n);
        } else if (data[at] == PART_ITEM) {
            pend_put(g, gw_g32(p), p[4], p[6], addr + (uint32_t)at + 2u);
            if (gw_g32(p) >= g->cb.next_id) {
                g->cb.next_id = gw_g32(p) + 1u;
            }
        }
        at += 2u + n;
    }
}

static bool cb_live(void *ctx, uint32_t from, uint32_t to)
{
    const gw_t *g = ctx;
    for (uint32_t i = 0; i < g->n_pend; i++) {
        if (g->pend[i].addr >= from && g->pend[i].addr < to) {
            return true;
        }
    }
    return false;
}

static void cb_evacuate(void *ctx, uint32_t from, uint32_t to)
{
    gw_t *g = ctx;
    for (uint32_t i = 0; i < g->n_pend; i++) {
        uint8_t rec[2u + ITEM_HEAD + GW_ITEM_MAX];
        uint32_t addr;
        if (g->pend[i].addr < from || g->pend[i].addr >= to) {
            continue;
        }
        if (!g->hal->flash_read(g->hal->ctx, g->pend[i].addr, rec + 2, ITEM_HEAD) || rec[2 + 7] > GW_ITEM_MAX ||
            !g->hal->flash_read(g->hal->ctx, g->pend[i].addr + ITEM_HEAD, rec + 2 + ITEM_HEAD, rec[2 + 7])) {
            continue;
        }
        rec[0] = PART_ITEM;
        rec[1] = 0;
        if (!gw_store_add(&g->store, GW_REC_COPY, rec, 2u + ITEM_HEAD + rec[2 + 7], &addr)) {
            return;
        }
        g->pend[i].addr = addr + 2u;
    }
}

/* ---- the radio library stores its count of starts through these ---- */

static bool nvm_read(void *ctx, void *buf, size_t n)
{
    const gw_t *g = ctx;
    memcpy(buf, &g->kb.nvm, n < sizeof g->kb.nvm ? n : sizeof g->kb.nvm);
    return n == sizeof g->kb.nvm;
}

static bool nvm_write(void *ctx, const void *buf, size_t n)
{
    gw_t *g = ctx;
    memcpy(&g->kb.nvm, buf, n < sizeof g->kb.nvm ? n : sizeof g->kb.nvm);
    g->box_dirty = true; /* goes to flash with the record of this frame */
    return true;
}

static uint32_t r_air(void *ctx, size_t n, bool w) { gw_t *g = ctx; return g->hal->radio_airtime_ms(g->hal->ctx, n, w); }
static bool r_busy(void *ctx) { gw_t *g = ctx; return g->hal->radio_busy(g->hal->ctx); }
static bool r_send(void *ctx, const uint8_t *b, size_t n, bool w) { gw_t *g = ctx; return g->hal->radio_send(g->hal->ctx, b, n, w); }

/* ---- lines ---- */

static bool link_working(const gw_t *g, int l)
{
    return g->link[l].state == GW_LS_READY && g->link[l].fails < 2u;
}

static bool any_active(const gw_t *g)
{
    for (int i = 0; i < GW_SITES; i++) {
        if (g->rank_ms[i] != 0) {
            return true;
        }
    }
    return false;
}

/* How often the receiver will really hear about a site on the present link. */
static uint32_t pace_s(const gw_t *g, bool active)
{
    if (g->life_link < 0) {
        return 1;
    }
    const gw_link_cfg_t *c = &g->cfg.link[g->life_link];
    return active ? c->update_s : c->life_s;
}

static uint8_t box_health(const gw_t *g, uint16_t mv)
{
    return (uint8_t)((mv < g->cfg.batt_low_mv ? H_BATTERY : 0u) | (gw_time_ok(g) ? 0u : H_CLOCK) |
                     (!g->store_ok || g->flash_fails > 0 || g->lost > 0 ? H_STORAGE : 0u));
}

/* The box's own line, site "n1-gw". FLOW means: the owner's siren rule is met. */
static void own_line(gw_t *g, uint8_t state, uint8_t out[GW_LINE_LEN])
{
    gw_line_t l = { .net = g->cfg.net, .unit = 0, .seq = g->kb.line_seq++, .t = gw_utc(g), .state = state,
                    .level_d = UINT32_MAX, .batt_mv = g->hal->battery_mv(g->hal->ctx) };
    uint32_t pace = pace_s(g, any_active(g));
    l.interval = (uint16_t)(pace < 1u ? 1u : pace > 3600u ? 3600u : pace);
    l.health = (uint8_t)(box_health(g, l.batt_mv) | (g->told_start ? 0u : H_RESTART));
    gw_line_sign(&l, g->cfg.line_key, g->cfg.line_key_len);
    gw_line_pack(&l, out);
    g->box_dirty = true;
}

/* The line of a unit, made by the library of the river unit. */
static bool unit_line(gw_t *g, const sn_msg_t *m, uint32_t utc, gw_line_t *l)
{
    char text[SN_SITE_MAX + 1];
    sn_unit_view_t *u = &g->gate.u[m->src - 1];
    const sn_site_clock_t c = { .utc_s = utc, .time_ok = gw_time_ok(g), .key = g->cfg.line_key,
                                .key_len = g->cfg.line_key_len };
    /* The line promises the next one within "interval". On a slow link it must promise less. */
    const uint32_t keep = u->limit_ms, slow = 3000u * pace_s(g, g->rank_ms[m->src] != 0 || u->vote != SN_VOTE_NONE);
    u->limit_ms = keep > slow ? keep : slow;
    const int n = sn_site_line(&g->site, &g->gate, m, &c, text, sizeof text);
    u->limit_ms = keep;
    return n > 0 && gw_line_read(text, l);
}

static void set_latest(gw_t *g, uint8_t site, uint8_t coding, const uint8_t *data, uint8_t len)
{
    gw_latest_t *t = &g->latest[site];
    t->coding = coding;
    t->len = len;
    t->fresh = true;
    memcpy(t->data, data, len);
}

static void keep_unit(gw_t *g, uint8_t unit)
{
    gw_keep_unit_t *k = &g->ku[unit];
    const sn_unit_view_t *v = &g->gate.u[unit - 1];
    const sn_seen_t *seen = &g->radio.seen[unit];
    k->known = v->known;
    k->silent = v->silent ? (uint8_t)(1u + (unsigned)v->gone) : 0u;
    k->limit_s = (uint16_t)(v->limit_ms / 1000u);
    k->batt_mv = v->batt_mv;
    k->flags = v->flags;
    k->faults = v->faults;
    k->shutdown = v->shutdown;
    k->boot = seen->boot;
    k->seq = seen->seq;
    k->window = seen->window;
    k->line_seq = g->site.u[unit - 1].seq;
    k->line_boot = g->site.u[unit - 1].boot;
    k->begun = g->site.u[unit - 1].begun;
    txn_part(g, PART_UNIT, unit, k, sizeof *k);
}

static void silent_item(gw_t *g, uint8_t unit, bool silent, uint8_t why, uint32_t silent_s)
{
    uint8_t d[GW_SILENT_LEN] = { g->cfg.net, unit, silent, why };
    gw_p32(d + 4, silent_s);
    gw_p32(d + 8, gw_utc(g));
    (void)txn_item(g, GW_C_NOTICE, GW_I_SILENT, unit, d, sizeof d);
}

/* ---- siren ---- */

static void siren_set(gw_t *g, bool on)
{
    if (on && !g->siren) {
        g->siren_starts++;
    }
    g->siren = on;
    g->hal->siren(g->hal->ctx, on);
}

static bool recent(uint64_t then, uint64_t now, uint32_t window_s)
{
    return then != 0 && now - then <= (uint64_t)window_s * 1000u;
}

/* After a pause in which messages were missed, a message may be a recording of one of them. The radio
 * format has no time of day, so the number alone cannot show it. A unit that is really voting now
 * votes again within seconds, and says that it lasts just that much longer. Only then does it count
 * for the siren. The message to the outside goes out at once in any case. */
static bool in_doubt(gw_t *g, const sn_msg_t *m, int ahead, uint64_t before_ms, uint64_t now)
{
    gw_doubt_t *d = &g->doubt[m->src];
    if (ahead < 0) {
        /* Overtaken by a newer one. A vote is repeated in 5 s, so an old one may be left out; a group
         * alarm is repeated only once a minute, so it counts if it comes right behind. */
        return d->on || m->type == SN_T_VOTE || now - before_ms > 1500u;
    }
    if (d->on && d->answered && now >= d->clear_ms) {
        d->on = false; /* it answered this box, so any recording has an older number by now */
    }
    if (before_ms == 0 || (now - before_ms > 300000u && now - before_ms > due_ms(g, m->src)) || /* later than announced */
        (ahead > 1 && now - before_ms > (g->lasted_s[m->src] + 60u >= SN_VOTE_FAST_FOR_S ? 3u * SN_VOTE_SLOW_MS : PAUSE_MS))) {
        d->on = d->ask = true;
        d->answered = false;
        d->n = d->at = 0;
        d->asked = 0;
    }
    if (m->type == SN_T_HEALTH && d->on && g->ping_ms[m->src] != 0 && now - g->ping_ms[m->src] < ANSWER_MS) {
        d->clear_ms = g->ping_ms[m->src] + ANSWER_MS;
        d->ask = false;
        g->ku[m->src].answers = 1;
        d->answered = true; /* counts when the time for answers is over: this one may be a recording too */
        return true;
    }
    if (d->on && m->type == SN_T_STATE && m->u.state.state == SN_ALARM && (m->flags & SN_F_TEST) == 0 &&
        m->u.state.onset_ago_ds != SN_NONE_U16) {
        /* A group alarm proves itself like a vote: a second one that puts the beginning at the same moment.
         * Without this a unit that does not hear the question could never ring the siren again. */
        const uint64_t began = now - (uint64_t)m->u.state.onset_ago_ds * 100u, was = g->began_ms[m->src];
        const uint64_t passed = now - g->group_ms[m->src];
        if (g->group_ms[m->src] != 0 && passed >= 3000u && passed <= 200000u &&
            (began > was ? began - was : was - began) <= 3000u) {
            d->on = false;
        }
        g->began_ms[m->src] = began;
        g->group_ms[m->src] = now;
    }
    if (m->type == SN_T_VOTE && m->u.vote.evidence == 0) {
        d->n = d->at = 0; /* the event is over */
    } else if (m->type == SN_T_VOTE) {
        bool fits = false, near = false, agrees = false;
        for (unsigned i = 0; i < d->n && i < GW_VOTES; i++) {
            const int64_t passed = (int64_t)(now - d->ms[i]), said = ((int64_t)m->u.vote.duration_s - d->duration_s[i]) * 1000;
            const int64_t off = passed > said ? passed - said : said - passed;
            near = near || passed <= 200000;
            agrees = agrees || (passed <= 200000 && off <= 3000);
            fits = fits || (passed >= 3000 && passed <= 200000 && off <= 3000);
        }
        if (fits) {
            d->on = false;
        } else if (near && !agrees) {
            d->on = true; /* does not follow from any of the last ones, also in the middle of an event */
        }
        d->ask = false; /* it is voting: the next vote will tell, and a question would drown it */
        d->ms[d->at] = now;
        d->duration_s[d->at] = m->u.vote.duration_s;
        d->at = (uint8_t)((d->at + 1u) % GW_VOTES);
        d->n = (uint8_t)(d->n < GW_VOTES ? d->n + 1u : GW_VOTES);
    }
    return d->on;
}

/* Does this message, together with what was heard before, satisfy the owner's rule? Only a true
 * vote or a true group alarm may close the contact: an old one alone never does. */
static bool rule_met(gw_t *g, const sn_msg_t *m, uint64_t now)
{
    const uint8_t role = g->cfg.role[m->src];
    if ((m->flags & SN_F_TEST) != 0 || role == GW_ROLE_NONE) {
        return false;
    }
    if (m->type == SN_T_STATE) {
        if (!g->cfg.river_group || role != GW_ROLE_RIVER || m->u.state.state != SN_ALARM) {
            return false;
        }
        if (m->u.state.onset_ago_ds == SN_NONE_U16) {
            return true;
        }
        /* It says how long ago the event began. Played back later, the beginning seems to move on. */
        const uint64_t began = now - (uint64_t)m->u.state.onset_ago_ds * 100u, last = g->began_ms[m->src];
        const bool moved = recent(g->group_ms[m->src], now, 200) && began > last + 5000u;
        g->began_ms[m->src] = began;
        g->group_ms[m->src] = now;
        return !moved;
    }
    if (m->type != SN_T_VOTE || m->u.vote.vote != SN_VOTE_FLOW) {
        return false;
    }
    g->flow_ms[m->src] = now;
    g->ku[m->src].flow_utc = gw_utc(g);
    unsigned near_pair = 0, station = 0, river = 0;
    for (int u = 1; u <= GW_UNITS; u++) {
        const bool is_station = g->cfg.role[u] == GW_ROLE_STATION;
        near_pair += is_station && recent(g->flow_ms[u], now, g->cfg.pair_window_s) ? 1u : 0u;
        station += is_station && recent(g->flow_ms[u], now, g->cfg.river_window_s) ? 1u : 0u;
        river += g->cfg.role[u] == GW_ROLE_RIVER && recent(g->flow_ms[u], now, g->cfg.river_window_s) ? 1u : 0u;
    }
    switch (g->cfg.rule) {
    case GW_RULE_ONE_STATION: return role == GW_ROLE_STATION;
    case GW_RULE_TWO_STATIONS: return role == GW_ROLE_STATION && near_pair >= 2u;
    case GW_RULE_STATION_AND_RIVER: return station >= 1u && river >= 1u;
    default: return false;
    }
}

void gw_button(gw_t *g)
{
    const uint64_t now = now64(g);
    if (!g->siren) {
        return;
    }
    g->mute_until = now + GW_HOLD_MS;
    g->mute_most = now + MUTE_MOST_MS;
    g->kb.mute_units = 0;
    for (int u = 1; u <= GW_UNITS; u++) {
        if (recent(g->flow_ms[u], now, 120) || g->rank_ms[u] != 0) {
            g->kb.mute_units |= (uint8_t)(1u << (u - 1));
        }
    }
    g->kb.mute_utc = gw_utc(g) + GW_HOLD_MS / 1000u;
    g->kb.mute_min = (uint16_t)(gw_utc(g) / 60u);
    siren_set(g, false);
    g->kb.siren = 0;
    g->box_dirty = true;
    txn_begin(g);
    txn_commit(g);
}

/* The button holds for the units that were speaking when it was pressed, while they go on, for an
 * hour at most. A unit that joins later rings again: that is news. */
static bool muted(gw_t *g, uint8_t unit, uint64_t now)
{
    if (now >= g->mute_until || now >= g->mute_most || ((g->kb.mute_units >> (unit - 1u)) & 1u) == 0) {
        return false;
    }
    g->mute_until = now + GW_HOLD_MS;
    const uint32_t until = gw_utc(g) + GW_HOLD_MS / 1000u;
    if (until - g->kb.mute_utc >= 60u) {
        g->kb.mute_utc = until;
        g->box_dirty = true;
    }
    return true;
}

static void siren_poll(gw_t *g, uint64_t now)
{
    if (g->siren && now >= g->siren_until) {
        siren_set(g, false);
        g->kb.siren = 0;
        g->box_dirty = true;
        txn_begin(g);
        txn_commit(g);
    }
}

/* ---- radio ---- */

static uint32_t elapsed_s(const gw_t *g, uint8_t unit)
{
    const uint64_t up = (now64(g) - g->start_ms) / 1000u;
    if (g->ku[unit].heard_utc > gw_utc(g)) {
        return 1000000u; /* the clock was put back: nothing can be said, so do not refuse */
    }
    const uint64_t by_clock = age_ms(g, g->ku[unit].heard_utc) / 1000u;
    const uint64_t t = by_clock > up || g->clock_valid ? by_clock : up;
    return t > 1000000u ? 1000000u : (uint32_t)t;
}

/* The library compares 16-bit numbers in a circle. So a frame recorded half a circle ago looks new
 * again. No unit sends more than two messages a second for long: refuse larger jumps. */
static bool jumps(const gw_t *g, const sn_msg_t *m)
{
    const sn_seen_t *s = &g->radio.seen[m->src];
    const int16_t ahead = (int16_t)(m->seq - s->seq);
    return s->known && s->boot == m->boot && g->clock_valid && ahead > 64 &&
           (uint32_t)ahead > 64u + 2u * elapsed_s(g, m->src);
}

/* The library takes a missed message up to 32 numbers later, so that relayed copies may overtake
 * each other. A stranger could record one that the box missed and play it back an hour later. A
 * relay holds a message for a second or two, so an older number is good only for a moment. */
static bool too_old(const gw_t *g, const sn_msg_t *m, uint64_t now)
{
    const sn_seen_t *s = &g->radio.seen[m->src];
    const int16_t ahead = (int16_t)(m->seq - s->seq);
    return s->known && s->boot == m->boot && ahead < 0 &&
           (ahead < -LATE_NUMBERS || g->heard_ms[m->src] == 0 || now - g->heard_ms[m->src] > LATE_MS);
}

static uint8_t rank_of(const gw_t *g, const sn_msg_t *m, const gw_line_t *l)
{
    const sn_unit_view_t *u = &g->gate.u[m->src - 1];
    if (l->state == GW_S_TEST) {
        return 0;
    }
    if (l->state == GW_S_FLOW || u->vote == SN_VOTE_FLOW || (m->type == SN_T_STATE && m->u.state.state == SN_ALARM)) {
        return 2;
    }
    return l->state == GW_S_WATCH || (m->type == SN_T_STATE && m->u.state.state == SN_WATCH) ? 1 : 0;
}

void gw_on_radio(gw_t *g, const uint8_t *buf, int len)
{
    const uint64_t now = now64(g);
    sn_msg_t m;
    if (!sn_msg_decode(buf, len, g->cfg.radio_key, &m) || m.net != g->cfg.net || m.src < 1 || m.src > GW_UNITS ||
        m.type == SN_T_COMMAND) {
        g->refused++;
        return;
    }
    if ((int16_t)(m.boot - g->radio.nvm.peer_boot[m.src]) < 0) {
        g->old_start++;
        return;
    }
    if (too_old(g, &m, now)) {
        g->late++;
        return;
    }
    if (jumps(g, &m)) {
        g->jumped++;
        return;
    }
    const bool was_known = g->radio.seen[m.src].known && g->radio.seen[m.src].boot == m.boot;
    const uint16_t was_seq = g->radio.seen[m.src].seq;
    if (!sn_link_receive(&g->radio, buf, len, &m, (uint32_t)now)) {
        return; /* a double */
    }
    g->frames++;
    sn_unit_view_t *u = &g->gate.u[m.src - 1];
    const uint32_t was_heard = u->heard_ms;
    const bool doubt = in_doubt(g, &m, was_known ? (int16_t)(m.seq - was_seq) : 1000, g->heard_ms[m.src], now);
    g->heard_ms[m.src] = now;
    const sn_unit_view_t was = *u;
    bool back = sn_gate_on_msg(&g->gate, &m, (uint32_t)now);
    bool alive = !doubt || m.type != SN_T_HEALTH || g->doubt[m.src].answered;
    if (alive && doubt && m.type == SN_T_HEALTH && (was.silent || (uint32_t)now - was.heard_ms > due_ms(g, m.src))) {
        /* It has been missed for long. A recording may have come just when an answer was due: ask again. */
        g->doubt[m.src].ask = true;
        g->doubt[m.src].asked = 0;
        alive = false;
    }
    const uint32_t most = g->cfg.silent_max_s * 1000u;
    if (m.type == SN_T_HEALTH) { /* the library waits three intervals; this box asks and waits two */
        /* One missed message and some questions without an answer are enough, but only for a unit that
         * is known to hear and answer them. Any other gets two intervals. */
        const uint32_t next = m.u.health.next_s, half = g->cfg.silent_margin_s / 2u;
        const uint32_t two = (g->ku[m.src].answers != 0 && next > 300u ? next + half + QUESTIONS * g->cfg.ping_s
                              : 2u * next + g->cfg.silent_margin_s) * 1000u;
        g->next_ms[m.src] = (next + half) * 1000u;
        u->base_ms = two < most ? two : most;
        u->limit_ms = u->base_ms;
    }
    if (m.type == SN_T_VOTE && m.u.vote.evidence != 0 && m.u.vote.duration_s + 30u >= SN_VOTE_FAST_FOR_S) {
        /* From now on it votes once a minute; the library would miss it after 30 s if one gets lost. */
        u->limit_ms = SN_VOTE_MISSED * SN_VOTE_SLOW_MS;
    }
    u->base_ms = u->base_ms < most ? u->base_ms : most;
    u->limit_ms = u->limit_ms == 0 || u->limit_ms > most ? most : u->limit_ms;

    if (!alive) { /* perhaps a recording of a dead unit: it is asked, and only its answer proves life */
        u->heard_ms = was.heard_ms;
        u->silent = was.silent;
        u->gone = was.gone;
        back = false;
    }

    gw_keep_unit_t *k = &g->ku[m.src];
    const uint32_t utc = gw_utc(g);
    k->heard_utc = alive ? utc : k->heard_utc;
    txn_begin(g);

    const bool met = !doubt && rule_met(g, &m, now);
    gw_line_t l;
    uint8_t data[GW_ITEM_MAX];
    if (unit_line(g, &m, utc, &l)) {
        gw_line_pack(&l, data);
        memcpy(data + GW_LINE_LEN, buf, GW_FRAME_BODY);
        const uint8_t rank = rank_of(g, &m, &l);
        const uint8_t bad = l.health & (H_BATTERY | H_SENSOR_A | H_SENSOR_B | H_STORAGE);
        if (m.type == SN_T_VOTE) { /* an event is over when the unit says so, or when it counts from 0 again */
            const bool stopped = m.u.vote.evidence == 0;
            k->ended = k->ended != 0 || stopped || m.u.vote.duration_s + 5u < g->lasted_s[m.src];
            g->lasted_s[m.src] = stopped ? 0 : m.u.vote.duration_s;
            if (!stopped && k->ended != 0 && now - g->item_ms[m.src] > 60000u) {
                k->ended = 0;
                k->rank = 0; /* a new one: it gets an item of its own, but not more often than once a minute */
            }
        }
        if (rank > k->rank) {
            (void)txn_item(g, rank == 2 ? GW_C_FLOW : GW_C_WATCH, GW_I_FRAME, m.src, data, sizeof data);
            g->item_ms[m.src] = now;
            k->rank = rank;
        } else if (l.state == GW_S_TEST && (g->drill_ms[m.src] == 0 || now - g->drill_ms[m.src] > 60000u)) {
            (void)txn_item(g, GW_C_NOTICE, GW_I_FRAME, m.src, data, sizeof data);
            g->drill_ms[m.src] = now;
        } else if ((bad & ~k->health) != 0 || (u->shutdown && !k->shutdown)) {
            (void)txn_item(g, GW_C_NOTICE, GW_I_LINE, m.src, data, GW_LINE_LEN);
        }
        if (rank > 0 && rank == k->rank) {
            k->rank_utc = utc;
            g->rank_ms[m.src] = now;
        }
        k->health = bad;
        set_latest(g, m.src, GW_I_LINE, data, GW_LINE_LEN);
    }
    if (back) {
        silent_item(g, m.src, false, 0, ((uint32_t)now - was_heard) / 1000u);
    }
    bool ring = false;
    if (met && !muted(g, m.src, now)) {
        ring = true;
        if (!g->siren) {
            g->kb.siren = 1;
            g->kb.siren_utc = utc;
            g->rank_ms[0] = now;
            own_line(g, GW_S_FLOW, data);
            (void)txn_item(g, GW_C_FLOW, GW_I_LINE, 0, data, GW_LINE_LEN);
            set_latest(g, 0, GW_I_LINE, data, GW_LINE_LEN);
        } else if (utc - g->kb.siren_utc >= 60u) {
            g->kb.siren_utc = utc; /* so that a restart knows it is still going on */
            g->box_dirty = true;
        }
        g->rank_ms[0] = now;
        g->siren_until = now + g->cfg.siren_s * 1000u;
    }
    keep_unit(g, m.src);
    /* First stored, then rung: a replay after a power cut cannot ring it again. */
    txn_commit(g);
    if (ring) {
        siren_set(g, true);
    }
}

/* ---- silence ---- */

static void ask(gw_t *g, uint8_t unit, uint64_t now)
{
    sn_msg_t m;
    memset(&m, 0, sizeof m);
    m.type = SN_T_COMMAND;
    m.u.command.cmd = SN_CMD_PING;
    m.u.command.dst = unit;
    /* Waking a sleeping unit takes 1.3 s, in which this box hears nobody. One that has just spoken
     * in an event is awake. */
    const bool awake = g->heard_ms[unit] != 0 && now - g->heard_ms[unit] < 60000u && g->rank_ms[unit] != 0;
    sn_link_send(&g->radio, &m, !awake, NULL, (uint32_t)now);
    g->ping_ms[unit] = g->any_ping_ms = now;
}

static void silence_poll(gw_t *g, uint64_t now)
{
    bool quiet = true;
    for (uint8_t i = 1; i <= GW_UNITS; i++) {
        quiet = quiet && !recent(g->flow_ms[i], now, 30);
    }
    const bool may_ask = now - g->any_ping_ms >= 4000u; /* one question at a time */
    for (uint8_t i = 1; i <= GW_UNITS && may_ask && quiet; i++) { /* was that message of now or a recording? */
        if (g->gate.u[i - 1].known && g->doubt[i].ask &&
            (g->ping_ms[i] == 0 || now - g->ping_ms[i] >= 20000u)) {
            g->doubt[i].asked++;
            g->doubt[i].ask = g->doubt[i].asked < 3u;
            ask(g, i, now);
            break;
        }
    }
    for (uint8_t i = 1; i <= GW_UNITS; i++) { /* ask late ones first */
        const sn_unit_view_t *u = &g->gate.u[i - 1];
        const uint32_t late = due_ms(g, i);
        const uint32_t again = u->limit_ms > 300000u ? g->cfg.ping_s * 1000u : 7000u; /* hurry in an event */
        if (u->known && !u->silent && !u->shutdown && (uint32_t)now - u->heard_ms > late &&
            (g->ping_ms[i] == 0 || now - g->ping_ms[i] >= again) && now - g->any_ping_ms >= 4000u) {
            ask(g, i, now);
        }
    }
    for (uint8_t unit; (unit = sn_gate_poll(&g->gate, (uint32_t)now)) != 0;) {
        const sn_unit_view_t *u = &g->gate.u[unit - 1];
        txn_begin(g);
        silent_item(g, unit, true, (uint8_t)u->gone, ((uint32_t)now - u->heard_ms) / 1000u);
        keep_unit(g, unit);
        txn_commit(g);
    }
}

static void rank_poll(gw_t *g, uint64_t now)
{
    for (uint8_t i = 0; i < GW_SITES; i++) {
        if (g->rank_ms[i] != 0 && now - g->rank_ms[i] > GW_HOLD_MS) {
            g->rank_ms[i] = 0;
            if (i != 0) {
                g->ku[i].rank = 0;
                txn_begin(g);
                keep_unit(g, i);
                txn_commit(g);
            }
        }
    }
}

/* ---- links ---- */

static void link_switch(gw_t *g, int l, bool on, uint64_t now, uint64_t stay_off_ms)
{
    gw_link_t *k = &g->link[l];
    k->on = on;
    k->on_ms = now;
    k->waiting = false;
    k->fails = 0;
    k->state = GW_LS_OFF;
    k->off_until = on ? 0 : now + stay_off_ms;
    g->hal->link_power(g->hal->ctx, l, on);
}

static bool flow_waits(const gw_t *g, uint64_t now, uint32_t for_ms)
{
    for (int i = 0; i < GW_SLOTS; i++) {
        if (g->slot[i].used && g->slot[i].cls == GW_C_FLOW && now - g->slot[i].born >= for_ms) {
            return true;
        }
    }
    return false;
}

static bool wanted(gw_t *g, int l, uint64_t now, uint16_t mv)
{
    const gw_link_cfg_t *c = &g->cfg.link[l];
    if (c->standby) {
        if (mv >= g->cfg.batt_save_mv || flow_waits(g, now, 0)) {
            return true;
        }
        /* Battery nearly empty: keep only the cheapest one that works. */
        return g->life_link < 0 || g->life_link == l || !link_working(g, g->life_link);
    }
    const bool need = flow_waits(g, now, 20000u) ||
                      (mv >= g->cfg.batt_low_mv && g->none_ms != 0 && now - g->none_ms > 90000u) ||
                      (mv >= g->cfg.batt_bulk_mv && c->fast && g->rec_open);
    if (need) {
        g->link[l].need_ms = now;
    }
    const uint32_t linger = mv >= g->cfg.batt_low_mv ? 600000u : 0u;
    return need || (g->link[l].on && now - g->link[l].need_ms < linger);
}

static void links_poll(gw_t *g, uint64_t now)
{
    const uint16_t mv = g->hal->battery_mv(g->hal->ctx);
    int best = -1, ready = -1;
    bool standby_works = false;
    for (int l = 0; l < GW_LINKS; l++) {
        const gw_link_cfg_t *c = &g->cfg.link[l];
        gw_link_t *k = &g->link[l];
        if (c->kind == GW_LINK_NONE) {
            continue;
        }
        const bool want = wanted(g, l, now, mv);
        if (!k->on) {
            if (want && now >= k->off_until) {
                link_switch(g, l, true, now, 0);
            }
            continue;
        }
        if (!want) {
            link_switch(g, l, false, now, 0);
            continue;
        }
        const gw_link_state_t st = g->hal->link_state(g->hal->ctx, l);
        if (st == GW_LS_READY && k->state != GW_LS_READY) {
            k->ready_ms = now;
            k->fails = 0;
            k->waiting = false;
            for (int i = 0; i < GW_SLOTS; i++) { /* a fresh start: everything may go at once */
                g->slot[i].due[l] = 0;
                g->slot[i].tries[l] = 0;
            }
        }
        if (st != GW_LS_READY && k->state == GW_LS_READY) {
            k->on_ms = now; /* it searches again: give it its full time */
            k->waiting = false;
        }
        k->state = st;
        if (k->waiting && now >= k->deadline) {
            k->waiting = false;
            k->fails++;
        }
        /* A modem that never gets ready, or takes messages that never arrive, is switched off and
         * on. Each time without success it gets longer, because perhaps only the network is gone. */
        const uint32_t grow = 1u << (k->cycles < 5u ? k->cycles : 5u);
        if ((st != GW_LS_READY && now - k->on_ms > (uint64_t)c->start_s * 1000u * grow) ||
            (st == GW_LS_READY && k->fails >= 3u * (k->cycles < 4u ? k->cycles + 1u : 5u))) {
            k->cycles++;
            link_switch(g, l, false, now, c->standby ? 3000u : 60000u * grow);
            continue;
        }
        if (st == GW_LS_READY && (ready < 0 || c->cost < g->cfg.link[ready].cost)) {
            ready = l;
        }
        if (link_working(g, l)) {
            standby_works = standby_works || c->standby;
            best = best < 0 || c->cost < g->cfg.link[best].cost ? l : best;
        }
    }
    g->none_ms = standby_works ? 0 : g->none_ms != 0 ? g->none_ms : now;
    const int life = best >= 0 ? best : ready;
    if (life != g->life_link && life >= 0) {
        const bool slower = g->life_link < 0 || g->cfg.link[life].life_s > g->cfg.link[g->life_link].life_s;
        g->life_link = life;
        g->life_ms = 0; /* say so at once */
        for (uint8_t i = 1; i <= GW_UNITS && slower; i++) {
            /* On a slower link the old promise "next line within" no longer holds: renew it. */
            const sn_unit_view_t *u = &g->gate.u[i - 1];
            if (!u->known || u->silent || !g->site.u[i - 1].begun || g->ku[i].heard_utc == 0) {
                continue;
            }
            sn_msg_t m;
            gw_line_t line;
            memset(&m, 0, sizeof m);
            m.type = SN_T_HEALTH;
            m.net = g->cfg.net;
            m.src = i;
            m.boot = g->site.u[i - 1].boot;
            txn_begin(g);
            if (unit_line(g, &m, g->ku[i].heard_utc, &line)) {
                uint8_t d[GW_LINE_LEN];
                gw_line_pack(&line, d);
                set_latest(g, i, GW_I_LINE, d, sizeof d);
            }
            keep_unit(g, i);
            txn_commit(g);
        }
    }
    g->life_link = life;
}

static size_t put_item(uint8_t *p, size_t at, uint32_t id, uint8_t coding, uint8_t cls, const uint8_t *data, uint8_t len)
{
    gw_p32(p + at, id);
    p[at + 4u] = (uint8_t)((coding << 4) | cls);
    p[at + 5u] = len;
    memcpy(p + at + GW_ITEM_HEAD, data, len);
    return at + GW_ITEM_HEAD + len;
}

static void self_item(gw_t *g, uint8_t d[GW_SELF_LEN], uint64_t now)
{
    uint8_t on = 0, ok = 0;
    for (int l = 0; l < GW_LINKS; l++) {
        on |= (uint8_t)(g->link[l].on ? 1u << l : 0u);
        ok |= (uint8_t)(link_working(g, l) ? 1u << l : 0u);
    }
    const uint16_t mv = g->hal->battery_mv(g->hal->ctx);
    const uint64_t h = (now - g->start_ms) / 3600000u;
    memset(d, 0, GW_SELF_LEN);
    gw_p16(d, mv);
    d[2] = (uint8_t)g->hal->temp_c(g->hal->ctx);
    d[3] = box_health(g, mv);
    gw_p16(d + 4, (uint16_t)(h > 65535u ? 65535u : h));
    gw_p16(d + 6, (uint16_t)g->n_pend);
    d[8] = on;
    d[9] = ok;
    gw_p16(d + 10, (uint16_t)(g->old_start > 65535u ? 65535u : g->old_start));
    gw_p16(d + 12, g->kb.nvm.boot);
    gw_p16(d + 14, (uint16_t)(g->lost > 65535u ? 65535u : g->lost));
}

/* May this item use this link now? Alarms use all of them at once, the rest the cheapest first. */
static bool eligible(const gw_t *g, const gw_slot_t *s, int l, uint64_t now)
{
    if (!s->used || now < s->due[l]) {
        return false;
    }
    if (s->cls == GW_C_FLOW || l == g->life_link) {
        return true;
    }
    if (!g->cfg.link[l].standby) {
        return false;
    }
    return now - s->born > (s->cls == GW_C_WATCH ? 20000u : 60000u);
}

static void send_poll(gw_t *g, int l, uint64_t now)
{
    static uint8_t pkt[GW_PKT_MAX];
    const gw_link_cfg_t *c = &g->cfg.link[l];
    gw_link_t *k = &g->link[l];
    if (k->state != GW_LS_READY) {
        return;
    }
    const size_t room = (c->mtu < GW_PKT_MAX ? c->mtu : GW_PKT_MAX) - GW_PKT_TAG;
    size_t at = gw_pkt_begin(pkt, GW_P_ITEMS_ACK, g->cfg.gateway, g->kb.journal);
    int take[GW_SLOTS], n = 0;
    bool flow = false;
    for (int i = 0; i < GW_SLOTS; i++) {
        if (eligible(g, &g->slot[i], l, now)) { /* the most urgent first */
            int j = n++;
            for (; j > 0 && before(g->slot[i].cls, g->slot[i].id, g->slot[take[j - 1]].cls, g->slot[take[j - 1]].id); j--) {
                take[j] = take[j - 1];
            }
            take[j] = i;
            flow = flow || g->slot[i].cls == GW_C_FLOW;
        }
    }
    if (k->waiting && !flow) {
        return;
    }
    int packed = 0;
    for (; packed < n; packed++) {
        const gw_slot_t *s = &g->slot[take[packed]];
        if (at + GW_ITEM_HEAD + s->len > room) {
            break;
        }
        at = put_item(pkt, at, s->id, s->coding, s->cls, s->data, s->len);
    }
    bool life = false;
    bool sent_site[GW_SITES] = { false };
    const bool active = any_active(g);
    const uint64_t every = 1000u * (uint64_t)pace_s(g, active);
    if (l == g->life_link && !k->waiting && (g->life_ms == 0 || now - g->life_ms >= every || k->fails > 0)) {
        uint8_t d[GW_LINE_LEN], self[GW_SELF_LEN];
        self_item(g, self, now);
        if (at + 2u * GW_ITEM_HEAD + GW_LINE_LEN + GW_SELF_LEN <= room) {
            own_line(g, g->siren || (g->rank_ms[0] != 0 && now - g->rank_ms[0] < 60000u) ? GW_S_FLOW : GW_S_OK, d);
            at = put_item(pkt, at, 0, GW_I_LINE, active ? GW_C_UPDATE : GW_C_LIFE, d, sizeof d);
            at = put_item(pkt, at, 0, GW_I_SELF, GW_C_LIFE, self, sizeof self);
            life = true;
        }
        for (int i = 1; i < GW_SITES; i++) {
            gw_latest_t *t = &g->latest[i];
            if (t->fresh && t->len > 0 && at + GW_ITEM_HEAD + t->len <= room) {
                at = put_item(pkt, at, 0, t->coding, active ? GW_C_UPDATE : GW_C_LIFE, t->data, t->len);
                sent_site[i] = true;
            }
        }
    } else if (l != g->life_link && c->standby && !k->waiting && packed == 0 &&
               now - (k->ack_ms > k->sent_ms ? k->ack_ms : k->sent_ms) > (k->fails > 0 || k->ack_ms < k->ready_ms ? 60000u : 21600000u)) {
        /* An idle reserve link must prove now and then that it still works. */
        uint8_t self[GW_SELF_LEN];
        self_item(g, self, now);
        at = put_item(pkt, at, 0, GW_I_SELF, GW_C_LIFE, self, sizeof self);
    }
    if (at == GW_PKT_HEAD) {
        return;
    }
    at = gw_pkt_end(pkt, at, g->cfg.packet_key, g->cfg.packet_key_len);
    if (!g->hal->link_send(g->hal->ctx, l, pkt, at)) {
        return; /* busy: next time round */
    }
    k->packets++;
    k->bytes += (uint32_t)at;
    k->sent_ms = now;
    if (!k->waiting) {
        k->waiting = true;
        k->deadline = now + c->ack_s * 1000u;
    }
    for (int i = 0; i < packed; i++) {
        gw_slot_t *s = &g->slot[take[i]];
        const uint32_t grow = s->tries[l] < 6u ? 1u : 1u << (s->tries[l] < 10u ? s->tries[l] - 5u : 5u);
        s->due[l] = now + (uint64_t)c->ack_s * 1000u * grow;
        if (s->cls == GW_C_FLOW && s->tries[l] < 3u && c->ack_s > REPEAT_S) {
            s->due[l] = now + REPEAT_S * 1000u; /* on a slow link an alarm does not wait for a missing answer */
        }
        s->tries[l] = (uint8_t)(s->tries[l] < 255u ? s->tries[l] + 1u : 255u);
    }
    if (life) {
        g->life_ms = now;
        g->told_start = true;
        for (int i = 1; i < GW_SITES; i++) {
            g->latest[i].fresh = g->latest[i].fresh && !sent_site[i];
        }
    }
}

/* Recordings: only over a fast link that works, and never while an alarm waits. */
static void rec_poll(gw_t *g, uint64_t now)
{
    static uint8_t pkt[GW_PKT_MAX];
    if (g->hal->rec_next == NULL) {
        return;
    }
    if (!g->rec_open) {
        g->rec_open = g->hal->rec_next(g->hal->ctx, &g->rec_name, &g->rec_size);
        g->rec_off = 0;
        return;
    }
    for (int l = 0; l < GW_LINKS; l++) {
        gw_link_t *k = &g->link[l];
        const gw_link_cfg_t *c = &g->cfg.link[l];
        if (!c->fast || !link_working(g, l) || k->waiting || flow_waits(g, now, 0)) {
            continue;
        }
        const size_t mtu = c->mtu < GW_PKT_MAX ? c->mtu : GW_PKT_MAX;
        const size_t at = gw_pkt_begin(pkt, GW_P_PART, g->cfg.gateway, g->kb.journal);
        gw_p32(pkt + at, g->rec_name);
        gw_p32(pkt + at + 4u, g->rec_size);
        gw_p32(pkt + at + 8u, g->rec_off);
        const size_t n = g->hal->rec_read(g->hal->ctx, g->rec_name, g->rec_off, pkt + at + 12u, mtu - at - 12u - GW_PKT_TAG);
        const size_t len = gw_pkt_end(pkt, at + 12u + n, g->cfg.packet_key, g->cfg.packet_key_len);
        if (g->hal->link_send(g->hal->ctx, l, pkt, len)) {
            k->packets++;
            k->bytes += (uint32_t)len;
            k->sent_ms = now;
            k->waiting = true;
            k->deadline = now + c->ack_s * 1000u;
        }
        return;
    }
}

void gw_on_packet(gw_t *g, int l, const uint8_t *buf, size_t n)
{
    uint8_t kind, rec[4u * GW_SLOTS];
    uint16_t gateway;
    uint32_t journal;
    size_t len, done = 0;
    if (l < 0 || l >= GW_LINKS ||
        !gw_pkt_open(buf, n, g->cfg.packet_key, g->cfg.packet_key_len, &kind, &gateway, &journal, &len) ||
        gateway != g->cfg.gateway || journal != g->kb.journal || (kind != GW_P_ACK && kind != GW_P_PART_ACK)) {
        return;
    }
    const uint8_t *p = buf + GW_PKT_HEAD;
    gw_link_t *k = &g->link[l];
    k->ack_ms = now64(g);
    k->waiting = false;
    k->fails = 0;
    k->cycles = 0;
    k->acks++;
    if (kind == GW_P_PART_ACK) {
        if (len == 8u && g->rec_open && gw_g32(p) == g->rec_name && gw_g32(p + 4) <= g->rec_size) {
            g->rec_off = gw_g32(p + 4);
            if (g->rec_off == g->rec_size) {
                g->hal->rec_done(g->hal->ctx, g->rec_name);
                g->rec_open = false;
            }
        }
        return;
    }
    for (size_t i = 0; i + 4u <= len; i += 4u) {
        const int at = find(g, gw_g32(p + i));
        if (at >= 0) {
            remove_at(g, (uint32_t)at);
            if (done + 4u <= sizeof rec) {
                memcpy(rec + done, p + i, 4);
                done += 4u;
            }
        }
    }
    if (done > 0 && g->store_ok) { /* if this fails, the item is sent again after a restart: harmless */
        (void)gw_store_add(&g->store, GW_REC_ACK, rec, done, NULL);
    }
}

/* ---- clock ---- */

void gw_on_time(gw_t *g, uint32_t utc)
{
    const uint64_t now = now64(g);
    if (utc < FIRST_UTC || utc > LAST_UTC) {
        return;
    }
    const uint32_t mine = gw_utc(g), diff = utc > mine ? utc - mine : mine - utc;
    if (g->clock_valid && g->kb.clock_set_utc != 0 && diff > 60u) {
        /* A surprise: believe it only if a second one agrees. */
        const uint32_t expect = g->odd_utc + (uint32_t)((now - g->odd_ms) / 1000u);
        const uint32_t d2 = utc > expect ? utc - expect : expect - utc;
        if (g->odd_ms == 0 || now - g->odd_ms < 30000u || d2 > 10u) {
            if (g->odd_ms == 0 || d2 > 10u) {
                g->odd_utc = utc;
                g->odd_ms = now;
            }
            return;
        }
    }
    g->odd_ms = 0;
    const bool store = !gw_time_ok(g) || utc - g->kb.clock_set_utc > 3600u;
    if (utc < mine) { /* put back: no note may lie ahead of now */
        for (int i = 1; i <= GW_UNITS; i++) {
            gw_keep_unit_t *k = &g->ku[i];
            k->heard_utc = k->heard_utc > utc ? utc : k->heard_utc;
            k->flow_utc = k->flow_utc > utc ? utc : k->flow_utc;
            k->rank_utc = k->rank_utc > utc ? utc : k->rank_utc;
        }
        g->kb.siren_utc = g->kb.siren_utc > utc ? utc : g->kb.siren_utc;
        g->kb.mute_utc = g->kb.mute_utc > utc + GW_HOLD_MS / 1000u ? utc : g->kb.mute_utc;
    }
    if (diff >= 1u || !g->clock_valid) {
        g->hal->clock_set(g->hal->ctx, utc);
        g->utc0 = utc;
        g->utc0_ms = now;
    }
    g->clock_valid = true;
    if (store) {
        g->kb.clock_set_utc = utc;
        g->box_dirty = true;
        txn_begin(g);
        txn_commit(g);
    }
}

static void clock_poll(gw_t *g, uint64_t now)
{
    uint32_t t;
    if (g->clock_valid && now - g->clock_read_ms > 600000u) {
        g->clock_read_ms = now;
        const uint32_t mine = gw_utc(g);
        if (g->hal->clock_get(g->hal->ctx, &t) && t + 5u >= mine && t <= mine + 5u) { /* the chip is better than the crystal */
            g->utc0 = t;
            g->utc0_ms = now;
        } else { /* one of the two is wrong; the network will tell */
            g->odd_clock++;
        }
    }
}

/* ---- start ---- */

void gw_forget(gw_t *g, uint8_t unit)
{
    if (unit < 1 || unit > GW_UNITS) {
        return;
    }
    const uint32_t line_seq = g->ku[unit].line_seq;
    memset(&g->radio.seen[unit], 0, sizeof g->radio.seen[unit]);
    g->heard_ms[unit] = 0;
    g->radio.nvm.peer_boot[unit] = 0;
    g->kb.nvm = g->radio.nvm;
    memset(&g->ku[unit], 0, sizeof g->ku[unit]);
    g->ku[unit].line_seq = line_seq;
    memset(&g->gate.u[unit - 1], 0, sizeof g->gate.u[0]);
    g->gate.u[unit - 1].rms_dums = SN_NONE_U16;
    g->gate.u[unit - 1].known = true;
    g->gate.u[unit - 1].heard_ms = (uint32_t)now64(g);
    g->gate.u[unit - 1].limit_ms = g->gate.u[unit - 1].base_ms = g->cfg.silent_max_s * 1000u;
    g->box_dirty = true;
    txn_begin(g);
    keep_unit(g, unit);
    txn_commit(g);
}

static void restore_units(gw_t *g, uint64_t now)
{
    const uint32_t most = g->cfg.silent_max_s * 1000u;
    uint32_t newest = 0;
    for (int i = 1; i <= GW_UNITS; i++) {
        newest = g->ku[i].heard_utc > newest ? g->ku[i].heard_utc : newest;
    }
    const bool short_cut = age_ms(g, newest) <= 180000u; /* the box was away for a moment only */
    for (uint8_t i = 1; i <= GW_UNITS; i++) {
        const gw_keep_unit_t *k = &g->ku[i];
        sn_unit_view_t *u = &g->gate.u[i - 1];
        g->ku[i].line_seq += k->begun ? 1000u : 0u; /* some numbers may have been used that flash does not know */
        g->doubt[i].on = true;
        g->doubt[i].ask = true;
        if (k->boot != 0 || k->heard_utc != 0) {
            g->radio.seen[i] = (sn_seen_t){ .known = true, .boot = k->boot, .seq = k->seq, .window = k->window };
        }
        g->site.u[i - 1].seq = k->line_seq;
        g->site.u[i - 1].boot = k->line_boot;
        g->site.u[i - 1].begun = k->begun != 0;
        g->site.u[i - 1].flow = k->rank == 2;
        if (g->cfg.role[i] == GW_ROLE_NONE && !k->known) {
            continue;
        }
        /* In the middle of an event a unit is missed after 30 s. The box cannot know what it said
         * while the power was away: ask it at once, and wait five minutes for an answer. */
        const bool event = k->limit_s != 0 && k->limit_s * 1000u < most / 2u;
        const uint32_t limit = event ? 600000u : k->limit_s == 0 || k->limit_s * 1000u > most ? most : k->limit_s * 1000u;
        u->known = true;
        u->base_ms = most;
        u->limit_ms = limit;
        u->flags = k->flags;
        u->faults = k->faults;
        u->batt_mv = k->batt_mv;
        u->shutdown = k->shutdown != 0;
        u->silent = k->silent != 0;
        u->gone = (sn_gone_t)(k->silent != 0 ? k->silent - 1u : 0u);
        uint64_t age = k->heard_utc != 0 ? age_ms(g, k->heard_utc) : 0;
        /* It may have spoken while the box was without power: listen for one interval first. */
        g->next_ms[i] = (most - g->cfg.silent_margin_s * 1000u) / 2u; /* until it says so itself */
        const uint64_t oldest = event ? limit / 2u : short_cut ? limit : limit > g->next_ms[i] ? limit - g->next_ms[i] : 0;
        age = event ? oldest : age > oldest ? oldest : age;
        u->heard_ms = (uint32_t)(now - age);
        if (known_time(g, k->flow_utc)) { /* else it may be days old: the next vote counts anew */
            const uint64_t a = age_ms(g, k->flow_utc);
            g->flow_ms[i] = a < g->cfg.river_window_s * 1000u ? now - a : 0;
        }
        if (k->rank != 0) {
            const uint64_t a = age_ms(g, k->rank_utc);
            g->rank_ms[i] = a < GW_HOLD_MS ? now - a : now - GW_HOLD_MS - 1u;
        }
    }
}

bool gw_init(gw_t *g, const gw_cfg_t *cfg, const gw_hal_t *hal)
{
    if (gw_cfg_problem(cfg) != NULL) {
        return false;
    }
    memset(g, 0, sizeof *g);
    g->cfg = *cfg;
    g->hal = hal;
    g->starting = true;
    g->life_link = -1;
    g->start_ms = now64(g);
    g->cb.version = KEEP_VERSION;
    g->cb.next_id = 1;
    g->cb.journal = hal->random32(hal->ctx);
    g->shal = (sn_hal_t){ .ctx = g, .radio_airtime_ms = r_air, .radio_busy = r_busy, .radio_send = r_send,
                          .nvm_read = nvm_read, .nvm_write = nvm_write };
    const gw_store_user_t user = { .ctx = g, .snapshot = cb_snapshot, .replay = cb_replay, .live = cb_live,
                                   .evacuate = cb_evacuate };
    hal->siren(hal->ctx, false);
    g->store_ok = gw_store_open(&g->store, hal, &user);
    while (g->n_pend > 0 && g->pend[0].id < g->cb.oldest_id) {
        remove_at(g, 0); /* acknowledged long ago; only the note about it is gone */
    }
    /* Numbers may have been used that flash does not know of. The receiver takes a used number for a
     * double and throws the item away, so leave a gap at each start. */
    g->cb.next_id += 1000u;
    g->cb.line_seq += 100000u;
    g->kb = g->cb;
    memcpy(g->ku, g->cu, sizeof g->ku);

    uint32_t t = 0;
    g->utc0_ms = g->clock_read_ms = now64(g);
    g->clock_valid = hal->clock_get(hal->ctx, &t) && t >= FIRST_UTC && t <= LAST_UTC;
    if (!g->clock_valid) { /* go on from the newest time ever noted */
        t = g->kb.clock_set_utc > FIRST_UTC ? g->kb.clock_set_utc : FIRST_UTC;
        for (int i = 1; i <= GW_UNITS; i++) {
            t = g->ku[i].heard_utc > t ? g->ku[i].heard_utc : t;
        }
    }
    g->utc0 = t;

    sn_link_init(&g->radio, &g->shal, cfg->net, SN_GATEWAY_ID, cfg->radio_key, 1, false);
    sn_gate_init(&g->gate);
    sn_site_init(&g->site);
    restore_units(g, g->start_ms);

    if (known_time(g, g->kb.mute_utc - (g->kb.mute_utc > 0 ? GW_HOLD_MS / 1000u : 0u)) && g->kb.mute_utc > gw_utc(g)) {
        g->mute_until = g->start_ms + (uint64_t)(g->kb.mute_utc - gw_utc(g)) * 1000u;
        const uint32_t gone = (uint16_t)(gw_utc(g) / 60u - g->kb.mute_min), most = MUTE_MOST_MS / 60000u;
        g->mute_most = g->start_ms + (gone < most ? most - gone : 0u) * 60000u;
    }
    /* A siren that was ringing goes on, unless its time is over. */
    if (g->kb.siren != 0) {
        const uint64_t age = age_ms(g, g->kb.siren_utc), full = cfg->siren_s * 1000u;
        /* Without a clock the alarm may be days old. A unit that still votes starts it again at once. */
        if (age < full && g->clock_valid) {
            g->siren_until = g->start_ms + full - age;
            g->rank_ms[0] = g->start_ms;
            siren_set(g, true);
        } else {
            g->kb.siren = 0;
        }
    }
    g->box_dirty = true; /* the new count of starts must be stored before the radio is used */
    txn_begin(g);
    txn_commit(g);
    if (g->behind || !g->store_ok) {
        /* This start cannot be noted, so the next one would use the same numbers again, and the
         * receiver would take new alarms for doubles. A journal of its own avoids that. */
        g->kb.journal = hal->random32(hal->ctx);
    }
    refill(g);
    g->starting = false;
    for (int l = 0; l < GW_LINKS; l++) {
        if (cfg->link[l].kind != GW_LINK_NONE) {
            hal->link_power(hal->ctx, l, false);
        }
    }
    return true;
}

void gw_poll(gw_t *g)
{
    const uint64_t now = now64(g);
    clock_poll(g, now);
    sn_link_poll(&g->radio, (uint32_t)now);
    siren_poll(g, now);
    silence_poll(g, now);
    rank_poll(g, now);
    links_poll(g, now);
    catch_up(g, now);
    refill(g);
    for (int l = 0; l < GW_LINKS; l++) {
        if (g->link[l].on) {
            send_poll(g, l, now);
        }
    }
    rec_poll(g, now);
}
