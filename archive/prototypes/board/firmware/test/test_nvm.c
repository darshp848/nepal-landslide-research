/* The store in the processor's flash, with the power cut at every single write and erase. */
#include <string.h>

#include "../../../sensornode/firmware/test/check.h"
#include "board.h"

uint8_t nvm_mem[8192];
static bool ecc_bad[1024];
static int until_cut = -1;      /* writes and erases left before the power fails */
static bool dark;               /* power is gone: nothing works until the next start */
static int erases;

static bool cut(void)
{
    if (until_cut == 0) {
        dark = true;
    }
    until_cut -= until_cut >= 0 ? 1 : 0;
    return dark;
}

bool nvm_hw_erase(uint32_t page)
{
    if (dark) {
        return false;
    }
    if (cut()) { /* half erased: some bits gone, some not */
        for (int i = 0; i < 2048; i++) {
            nvm_mem[page * 2048u + (unsigned)i] |= (uint8_t)(i * 37);
        }
        for (int i = 0; i < 256; i += 3) {
            ecc_bad[page * 256u + (unsigned)i] = true;
        }
        return false;
    }
    erases++;
    memset(nvm_mem + page * 2048u, 0xFF, 2048);
    memset(ecc_bad + page * 256u, 0, 256 * sizeof ecc_bad[0]);
    return true;
}

bool nvm_hw_write8(uint32_t at, const uint8_t *p)
{
    static const uint8_t ff[8] = { 255, 255, 255, 255, 255, 255, 255, 255 };
    if (dark) {
        return false;
    }
    CHECK(at % 8 == 0 && memcmp(nvm_mem + at, ff, 8) == 0 && !ecc_bad[at / 8]);
    if (cut()) {
        for (int i = 0; i < 8; i++) {
            nvm_mem[at + (unsigned)i] = p[i] | 0x5A;
        }
        ecc_bad[at / 8] = at % 16 == 0; /* sometimes it even reads without error */
        return false;
    }
    memcpy(nvm_mem + at, p, 8);
    return true;
}

bool nvm_hw_ecc(uint32_t at, uint32_t n)
{
    for (uint32_t i = 0; i < n; i += 8) {
        if (ecc_bad[(at + i) / 8]) {
            return true;
        }
    }
    return false;
}

static void restart(void)
{
    dark = false;
    until_cut = -1;
    nvm_init();
}

int main(void)
{
    uint8_t set[44], got[48];
    uint32_t count, back;
    memset(nvm_mem, 0xFF, sizeof nvm_mem);
    nvm_init();
    CHECK(!nvm_get(1, &back, 4));

    /* 1000 changes with a restart now and then; the rare settings must survive the moving about */
    for (int i = 0; i < 44; i++) {
        set[i] = (uint8_t)(i * 7);
    }
    CHECK(nvm_put(2, set, sizeof set));
    for (count = 1; count <= 1000; count++) {
        CHECK(nvm_put(1, &count, 4));
        CHECK(nvm_get(1, &back, 4) && back == count);
        if (count % 13 == 0) {
            nvm_init();
        }
        CHECK(nvm_get(2, got, sizeof set) && memcmp(got, set, sizeof set) == 0);
    }
    CHECK(erases < 40); /* 1000 records of 64 bytes: about 31 pages */

    /* no write when nothing changes */
    const int before = erases;
    for (int i = 0; i < 500; i++) {
        CHECK(nvm_put(2, set, sizeof set));
    }
    CHECK_EQ(erases, before);

    /* power cut at every step of a change: afterwards the old or the new value, never none */
    int old_kept = 0, new_kept = 0;
    for (int step = 0; step < 4000; step++) {
        restart();
        CHECK(nvm_get(1, &back, 4));
        const uint32_t was = back, now = was + 1u;
        until_cut = step % 23;
        const bool said = nvm_put(1, &now, 4);
        const bool lights_out = dark;
        if (step % 5 == 0) { /* the next start is cut as well */
            dark = false;
            until_cut = step % 9;
            nvm_init();
        }
        restart();
        CHECK(nvm_get(1, &back, 4) && (back == was || back == now));
        CHECK(!said || lights_out || back == now);
        old_kept += back == was;
        new_kept += back == now;
        CHECK(nvm_get(2, got, sizeof set) && memcmp(got, set, sizeof set) == 0);
    }
    CHECK(old_kept > 1000 && new_kept > 1000);
    printf("nvm: %d checks, %d failed; power cuts: old value kept %d times, new value %d times\n",
           checks_run, checks_failed, old_kept, new_kept);
    return checks_failed != 0;
}
