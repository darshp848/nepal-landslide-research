/* Surface level from radar distances: slow baseline, fast rise, lost echo. */
#ifndef SN_LEVEL_H
#define SN_LEVEL_H

#include <stdbool.h>
#include <stdint.h>

typedef struct {
    int32_t min_mm, max_mm;     /* believable distances */
    int32_t rise_mm;            /* rise above the baseline that counts */
    uint8_t rise_confirm;       /* readings in a row needed */
    uint8_t lost_confirm;       /* missing readings in a row needed */
    uint32_t baseline_um_per_s; /* how fast the baseline may follow a natural change */
} sn_level_cfg_t;

typedef struct {
    const sn_level_cfg_t *cfg;
    bool has_baseline;
    int64_t baseline_um;        /* distance */
    uint32_t last_ms;
    uint32_t last_valid_ms;
    uint8_t rise_run, lost_run;

    int32_t distance_mm;        /* last valid; -1 none yet */
    int32_t rise_now_mm;        /* positive: surface is closer than the baseline */
    bool valid;                 /* last reading was good */
    bool high;                  /* last reading is above the rise limit */
    bool rise;                  /* confirmed */
    bool lost;                  /* echo gone for lost_confirm readings */
    uint32_t rise_ms;           /* first reading above the limit in this rise */
    bool rise_sharp;            /* the reading before it was at most 5 s earlier, so rise_ms is exact */
} sn_level_t;

void sn_level_init(sn_level_t *l, const sn_level_cfg_t *cfg);
/* One reading: distance in mm, or a negative number if the radar gave none. */
void sn_level_update(sn_level_t *l, uint32_t now_ms, int32_t mm);
/* Median of n values, n <= 9, or -1 if n is 0. */
int32_t sn_median(const int32_t *v, int n);

#endif
