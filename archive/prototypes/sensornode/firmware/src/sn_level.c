#include "sn_level.h"

#include <string.h>

void sn_level_init(sn_level_t *l, const sn_level_cfg_t *cfg)
{
    memset(l, 0, sizeof *l);
    l->cfg = cfg;
    l->distance_mm = -1;
}

/* A drowned radar: the rise stands, but not for ever. As long as alarm_hold_ms in sn_config.c. */
#define RISE_STANDS_MS (30u * 60000u)

static uint8_t bump(uint8_t v)
{
    return v < 255 ? (uint8_t)(v + 1) : v;
}

void sn_level_update(sn_level_t *l, uint32_t now_ms, int32_t mm)
{
    const sn_level_cfg_t *c = l->cfg;
    l->valid = mm >= c->min_mm && mm <= c->max_mm;
    if (!l->valid) {
        l->lost_run = bump(l->lost_run);
        l->lost = l->lost_run >= c->lost_confirm;
        if (l->rise && now_ms - l->last_valid_ms > RISE_STANDS_MS) {
            l->high = l->rise = false; /* or an unrelated rise at another unit, hours later, would make an alarm */
            l->rise_run = 0;
        }
        return; /* until then a missing reading neither confirms nor clears a rise */
    }
    l->lost_run = 0;
    l->lost = false;
    l->distance_mm = mm;
    int64_t um = (int64_t)mm * 1000;
    if (!l->has_baseline) {
        l->has_baseline = true;
        l->baseline_um = um;
    } else {
        int64_t room = (int64_t)(now_ms - l->last_ms) * c->baseline_um_per_s / 1000;
        int64_t diff = um - l->baseline_um;
        l->baseline_um += diff > room ? room : diff < -room ? -room : diff;
    }
    const uint32_t gap_ms = now_ms - l->last_valid_ms;
    l->last_ms = l->last_valid_ms = now_ms;
    l->rise_now_mm = (int32_t)((l->baseline_um - um) / 1000);
    l->high = l->rise_now_mm >= c->rise_mm;
    if (l->high && l->rise_run == 0) {
        l->rise_ms = now_ms;
        l->rise_sharp = gap_ms <= 5000u;
    }
    l->rise_run = l->high ? bump(l->rise_run) : 0;
    l->rise = l->rise_run >= c->rise_confirm;
}

int32_t sn_median(const int32_t *v, int n)
{
    int32_t s[9] = { 0 };
    if (n <= 0) {
        return -1;
    }
    if (n > 9) {
        n = 9;
    }
    for (int i = 0; i < n; i++) {
        int j = i;
        for (; j > 0 && s[j - 1] > v[i]; j--) {
            s[j] = s[j - 1];
        }
        s[j] = v[i];
    }
    return s[n / 2];
}
