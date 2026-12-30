/* Recordings in the flash memory W25Q128 (16 MB, 65536 pages of 256 bytes).
 *
 * Erasing 4 KB takes 45 ms, at worst 400 ms (data sheet, 9.6). Nothing waits for it:
 *  - xf_write only copies the page into a short queue;
 *  - xf_poll does one short step at a time: start, ask whether it is done, compare;
 *  - at least CLEAN_AHEAD pages after the newest one are kept erased, more than a minute
 *    of samples, so that a recording never meets an unerased page;
 *  - while the chip erases inside, the bus is free for the converter.
 * The erased gap also shows after a restart where the newest page is. */
#include <string.h>

#include "board.h"
#include "sn_rec.h"

#define QUEUE 8u
#define CLEAN_AHEAD (6u * XF_SECTOR)
#define SLEEP_AFTER_MS 2000u

enum { C_WREN = 0x06, C_STATUS = 0x05, C_READ = 0x03, C_PROGRAM = 0x02, C_ERASE = 0x20,
       C_ERASE_ALL = 0xC7, C_SLEEP = 0xB9, C_WAKE = 0xAB, C_ID = 0x9F };
typedef enum { IDLE = 0, PROGRAMMING, ERASING, ERASING_ALL } step_t;

static struct { uint32_t page; uint8_t data[256]; } queue[QUEUE];
static uint8_t q_first, q_count;
static step_t step;
static uint32_t next;          /* where the next page is expected */
static uint32_t clean_to;      /* pages from `next` up to here (not included) are erased; full sectors */
static uint32_t since_ms;
static bool asleep, want_erase_all;
static xf_stat_t stat;

static void address(uint8_t cmd, uint32_t page, uint8_t out4[4])
{
    out4[0] = cmd;
    out4[1] = (uint8_t)(page >> 8);
    out4[2] = (uint8_t)page;
    out4[3] = 0;
}

static void simple(uint8_t cmd) { bus_flash(&cmd, 1, NULL, NULL, 0); }

static bool chip_busy(void)
{
    const uint8_t cmd = C_STATUS;
    uint8_t s;
    bus_flash(&cmd, 1, NULL, &s, 1);
    return (s & 1u) != 0;
}

static void wake(void)
{
    if (asleep) {
        simple(C_WAKE);
        sys_delay_us(5); /* 3 us */
        asleep = false;
    }
}

static void raw_read(uint32_t page, uint8_t *data, size_t n)
{
    uint8_t cmd[4];
    address(C_READ, page % XF_PAGES, cmd);
    bus_flash(cmd, 4, NULL, data, n);
}

static bool all_ff(const uint8_t *p, size_t n)
{
    while (n > 0 && *p == 0xFFu) {
        p++;
        n--;
    }
    return n == 0;
}

static bool page_blank(uint32_t page)
{
    uint8_t d[256];
    raw_read(page, d, sizeof d);
    return all_ff(d, sizeof d);
}

static bool sector_blank(uint32_t page)
{
    for (uint32_t i = 0; i < XF_SECTOR; i++) {
        if (!page_blank(page + i)) {
            return false;
        }
    }
    return true;
}

typedef struct { bool used; uint16_t boot, event; uint32_t index; } mark_t;

static mark_t look(uint32_t page)
{
    uint8_t h[16];
    raw_read(page, h, sizeof h);
    mark_t m = { .used = h[0] == (SN_REC_MAGIC & 0xFFu) && h[1] == (SN_REC_MAGIC >> 8),
                 .boot = (uint16_t)(h[4] | (h[5] << 8)), .event = (uint16_t)(h[6] | (h[7] << 8)),
                 .index = h[12] | ((uint32_t)h[13] << 8) | ((uint32_t)h[14] << 16) | ((uint32_t)h[15] << 24) };
    return m;
}

static bool newer(const mark_t *a, const mark_t *b)
{
    const int16_t d = (int16_t)(a->boot - b->boot);
    return d != 0 ? d > 0 : a->event != b->event ? a->event > b->event : a->index > b->index;
}

/* The newest page is the last used one before a gap. If power failed at a bad moment there may
 * be more than one gap; then the boot counter, recording and page number decide. */
static uint32_t find_start(void)
{
    mark_t best = { 0 };
    uint32_t at = 0;
    mark_t here = look(0);
    const mark_t first = here;
    for (uint32_t s = 0; s < XF_PAGES; s += XF_SECTOR) {
        const mark_t after = s + XF_SECTOR < XF_PAGES ? look(s + XF_SECTOR) : first;
        if (here.used && (!after.used || newer(&here, &after)) && (!best.used || newer(&here, &best))) {
            best = here;
            at = s;
        }
        here = after;
    }
    if (!best.used) {
        return 0;
    }
    uint32_t last = at;
    for (uint32_t p = at + 1u; p < at + XF_SECTOR; p++) {
        const mark_t m = look(p);
        if (m.used && newer(&m, &best)) {
            best = m;
            last = p;
        }
    }
    /* The rest of the sector must be blank. If not (a page torn by a power failure), go on in the next. */
    const uint32_t end = at + XF_SECTOR;
    for (uint32_t p = last + 1u; p < end; p++) {
        if (!page_blank(p)) {
            return end % XF_PAGES;
        }
    }
    return (last + 1u) % XF_PAGES;
}

