#include "sn_fx.h"

int32_t sn_biquad_step(const sn_biquad_coef_t *c, sn_biquad_t *s, int32_t x)
{
    int64_t acc = (int64_t)c->b0 * x + (int64_t)c->b1 * s->x1 + (int64_t)c->b2 * s->x2
                - (int64_t)c->a1 * s->y1 - (int64_t)c->a2 * s->y2;
    /* Divide instead of shifting: shifting a negative value is implementation defined. */
    int32_t y = sn_clamp32(acc / ((int64_t)1 << SN_Q), -(1 << 27), 1 << 27);
    s->x2 = s->x1;
    s->x1 = x;
    s->y2 = s->y1;
    s->y1 = y;
    return y;
}

uint32_t sn_isqrt64(uint64_t v)
{
    uint64_t r = 0, bit = (uint64_t)1 << 62;
    while (bit > v) {
        bit >>= 2;
    }
    while (bit != 0) {
        if (v >= r + bit) {
            v -= r + bit;
            r = (r >> 1) + bit;
        } else {
            r >>= 1;
        }
        bit >>= 2;
    }
    return (uint32_t)r;
}

int32_t sn_clamp32(int64_t v, int32_t lo, int32_t hi)
{
    if (v < lo) {
        return lo;
    }
    return v > hi ? hi : (int32_t)v;
}

unsigned sn_popcount32(uint32_t v)
{
    unsigned n = 0;
    for (; v != 0; v &= v - 1u) {
        n++;
    }
    return n;
}
