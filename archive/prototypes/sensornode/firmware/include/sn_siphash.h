/* SipHash-2-4 (Aumasson and Bernstein, 2012), 64-bit output. */
#ifndef SN_SIPHASH_H
#define SN_SIPHASH_H

#include <stddef.h>
#include <stdint.h>

uint64_t sn_siphash24(const uint8_t key[16], const uint8_t *in, size_t len);

#endif
