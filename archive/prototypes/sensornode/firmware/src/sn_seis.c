#include "sn_seis.h"

#include <string.h>

/* 2nd order Butterworth, 5 Hz high pass and 40 Hz low pass at 175 samples/s, Q2.29.
 * Regenerate with hardware/calc/filters.py. */
static const sn_biquad_coef_t HP5 = { 472854949, -945709899, 472854949, -938049371, 416499514 };
static const sn_biquad_coef_t LP40 = { 136650492, 273300983, 136650492, -84748194, 94479248 };

/* One code is 2.048 V / 8 / 2^23 = 30.52 nV. The SM-24 gives 28.8 V/(m/s), times
 * 1000/(1000 + 375) because of the 1 kohm damping resistor: 20.95 V/(m/s).
 * So one code is 1.457 nm/s. */
#define NM_PER_CODE_Q16 95486u

/* The background follows the median: one small step up or down each second.
 * 1/1024 per second doubles in about 12 min; while loud it is 8 times slower. */
#define BG_STEP_SHIFT 10
#define BG_STEP_LOUD_SHIFT 13
#define BG_LEARN_SHIFT 4

static uint32_t to_nm(uint32_t code)
{
    return (uint32_t)(((uint64_t)code * NM_PER_CODE_Q16) >> 16);
}

void sn_seis_init(sn_seis_t *s, const sn_seis_cfg_t *cfg)
{
    memset(s, 0, sizeof *s);
    s->cfg = cfg;
    s->learning = true;
}

uint32_t sn_seis_background_nm(const sn_seis_t *s)
{
    return s->bg_q8 >> 8;
}

void sn_seis_restart_episode(sn_seis_t *s)
{
    s->over_bits = s->strong_bits = 0;
    s->over_run = s->onset_age_s = 0;
    s->active = s->sustained = s->strong = s->long_run = false;
}

static uint32_t low_bits(unsigned n)
{
    return n >= 32 ? 0xffffffffu : ((uint32_t)1 << n) - 1u;
}

static void background_update(sn_seis_t *s, bool loud)
{
    if (s->frames == 1) {
        s->bg_q8 = s->rms_nm << 8;
        return;
    }
    unsigned shift = s->learning ? BG_LEARN_SHIFT : loud ? BG_STEP_LOUD_SHIFT : BG_STEP_SHIFT;
    uint32_t step = (s->bg_q8 >> shift) + 1u;
    if ((s->rms_nm << 8) > s->bg_q8) {
        s->bg_q8 += step;
    } else if (s->bg_q8 > step) {
        s->bg_q8 -= step;
    }
}

static void end_of_second(sn_seis_t *s)
{
    const sn_seis_cfg_t *c = s->cfg;
    s->frames++;
    s->rms_nm = to_nm(sn_isqrt64(s->frame_sum / SN_ADC_SPS));
    s->peak_nm = to_nm(s->frame_peak);
    s->clipped = s->frame_clipped;
    s->learning = s->frames <= c->learn_s;

    uint64_t rel = (uint64_t)sn_seis_background_nm(s) * c->ratio_x10 / 10u;
    s->threshold_nm = rel > c->floor_nm ? (uint32_t)rel : c->floor_nm;

    /* A subframe is loud if its own RMS is over half the threshold. */
    uint32_t half = s->threshold_nm / 2u;
    s->busy = 0;
    for (int i = 0; i < SN_SUBFRAMES; i++) {
        if (to_nm(sn_isqrt64(s->sub_ms[i] / SN_SUBFRAME_SAMPLES)) >= half) {
            s->busy++;
        }
    }
    bool steady = s->busy >= c->busy_subframes;
    bool over = steady && s->rms_nm >= s->threshold_nm && !s->learning;
    bool strong = steady && s->rms_nm >= c->strong_nm;
    background_update(s, over || strong);

    s->over_bits = (s->over_bits << 1) | (over ? 1u : 0u);
    s->strong_bits = (s->strong_bits << 1) | (strong ? 1u : 0u);
    s->quiet_run = (over || strong) ? 0 : s->quiet_run + 1;

    bool was_running = s->over_run > 0;
    if (over || strong) {
        s->over_run++;
    }
    if (s->quiet_run >= 30) { /* half a minute of quiet ends the episode */
        s->over_run = 0;
    }
    s->onset_age_s = was_running ? s->onset_age_s + 1 : 0;

    s->active = sn_popcount32(s->over_bits & low_bits(5)) >= 3 ||
                sn_popcount32(s->strong_bits & low_bits(5)) >= 3;
    s->sustained = sn_popcount32(s->over_bits & low_bits(c->sustain_window)) >= c->sustain_need;
    s->strong = sn_popcount32(s->strong_bits & low_bits(c->strong_window)) >= c->strong_need;
    s->long_run = s->sustained && s->over_run >= c->long_s;
}

bool sn_seis_push(sn_seis_t *s, int32_t code)
{
    /* A live converter with a geophone never repeats a 24-bit code many times. */
    s->same_codes = code == s->last_code ? s->same_codes + 1 : 0;
    s->last_code = code;
    if (code >= SN_ADC_FS_CODE - 1 || code <= -SN_ADC_FS_CODE) {
        s->frame_clipped = true;
    }

    int32_t y = sn_biquad_step(&LP40, &s->lp, sn_biquad_step(&HP5, &s->hp, code));
    uint32_t mag = (uint32_t)(y < 0 ? -y : y);
    if (mag > s->frame_peak) {
        s->frame_peak = mag;
    }
    s->sub_sum += (uint64_t)mag * mag;
    s->n++;
    if (s->n % SN_SUBFRAME_SAMPLES == 0) {
        s->sub_ms[s->n / SN_SUBFRAME_SAMPLES - 1] = s->sub_sum;
        s->frame_sum += s->sub_sum;
        s->sub_sum = 0;
    }
    if (s->n < SN_ADC_SPS) {
        return false;
    }
    end_of_second(s);
    s->n = 0;
    s->frame_sum = 0;
    s->frame_peak = 0;
    s->frame_clipped = false;
    return true;
}
