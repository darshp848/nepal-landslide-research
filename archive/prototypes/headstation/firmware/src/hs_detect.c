#include "hs_detect.h"

#include <string.h>

static const sn_biquad_coef_t HP = HS_HP_COEF;
static const sn_biquad_coef_t LP = HS_LP_COEF;

#define DAY_MAGIC 0x48534431u /* "HSD1" */

/* 2^(k/8) in Q16: lower edges of the bins inside one octave. */
static const uint32_t EDGE[8] = { 65536, 71468, 77936, 84990, 92682, 101070, 110218, 120194 };
/* 2^((k + 0.5)/8) in Q16: their middles. */
static const uint32_t MIDDLE[8] = { 68438, 74632, 81386, 88752, 96785, 105545, 115098, 125515 };

uint32_t hs_to_nm(uint32_t steps)
{
    return (uint32_t)(((uint64_t)steps * HS_NM_PER_STEP_Q20) >> 20);
}

static unsigned bin_of(uint32_t v)
{
    unsigned top = 0;
    while (top < 31u && (v >> (top + 1u)) != 0) {
        top++;
    }
    if (v == 0 || top < HS_BIN_LOG2_MIN) {
        return 0;
    }
    const uint32_t m = (uint32_t)(((uint64_t)v << 16) >> top);
    unsigned k = 7;
    while (m < EDGE[k]) {
        k--;
    }
    k += (top - HS_BIN_LOG2_MIN) * 8u;
    return k < HS_BINS ? k : HS_BINS - 1u;
}

static uint32_t bin_middle(unsigned k)
{
    return (uint32_t)(((uint64_t)MIDDLE[k % 8u] << (k / 8u + HS_BIN_LOG2_MIN)) >> 16);
}

static uint32_t checksum(const hs_day_t *d)
{
    uint32_t h = 2166136261u ^ d->day;
    h = (h ^ d->minutes) * 16777619u;
    for (unsigned i = 0; i < HS_BINS; i++) {
        h = (h ^ d->bin[i]) * 16777619u;
    }
    return h;
}

static hs_day_t *slot(hs_detect_t *d, uint32_t day)
{
    return &d->day[day % HS_DAY_SLOTS];
}

static void open_day(hs_detect_t *d, uint32_t day)
{
    hs_day_t *s = slot(d, day);
    memset(s, 0, sizeof *s);
    s->magic = DAY_MAGIC;
    s->day = day;
}

void hs_detect_init(hs_detect_t *d)
{
    memset(d, 0, sizeof *d);
    d->learning = true;
    open_day(d, 0);
}

void hs_detect_restart(hs_detect_t *d)
{
    memset(&d->hp, 0, sizeof d->hp);
    memset(&d->lp, 0, sizeof d->lp);
    d->sum = 0;
    d->n = 0;
    d->clip_now = false;
    d->running = false;
    d->loud_bits = 0;
    d->loud_enough = d->collapse = d->alarm = false;
}

const hs_day_t *hs_detect_yesterday(const hs_detect_t *d)
{
    return &d->day[(d->today + HS_DAY_SLOTS - 1u) % HS_DAY_SLOTS];
}

bool hs_detect_restore(hs_detect_t *d, const hs_day_t *day)
{
    if (day->magic != DAY_MAGIC || day->check != checksum(day) || day->minutes > HS_DAY_MINUTES) {
        return false;
    }
    hs_day_t *s = slot(d, day->day);
    if (s->minutes == 0 || day->day > s->day) {
        *s = *day;
    }
    if (day->day >= d->today) {
        d->today = day->day + 1u;
    }
    return true;
}

static void median_of_history(hs_detect_t *d)
{
    uint32_t total = hs_history_minutes(d), seen = 0;
    if (total == 0) {
        return;
    }
    for (unsigned k = 0; k < HS_BINS; k++) {
        for (unsigned i = 0; i < HS_DAY_SLOTS; i++) {
            seen += d->day[i].bin[k];
        }
        if (seen * 2u >= total) {
            d->background = bin_middle(k);
            return;
        }
    }
}

