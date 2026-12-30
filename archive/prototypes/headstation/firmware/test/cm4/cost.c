/* Instructions for one sample on the emulated Cortex-M4: -icount shift=0 makes one instruction take
 * one nanosecond, read with the 25 MHz SysTick. Instructions are not cycles: allow 1.5 for each.
 * Also runs a made-up collapse and prints when the alarm came, to compare with the PC. */
#include <stdio.h>

#include "hs_detect.h"

#define SYST_CSR (*(volatile uint32_t *)0xE000E010u)
#define SYST_RVR (*(volatile uint32_t *)0xE000E014u)
#define SYST_CVR (*(volatile uint32_t *)0xE000E018u)

int main(void)
{
    static hs_detect_t d;
    uint32_t x = 1, most = 0;
    uint64_t ticks = 0;
    const uint32_t seconds = 900;
    hs_detect_init(&d);
#ifdef __arm__
    SYST_RVR = 0xFFFFFFu;
    SYST_CVR = 0;
    SYST_CSR = 5;
#endif
    for (uint32_t s = 0; s < seconds; s++) {
        /* quiet, then doubling every second for 10 s from second 700, then steady for 60 s */
        const uint32_t up = s < 700 ? 0 : s < 710 ? s - 700 : s < 770 ? 10 : 0;
        for (int i = 0; i < 175; i++) {
            x = x * 1664525u + 1013904223u;
            const int32_t code = ((int32_t)(x >> 22) - 512) * (1 << up);
#ifdef __arm__
            const uint32_t a = SYST_CVR;
#endif
            const bool fresh = hs_detect_push(&d, code);
#ifdef __arm__
            const uint32_t t = (a - SYST_CVR) & 0xFFFFFFu;
            ticks += t;
            most = t > most ? t : most;
#endif
            if (fresh && d.alarm) {
                printf("alarm at second %lu, onset %lu, peak %lu, background %lu\n", (unsigned long)(d.t - 1u),
                       (unsigned long)d.onset, (unsigned long)d.peak, (unsigned long)d.background);
            }
        }
    }
    if (ticks != 0) {
        printf("cost: %lu instructions a sample on average, %lu at most (end of a minute)\n",
               (unsigned long)(ticks * 40u / (seconds * 175u)), (unsigned long)(most * 40u));
    }
    return 0;
}
