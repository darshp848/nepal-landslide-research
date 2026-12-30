/* Waveform recorder: keeps about 22 s in RAM and writes to flash around each event. */
#ifndef SN_REC_H
#define SN_REC_H

#include <stdbool.h>
#include <stdint.h>

#include "sn_hal.h"

#define SN_REC_SAMPLES 120
#define SN_REC_PAGES 32
#define SN_REC_MAGIC 0x5253u /* bytes 53 52, "SR" */

typedef struct {
    uint16_t magic;
    uint8_t unit, shift;   /* sample = value << shift, in converter codes */
    uint16_t boot;
    uint16_t event;        /* counts recordings since the restart */
    uint32_t ms;           /* unit clock at the first sample */
    uint32_t index;        /* page number in this recording */
    int16_t v[SN_REC_SAMPLES];
} sn_rec_page_t;

typedef struct {
    const sn_hal_t *hal;
    sn_rec_page_t ring[SN_REC_PAGES];
    int32_t raw[SN_REC_SAMPLES];
    uint32_t raw_ms;
    uint16_t n;
    uint16_t head, count;  /* finished pages in the ring */
    uint32_t next_page;    /* where the next flash page goes */
    bool on, failed;
    uint32_t left;         /* pages left in this recording */
    uint8_t unit;
    uint16_t boot, event;
    uint32_t index;
} sn_rec_t;

void sn_rec_init(sn_rec_t *r, const sn_hal_t *hal, uint8_t unit, uint16_t boot);
void sn_rec_push(sn_rec_t *r, int32_t code, uint32_t now_ms);
/* Start a recording, or keep the present one going for at least this long. */
void sn_rec_trigger(sn_rec_t *r, uint32_t seconds);

#endif
