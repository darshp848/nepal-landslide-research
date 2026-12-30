#include "gw_store.h"

#include <string.h>

#define SECTOR_MAGIC 0x31574753u /* "SGW1" */
#define REC_MAGIC 0x5Au
#define HEAD_LEN 12u /* magic, number, crc */
#define REC_HEAD 4u  /* magic, type, length */
#define REC_TAIL 4u  /* crc over number of the sector, head and payload */

uint32_t gw_crc32(uint32_t crc, const void *data, size_t n)
{
    const uint8_t *p = data;
    crc = ~crc;
    while (n-- > 0) {
        crc ^= *p++;
        for (int k = 0; k < 8; k++) {
            crc = (crc >> 1) ^ (0xEDB88320u & (0u - (crc & 1u)));
        }
    }
    return ~crc;
}

static uint32_t base(uint32_t sector) { return sector * GW_SECTOR; }

static bool sector_seq(const gw_store_t *s, uint32_t sector, uint32_t *seq)
{
    uint32_t h[3];
    if (!s->hal->flash_read(s->hal->ctx, base(sector), h, sizeof h) || h[0] != SECTOR_MAGIC ||
        h[2] != gw_crc32(0, h, 8)) {
        return false;
    }
    *seq = h[1];
    return true;
}

/* Length of the good record at off, or -1. Payload goes to buf. */
static int record(const gw_store_t *s, uint32_t sector, uint32_t seq, uint32_t off, uint8_t *type, uint8_t *buf)
{
    uint8_t h[REC_HEAD];
    uint32_t want;
    if (off + REC_HEAD + REC_TAIL > GW_SECTOR || !s->hal->flash_read(s->hal->ctx, base(sector) + off, h, sizeof h) ||
        h[0] != REC_MAGIC) {
        return -1;
    }
    const uint32_t len = h[2] | ((uint32_t)h[3] << 8);
    if (len > GW_REC_MAX || off + REC_HEAD + len + REC_TAIL > GW_SECTOR ||
        !s->hal->flash_read(s->hal->ctx, base(sector) + off + REC_HEAD, buf, len) ||
        !s->hal->flash_read(s->hal->ctx, base(sector) + off + REC_HEAD + len, &want, sizeof want)) {
        return -1;
    }
    uint32_t crc = gw_crc32(0, &seq, sizeof seq);
    crc = gw_crc32(crc, h, sizeof h);
    if (gw_crc32(crc, buf, len) != want) {
        return -1;
    }
    *type = h[1];
    return (int)len;
}

/* Program and read back: a worn cell must not pass for a stored alarm. */
static bool program(gw_store_t *s, uint32_t addr, const uint8_t *data, size_t n)
{
    uint8_t back[64];
    if (!s->hal->flash_program(s->hal->ctx, addr, data, n)) {
        return false;
    }
    for (size_t k = 0; k < n; k += sizeof back) {
        const size_t m = n - k < sizeof back ? n - k : sizeof back;
        if (!s->hal->flash_read(s->hal->ctx, addr + (uint32_t)k, back, m) || memcmp(back, data + k, m) != 0) {
            return false;
        }
    }
    return true;
}

static bool append(gw_store_t *s, uint8_t type, const uint8_t *data, size_t len, uint32_t *addr)
{
    static uint8_t rec[REC_HEAD + GW_REC_MAX + REC_TAIL];
    rec[0] = REC_MAGIC;
    rec[1] = type;
    rec[2] = (uint8_t)(len & 0xffu);
    rec[3] = (uint8_t)(len >> 8);
    memmove(rec + REC_HEAD, data, len);
    uint32_t crc = gw_crc32(0, &s->seq, sizeof s->seq);
    crc = gw_crc32(crc, rec, REC_HEAD + len);
    memcpy(rec + REC_HEAD + len, &crc, sizeof crc);
    const size_t total = REC_HEAD + len + REC_TAIL;
    const uint32_t at = base(s->head) + s->off;
    if (!program(s, at, rec, total)) {
        s->errors++;
        s->off = GW_SECTOR; /* what lies there now is unknown: go on in the next sector */
        return false;
    }
    s->off += (uint32_t)total;
    if (addr != NULL) {
        *addr = at + REC_HEAD;
    }
    return true;
}

static bool reusable(const gw_store_t *s, uint32_t k)
{
    return k != s->head && k != s->state &&
           (s->number[k] == 0 || !s->user.live(s->user.ctx, base(k), base(k) + GW_SECTOR));
}