void hs_detect_restored(hs_detect_t *d)
{
    for (unsigned i = 0; i < HS_DAY_SLOTS; i++) { /* too old to count */
        if (d->day[i].day + HS_BG_DAYS < d->today) {
            memset(&d->day[i], 0, sizeof d->day[i]);
        }
    }
    open_day(d, d->today);
    median_of_history(d);
    d->history = hs_history_minutes(d);
}

uint32_t hs_history_minutes(const hs_detect_t *d)
{
    uint32_t total = 0;
    for (unsigned i = 0; i < HS_DAY_SLOTS; i++) {
        total += d->day[i].minutes;
    }
    return total;
}

static uint32_t median_of_recent(const hs_detect_t *d)
{
    uint32_t v[HS_RECENT_MIN];
    unsigned n = d->minutes < HS_RECENT_MIN ? (unsigned)d->minutes : HS_RECENT_MIN;
    for (unsigned i = 0; i < n; i++) {
        uint32_t x = d->recent[i];
        unsigned k = i;
        for (; k > 0 && v[k - 1u] > x; k--) {
            v[k] = v[k - 1u];
        }
        v[k] = x;
    }
    return n == 0 ? 0 : v[(n - 1u) / 2u];
}

static void end_of_minute(hs_detect_t *d)
{
    const uint32_t mean = (uint32_t)(d->minute_sum / 60u);
    d->minute_sum = 0;
    d->minute_n = 0;
    d->recent[d->minutes % HS_RECENT_MIN] = mean;
    d->minutes++;
    d->recent_mid = median_of_recent(d);

    hs_day_t *s = slot(d, d->today);
    s->bin[bin_of(mean)]++;
    s->minutes++;
    if (s->minutes >= HS_DAY_MINUTES) {
        s->check = checksum(s);
        d->today++;
        open_day(d, d->today); /* drops the oldest day */
        d->day_done = true;
    }
    median_of_history(d);
    d->history = hs_history_minutes(d);
}

static unsigned bits(uint64_t v, unsigned last)
{
    v &= ((uint64_t)1 << last) - 1u;
    return sn_popcount32((uint32_t)v) + sn_popcount32((uint32_t)(v >> 32));
}

static uint32_t at(const hs_detect_t *d, uint32_t t)
{
    return d->ring[t % HS_RING];
}

static bool times_x10(uint32_t a, uint32_t b, uint32_t factor_x10) /* a >= b * factor / 10 */
{
    return (uint64_t)a * 10u >= (uint64_t)b * factor_x10;
}

/* Did the loudness jump within two seconds? Two, because a wave can arrive in mid-second. */
static void look_for_jump(hs_detect_t *d, uint32_t t)
{
    const uint32_t r = at(d, t);
    uint32_t before = t >= 2u ? at(d, t - 2u) : r;
    before = before > d->background ? before : d->background;
    before = before > d->recent_mid ? before : d->recent_mid;
    if (r < d->limit) {
        return;
    }
    if (times_x10(r, before, HS_SHARP_X10) && (!d->sharp.set || r > d->sharp.r)) {
        d->sharp = (hs_jump_t){ t, r, true };
    }
    if (!times_x10(r, before, HS_WAVE_X10)) {
        return;
    }
    if (!d->first.set) {
        if (t - d->onset <= HS_WAVE1_S) {
            d->first = (hs_jump_t){ t, r, true };
        }
    } else if (t - d->first.t >= HS_WAVE2_MIN_S && t - d->first.t <= HS_WAVE2_MAX_S &&
               (!d->second.set || r > d->second.r)) {
        d->second = (hs_jump_t){ t, r, true };
    }
}

static void start_episode(hs_detect_t *d)
{
    d->running = true;
    d->limit = d->threshold;
    d->onset = d->t;
    for (uint32_t k = 1; k < HS_START_WINDOW; k++) {
        if ((d->loud_bits >> k) & 1u) {
            d->onset = d->t - k;
        }
    }
    d->quiet = 0;
    d->peak = 0;
    d->first.set = d->second.set = d->sharp.set = false;
    d->told = d->ever && d->t - d->last_alarm < HS_MERGE_S;
    for (uint32_t t = d->onset; t != d->t; t++) {
        d->peak = at(d, t) > d->peak ? at(d, t) : d->peak;
        look_for_jump(d, t);
    }
}

