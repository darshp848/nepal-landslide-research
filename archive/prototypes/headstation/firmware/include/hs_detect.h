/* One-station collapse detector. Converter codes in, one decision a second out. Integers only.
 * What each threshold means: docs/DETECTOR.md. The same rule in plain Python: ref/detector.py. */
#ifndef HS_DETECT_H
#define HS_DETECT_H

#include <stdbool.h>
#include <stdint.h>

#include "hs_settings.h"
#include "sn_fx.h"

/* Noise history: one histogram of one-minute loudness for each day, bins of 1/8 octave. */
#define HS_BINS 160
#define HS_BIN_LOG2_MIN 3
#define HS_DAY_SLOTS (HS_BG_DAYS + 1u) /* whole days and the one in progress */
#define HS_DAY_MINUTES 1440u
#define HS_RING 64

typedef struct {
    uint32_t magic, day, minutes, check;
    uint16_t bin[HS_BINS];
} hs_day_t;

typedef struct {
    uint32_t t, r; /* second of the jump, loudness then */
    bool set;
} hs_jump_t;

typedef struct {
    sn_biquad_t hp, lp;
    uint64_t sum;
    uint32_t n;
    bool clip_now;

    uint32_t t;               /* whole seconds so far */
    uint32_t ring[HS_RING];   /* loudness of the last 64 s */
    uint64_t loud_bits;

    uint64_t minute_sum;
    uint32_t minute_n, minutes; /* seconds in this minute; minutes since start */
    uint32_t recent[10];      /* newest minutes */
    hs_day_t day[HS_DAY_SLOTS];
    uint32_t today;           /* number of the day in progress */
    uint32_t history;         /* minutes of noise history, stored days included */

    bool running;
    uint32_t onset, quiet, peak, limit;
    hs_jump_t first, second, sharp;
    bool told;                /* this episode has had its alarm, or belongs to an earlier one */
    bool ever;
    uint32_t last_alarm;

    /* results, fresh after hs_detect_push returned true */
    uint32_t rms;             /* internal steps; see hs_to_nm */
    uint32_t background, recent_mid, threshold;
    bool learning, clipped;
    bool loud_enough;         /* loud for long enough, whatever its shape */
    bool quake_shaped;
    bool collapse;            /* the rule is met now */
    bool alarm;               /* true for one second: a new alarm */
    bool day_done;            /* a day of noise history is complete: store hs_detect_yesterday() */
    uint32_t top_s, loud_s;
} hs_detect_t;

void hs_detect_init(hs_detect_t *d);
bool hs_detect_push(hs_detect_t *d, int32_t code); /* true once a second */
uint32_t hs_to_nm(uint32_t steps);
/* Drop the running episode and the filters' memory, after a coil test or a converter restart. */
void hs_detect_restart(hs_detect_t *d);
const hs_day_t *hs_detect_yesterday(const hs_detect_t *d);
/* After a restart: hand back every stored day, in any order; then call _restored once. */
bool hs_detect_restore(hs_detect_t *d, const hs_day_t *day);
void hs_detect_restored(hs_detect_t *d);
uint32_t hs_history_minutes(const hs_detect_t *d);

#endif
