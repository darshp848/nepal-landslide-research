/* Geophone channel: samples in, once-a-second decision about shaking out. */
#ifndef SN_SEIS_H
#define SN_SEIS_H

#include <stdbool.h>
#include <stdint.h>

#include "sn_ads1220.h"
#include "sn_fx.h"

#define SN_SUBFRAMES 7 /* 25 samples, 1/7 s each */
#define SN_SUBFRAME_SAMPLES (SN_ADC_SPS / SN_SUBFRAMES)

typedef struct {
    uint32_t floor_nm;      /* never trigger below this 1 s RMS, nm/s */
    uint32_t ratio_x10;     /* trigger at this many tenths of the background */
    uint32_t strong_nm;     /* fixed strong level, 1 s RMS, nm/s */
    uint8_t busy_subframes; /* how many of the 7 subframes must be loud: rejects footsteps */
    uint8_t sustain_need, sustain_window; /* seconds loud out of seconds looked at, window <= 32 */
    uint8_t strong_need, strong_window;
    uint16_t long_s;        /* this long above threshold counts as LONG */
    uint16_t learn_s;       /* background learning time after a restart */
} sn_seis_cfg_t;

typedef struct {
    const sn_seis_cfg_t *cfg;
    sn_biquad_t hp, lp;
    uint64_t frame_sum, sub_sum;
    uint64_t sub_ms[SN_SUBFRAMES];
    uint32_t frame_peak;
    uint16_t n;              /* sample in frame */
    uint32_t over_bits, strong_bits;
    uint32_t frames, over_run, quiet_run;
    uint32_t bg_q8;          /* background RMS, nm/s times 256 */
    int32_t last_code;
    uint32_t same_codes;
    bool frame_clipped;

    /* results of the last whole second */
    uint32_t rms_nm, peak_nm, threshold_nm;
    uint8_t busy;
    bool clipped;
    bool active;             /* loud in 3 of the last 5 s: wakes the radar */
    bool sustained, strong, long_run, learning;
    uint32_t onset_age_s;    /* seconds since this episode began; valid if active or sustained */
} sn_seis_t;

void sn_seis_init(sn_seis_t *s, const sn_seis_cfg_t *cfg);
/* Feed one converter code. True once a second, when the results are fresh. */
bool sn_seis_push(sn_seis_t *s, int32_t code);
uint32_t sn_seis_background_nm(const sn_seis_t *s);
/* Forget the current episode, for example after a coil test. Keeps the background. */
void sn_seis_restart_episode(sn_seis_t *s);

#endif