bool xf_init(void)
{
    memset(&stat, 0, sizeof stat);
    q_first = q_count = 0;
    step = IDLE;
    want_erase_all = false;
    asleep = true;
    wake();
    for (int i = 0; i < 500 && chip_busy(); i++) { /* an erase may still run from before the reset */
        sys_delay_us(1000);
    }
    const uint8_t cmd = C_ID;
    uint8_t id[3];
    bus_flash(&cmd, 1, NULL, id, sizeof id);
    stat.present = id[0] == 0xEFu && id[2] == 0x18u;
    if (!stat.present) {
        return false;
    }
    next = find_start();
    clean_to = (next + XF_SECTOR - 1u) / XF_SECTOR * XF_SECTOR % XF_PAGES;
    since_ms = sys_millis();
    return true;
}

uint32_t xf_start(void) { return next; }
const xf_stat_t *xf_stat(void) { return &stat; }
bool xf_ready(void) { return step == IDLE && !want_erase_all; }

void xf_read(uint32_t page, uint8_t *data)
{
    if (!stat.present) {
        memset(data, 0xFF, 256);
        return;
    }
    wake();
    since_ms = sys_millis();
    raw_read(page, data, 256);
}

void xf_erase_all(void) { want_erase_all = stat.present; }

static uint32_t clean_left(void) { return (clean_to - next) % XF_PAGES; }

static void start_erase(uint32_t page)
{
    uint8_t cmd[4];
    address(C_ERASE, page, cmd);
    simple(C_WREN);
    bus_flash(cmd, 4, NULL, NULL, 0);
    step = ERASING;
}

static void start_program(void)
{
    uint8_t cmd[4];
    address(C_PROGRAM, queue[q_first].page, cmd);
    simple(C_WREN);
    bus_flash(cmd, 4, queue[q_first].data, NULL, 256);
    step = PROGRAMMING;
}

static void drop_first(void)
{
    q_first = (uint8_t)((q_first + 1u) % QUEUE);
    q_count--;
}

static void finished(void)
{
    if (step == PROGRAMMING) {
        uint8_t d[256];
        raw_read(queue[q_first].page, d, sizeof d);
        if (memcmp(d, queue[q_first].data, sizeof d) == 0) {
            stat.written++;
        } else {
            stat.failed++;
        }
        next = (queue[q_first].page + 1u) % XF_PAGES;
        drop_first();
    } else if (step == ERASING) {
        clean_to = (clean_to + XF_SECTOR) % XF_PAGES;
        stat.erased++;
    } else {
        /* Begin again at 0: find_start expects that a sector is filled from its first page on. */
        next = 0;
        clean_to = XF_PAGES - XF_SECTOR;
        stat.erasing_all = false;
    }
    step = IDLE;
}

void xf_poll(void)
{
    if (!stat.present) {
        return;
    }
    if (step != IDLE) {
        if (chip_busy()) {
            return;
        }
        finished();
        since_ms = sys_millis();
        return;
    }
    const bool page_ready = q_count > 0 && clean_left() > 0;
    if (want_erase_all || q_count > 0 || clean_left() < CLEAN_AHEAD) {
        wake();
        since_ms = sys_millis();
        if (want_erase_all) {
            want_erase_all = false;
            stat.erasing_all = true;
            stat.dropped += q_count;
            q_count = 0;
            simple(C_WREN);
            simple(C_ERASE_ALL);
            step = ERASING_ALL;
        } else if (page_ready) {
            start_program();
        } else if (sector_blank(clean_to)) {
            clean_to = (clean_to + XF_SECTOR) % XF_PAGES;
        } else {
            start_erase(clean_to);
        }
    } else if (!asleep && sys_millis() - since_ms > SLEEP_AFTER_MS) {
        simple(C_SLEEP);
        asleep = true;
    }
}

bool xf_write(uint32_t page, const uint8_t *data)
{
    if (!stat.present) {
        return false;
    }
    if (stat.erasing_all || want_erase_all) { /* somebody at the service port wanted it so */
        stat.dropped++;
        return true;
    }
    /* Full queue: work it off here. Samples go on arriving by interrupt meanwhile. */
    const uint32_t from = sys_millis();
    while (q_count == QUEUE) {
        xf_poll();
        if (sys_millis() - from > 1000u) {
            stat.dropped++;
            return false;
        }
    }
    const uint8_t slot = (uint8_t)((q_first + q_count) % QUEUE);
    queue[slot].page = page % XF_PAGES;
    memcpy(queue[slot].data, data, 256);
    q_count++;
    return stat.failed == 0;
}
