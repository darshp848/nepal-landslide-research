/* Integer maths. The STM32WLE5 has no floating point unit, so the core uses none. */
#ifndef SN_FX_H
#define SN_FX_H

#include <stdint.h>

#define SN_Q 29 /* biquad coefficients are Q2.29 */

typedef struct {
    int32_t b0, b1, b2, a1, a2;
} sn_biquad_coef_t;

typedef struct {
    int32_t x1, x2, y1, y2;
} sn_biquad_t;

int32_t sn_biquad_step(const sn_biquad_coef_t *c, sn_biquad_t *s, int32_t x);
uint32_t sn_isqrt64(uint64_t v);
int32_t sn_clamp32(int64_t v, int32_t lo, int32_t hi);
unsigned sn_popcount32(uint32_t v);

#endif
