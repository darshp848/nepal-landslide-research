/* HMAC-SHA256 (RFC 2104, FIPS 180-4). Signs the lines the gateway writes. */
#ifndef SN_SHA256_H
#define SN_SHA256_H

#include <stddef.h>
#include <stdint.h>

void sn_hmac_sha256(const uint8_t *key, size_t key_len, const uint8_t *data, size_t len, uint8_t out[32]);

#endif