static void end_of_second(hs_detect_t *d)
{
    d->alarm = d->day_done = false;
    d->rms = sn_isqrt64(d->sum / HS_SPS);
    d->clipped = d->clip_now;
    d->ring[d->t % HS_RING] = d->rms;
    /* After a restart with stored history one minute is enough. */
    d->learning = d->history < HS_LEARN_MIN || d->minutes == 0;

    uint64_t limit = (uint64_t)d->background * HS_TIMES_BG_X10 / 10u;
    const uint64_t other = (uint64_t)d->recent_mid * HS_TIMES_RECENT_X10 / 10u;
    limit = limit > other ? limit : other;
    limit = limit > HS_FLOOR_STEPS ? limit : HS_FLOOR_STEPS;
    d->threshold = limit > 0xffffffffu ? 0xffffffffu : (uint32_t)limit;

    const bool loud = !d->learning && d->rms >= (d->running ? d->limit : d->threshold);
    d->loud_bits = (d->loud_bits << 1) | (loud ? 1u : 0u);
    d->loud_enough = d->quake_shaped = d->collapse = false;
    d->top_s = d->loud_s = 0;

    if (!d->running && loud && bits(d->loud_bits, HS_START_WINDOW) >= HS_START_LOUD) {
        start_episode(d);
    }
    if (d->running) {
        const uint32_t age = d->t - d->onset;
        d->peak = d->rms > d->peak ? d->rms : d->peak;
        look_for_jump(d, d->t);
        d->loud_s = bits(d->loud_bits, HS_LOUD_OF_S);
        for (uint32_t k = 0; k < HS_TOP_WINDOW_S && k <= age; k++) {
            d->top_s += times_x10(at(d, d->t - k), d->peak, HS_TOP_X10) ? 1u : 0u;
        }
        d->quake_shaped = (d->sharp.set && times_x10(d->sharp.r, d->peak, HS_JUMP_PART_X10)) ||
                          (d->first.set && d->second.set &&
                           times_x10(d->first.r, d->peak, HS_JUMP_PART_X10) &&
                           times_x10(d->second.r, d->peak, HS_JUMP_PART_X10));
        d->loud_enough = d->loud_s >= HS_LOUD_S;
        d->collapse = d->loud_enough && d->top_s >= HS_TOP_NEED_S &&
                      (!d->quake_shaped || d->top_s >= HS_OVERRIDE_TOP_S);
        if (d->collapse) {
            d->alarm = !d->told;
            d->told = d->ever = true;
            d->last_alarm = d->t;
        }
        d->quiet = loud ? 0 : d->quiet + 1u;
        if (d->quiet >= HS_END_QUIET_S || age >= HS_EPISODE_MAX_S) {
            d->running = false;
            d->loud_bits = 0;
        }
    }

    d->minute_sum += d->rms;
    if (++d->minute_n == 60u) {
        end_of_minute(d);
    }
    d->t++;
}

bool hs_detect_push(hs_detect_t *d, int32_t code)
{
    if (code >= 8388606 || code <= -8388607) {
        d->clip_now = true;
    }
    /* The filter keeps whole numbers. Sixteen times finer steps push its rounding noise, which a
     * 1 Hz high pass amplifies, below the noise of the converter. */
    const int32_t x = sn_clamp32((int64_t)code * (int32_t)HS_PRESCALE, -(1 << 27), 1 << 27);
    const int32_t y = sn_biquad_step(&LP, &d->lp, sn_biquad_step(&HP, &d->hp, x));
    d->sum += (uint64_t)((int64_t)y * y);
    if (++d->n < HS_SPS) {
        return false;
    }
    end_of_second(d);
    d->n = 0;
    d->sum = 0;
    d->clip_now = false;
    return true;
}
