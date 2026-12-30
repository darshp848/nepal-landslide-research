/* The recording memory: finding the newest page, erasing ahead, power cuts. The chip is a
 * small one (XF_PAGES), so that the ring goes round often. */
#include <stdlib.h>
#include <string.h>

#include "../../../sensornode/firmware/test/check.h"
#include "board.h"
#include "sn_rec.h"

static uint8_t mem[XF_PAGES * 256u];
static uint32_t now_us, busy_until;
static bool wel, down, dark;
static int until_cut = -1, doubles, while_busy, worst_ms;

uint32_t sys_millis(void) { return now_us / 1000u; }
void sys_delay_us(uint32_t us) { now_us += us; }

static bool cut(void)
{
    const bool c = until_cut == 0;
    until_cut -= until_cut >= 0 ? 1 : 0;
    dark = dark || c;
    return c;
}

void bus_flash(const uint8_t *cmd, size_t n_cmd, const uint8_t *tx, uint8_t *rx, size_t n)
{
    now_us += (uint32_t)(n_cmd + n);
    const uint32_t at = n_cmd == 4 ? ((uint32_t)cmd[1] << 16 | (uint32_t)cmd[2] << 8 | cmd[3]) % sizeof mem : 0;
    if (dark) {
        if (rx != NULL) {
            memset(rx, 0, n); /* reads as "not busy" so that the program goes on to its end */
        }
        return;
    }
    const bool busy = (int32_t)(now_us - busy_until) < 0;
    while_busy += busy && cmd[0] != 0x05;
    CHECK(!down || cmd[0] == 0xAB);
    switch (cmd[0]) {
    case 0x05: *rx = busy; break;
    case 0x9F: rx[0] = 0xEF; rx[1] = 0x40; rx[2] = 0x18; break;
    case 0x06: wel = true; break;
    case 0xB9: down = true; break;
    case 0xAB: down = false; break;
    case 0x03: memcpy(rx, mem + at, n); break;
    case 0x02: {
        CHECK(wel && n == 256 && at % 256u == 0);
        const size_t good = cut() ? (size_t)rand() % 256u : 256u;
        for (size_t i = 0; i < 256u; i++) {
            doubles += mem[at + i] != 0xFFu;
            mem[at + i] &= i < good ? tx[i] : 0xFFu;
        }
        busy_until = now_us + 400u;
        wel = false;
        break;
    }
    case 0x20: {
        CHECK(wel);
        if (cut()) {
            for (uint32_t i = 0; i < 4096u; i++) {
                mem[(at & ~4095u) + i] |= (uint8_t)rand();
            }
        } else {
            memset(mem + (at & ~4095u), 0xFF, 4096);
        }
        busy_until = now_us + 400000u;
        wel = false;
        break;
    }
    default: CHECK(false);
    }
}

static uint32_t last_index; /* contents of the page written last */
static uint16_t boot;

static void write_page(uint32_t page, uint32_t index)
{
    sn_rec_page_t p = { .magic = SN_REC_MAGIC, .unit = 1, .boot = boot, .event = 0, .ms = now_us / 1000u, .index = index };
    for (int i = 0; i < SN_REC_SAMPLES; i++) {
        p.v[i] = (int16_t)rand();
    }
    const uint32_t t = now_us;
    CHECK(xf_write(page, (const uint8_t *)&p));
    const int ms = (int)((now_us - t) / 1000u);
    worst_ms = ms > worst_ms ? ms : worst_ms;
}

static void settle(uint32_t ms) /* the main loop, 170 rounds a second */
{
    for (uint32_t t = 0; t < ms; t += 6u) {
        now_us += 6000u;
        xf_poll();
    }
}

int main(void)
{
    memset(mem, 0xFF, sizeof mem);
    CHECK(xf_init());
    CHECK_EQ(xf_start(), 0);

    /* quiet starts must not move or wear anything */
    for (int i = 0; i < 20; i++) {
        settle(1000);
        CHECK(xf_init());
        CHECK_EQ(xf_start(), 0);
    }
    CHECK_EQ(xf_stat()->erased, 0);

    srand(1);
    int cuts = 0;
    uint32_t start = 0;
    for (int run = 0; run < 600; run++) {
        const bool cut_run = run % 3 == 2;
        const uint32_t pages = 1u + (uint32_t)rand() % (XF_PAGES / 2u);
        boot++;
        until_cut = cut_run ? rand() % (int)(pages + pages / 16u + 1u) : -1;
        uint32_t p = start, done = 0;
        settle(3000);
        for (; done < pages && !dark; done++) {
            write_page(p, done);
            p = (p + 1u) % XF_PAGES;
            settle(done < 32u ? 350 : 700); /* two pages for each new one at first, then one */
        }
        settle(100);
        cuts += dark;
        const bool was_dark = dark;
        dark = false;
        until_cut = -1;
        down = false;
        wel = false;
        CHECK(xf_init());
        start = xf_start();
        if (!was_dark) {
            CHECK_EQ(start, p);
            last_index = done - 1u;
            const uint32_t last = (p + XF_PAGES - 1u) % XF_PAGES;
            const sn_rec_page_t *q = (const sn_rec_page_t *)(const void *)(mem + last * 256u);
            CHECK(q->boot == boot && q->index == last_index);
        } else {
            /* at most the torn page's sector is passed over, and nothing is overwritten */
            const uint32_t ahead = (start + XF_PAGES - p) % XF_PAGES;
            CHECK(ahead <= 2u * XF_SECTOR || ahead >= XF_PAGES - 2u * XF_SECTOR);
        }
    }
    CHECK_EQ(doubles, 0);
    CHECK_EQ(while_busy, 0);

    /* 30 pages at once, as at the end of a long recording */
    boot++;
    settle(5000);
    for (uint32_t i = 0; i < 30; i++) {
        write_page((start + i) % XF_PAGES, i);
    }
    settle(3000);
    CHECK_EQ(xf_stat()->failed, 0);
    printf("flash ring: %d checks, %d failed; %d power cuts, longest wait for a full queue %d ms\n",
           checks_run, checks_failed, cuts, worst_ms);
    return checks_failed != 0;
}