/* The reusable sector written longest ago, so that all wear alike; -1 if there is none. */
static int pick(const gw_store_t *s)
{
    int best = -1;
    for (uint32_t i = 1; i <= s->hal->flash_sectors; i++) {
        const uint32_t k = (s->head + i) % s->hal->flash_sectors;
        if (reusable(s, k) && (best < 0 || s->number[k] < s->number[best])) {
            best = (int)k;
        }
    }
    return best;
}

/* Begin another sector: erase, number, snapshot. Tries further ones if one is worn out. */
static bool advance(gw_store_t *s)
{
    static uint8_t snap[GW_REC_MAX];
    for (int tries = 0; tries < 4; tries++) {
        const int next = pick(s);
        if (next < 0) {
            return false;
        }
        uint32_t h[3] = { SECTOR_MAGIC, ++s->seq, 0 };
        h[2] = gw_crc32(0, h, 8);
        s->erases++;
        s->number[next] = 0;
        const bool good = s->hal->flash_erase(s->hal->ctx, (uint32_t)next) &&
                          program(s, base((uint32_t)next), (const uint8_t *)h, sizeof h);
        s->head = (uint32_t)next;
        s->number[next] = s->seq;
        s->off = HEAD_LEN;
        if (good && append(s, GW_REC_STATE, snap, s->user.snapshot(s->user.ctx, snap, sizeof snap), NULL)) {
            s->state = s->head;
            return true;
        }
        s->errors++;
        s->off = GW_SECTOR;
    }
    return false;
}

/* Keep some sectors reusable by moving what matters out of the oldest. */
static void make_room(gw_store_t *s)
{
    if (s->moving) {
        return;
    }
    s->moving = true;
    for (int round = 0; round < 4; round++) {
        uint32_t spare = 0;
        int oldest = -1;
        for (uint32_t k = 0; k < s->hal->flash_sectors; k++) {
            if (reusable(s, k)) {
                spare++;
            } else if (k != s->head && k != s->state && (oldest < 0 || s->number[k] < s->number[oldest])) {
                oldest = (int)k;
            }
        }
        if (spare >= 4u || oldest < 0) {
            break;
        }
        s->user.evacuate(s->user.ctx, base((uint32_t)oldest), base((uint32_t)oldest) + GW_SECTOR);
    }
    s->moving = false;
}

bool gw_store_add(gw_store_t *s, uint8_t type, const void *data, size_t len, uint32_t *addr)
{
    if (!s->open || len > GW_REC_MAX) {
        return false;
    }
    bool good = false, moved_on = false;
    for (int tries = 0; tries < 4 && !good; tries++) {
        if (s->off + REC_HEAD + len + REC_TAIL > GW_SECTOR) {
            if (!advance(s)) {
                s->errors++;
                return false;
            }
            moved_on = true;
        }
        good = append(s, type, data, len, addr);
    }
    s->copies += good && type == GW_REC_COPY ? 1u : 0u;
    if (moved_on) {
        make_room(s); /* after our own record, which must not wait behind copies */
    }
    return good;
}

bool gw_store_open(gw_store_t *s, const gw_hal_t *hal, const gw_store_user_t *user)
{
    static uint8_t buf[GW_REC_MAX];
    memset(s, 0, sizeof *s);
    s->hal = hal;
    s->user = *user;
    const uint32_t n = hal->flash_sectors;
    if (n < GW_SECTORS_MIN || n > GW_SECTORS_MAX) {
        return false;
    }
    s->head = n - 1u;
    s->state = n; /* none */
    for (uint32_t k = 0; k < n; k++) {
        uint32_t q;
        if (sector_seq(s, k, &q)) {
            s->number[k] = q;
        }
    }
    for (uint32_t done = 0;;) { /* the oldest first */
        uint32_t k = n;
        for (uint32_t j = 0; j < n; j++) {
            if (s->number[j] > done && (k == n || s->number[j] < s->number[k])) {
                k = j;
            }
        }
        if (k == n) {
            break;
        }
        done = s->number[k];
        s->seq = done;
        s->head = k;
        uint32_t off = HEAD_LEN;
        uint8_t type;
        for (int len; (len = record(s, k, done, off, &type, buf)) >= 0;) {
            if (type == GW_REC_STATE) {
                s->state = k;
            }
            s->user.replay(s->user.ctx, type, buf, (size_t)len, base(k) + off + REC_HEAD);
            off += REC_HEAD + (uint32_t)len + REC_TAIL;
        }
    }
    /* Always go on in a fresh sector: the last one may end in half a record. */
    s->open = true;
    s->open = advance(s);
    if (s->open) {
        make_room(s);
    }
    return s->open;
}
