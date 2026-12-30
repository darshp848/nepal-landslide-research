/* How many instructions does one geophone sample cost? Runs on the emulated Cortex-M4 with
 * -icount shift=0, where one instruction takes one nanosecond of emulated time, and reads the
 * 25 MHz SysTick counter. Instructions are not cycles: allow about 1.5 cycles for each. */
#include <stdio.h>

#include "sn_node.h"
#include "sn_rec.h"

#define SYST_CSR (*(volatile uint32_t *)0xE000E010u)
#define SYST_RVR (*(volatile uint32_t *)0xE000E014u)
#define SYST_CVR (*(volatile uint32_t *)0xE000E018u)

static bool flash(void *c, uint32_t page, const uint8_t *d)
{
    (void)c;
    (void)page;
    (void)d;
    return true;
}

int main(void)
{
    static sn_seis_t s;
    static sn_rec_t r;
    static sn_cfg_t c;
    const sn_hal_t h = { .flash_write_page = flash, .flash_pages = 100 };
    const int n = 17500; /* 100 s */
    uint32_t x = 1;
    uint64_t ticks = 0;
    sn_cfg_default(&c, 1);
    sn_seis_init(&s, &c.seis);
    sn_rec_init(&r, &h, 1, 1);
    SYST_RVR = 0xFFFFFFu;
    SYST_CVR = 0;
    SYST_CSR = 5;
    for (int i = 0; i < n; i++) {
        x = x * 1664525u + 1013904223u;
        const int32_t code = (int32_t)(x >> 18) - 8192;
        const uint32_t a = SYST_CVR;
        (void)sn_seis_push(&s, code);
        sn_rec_push(&r, code, 0);
        ticks += (a - SYST_CVR) & 0xFFFFFFu;
    }
    printf("one sample: %lu instructions on average\n", (unsigned long)(ticks * 40u / (unsigned)n));
    return 0;
}
