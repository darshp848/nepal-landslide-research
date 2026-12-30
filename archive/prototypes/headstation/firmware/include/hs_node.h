/* The head station: detector, radio, signs of life, self test, second station, battery.
 *
 * It stands on the river unit's hardware layer (sensornode/firmware/include/sn_hal.h) and uses its
 * converter, radio, message, recorder and arithmetic functions unchanged. The port calls
 *   hs_node_on_sample   when the converter signals new data (about 173 times a second)
 *   hs_node_on_rx       for each radio frame
 *   hs_node_poll        at least 40 times a second
 */
#ifndef HS_NODE_H
#define HS_NODE_H

#include "hs_detect.h"
#include "sn_ads1220.h"
#include "sn_hal.h"
#include "sn_link.h"
#include "sn_rec.h"

/* The one evidence bit that version 1 of the radio message leaves free: "the head station's collapse
 * rule is met". Old readers skip it and still see "shaking". */
#define HS_E_COLLAPSE 0x20u

#define HS_FW_MAJOR 0u
#define HS_FW_MINOR 1u

/* Store for the noise history, not in sn_hal.h: one record per day, HS_DAY_SLOTS places. May be NULL. */
typedef struct {
    void *ctx;
    bool (*read)(void *ctx, unsigned slot, void *buf, size_t n);
    bool (*write)(void *ctx, unsigned slot, const void *buf, size_t n);
} hs_store_t;

typedef struct {
    uint8_t net, unit, partner; /* ids 7 and 8 are free in a group of three river units; partner 0: none */
    uint8_t key[16];
    bool listen_only;           /* trial: votes and states carry the drill flag, the siren stays off */
} hs_cfg_t;

typedef enum { HS_COIL_IDLE = 0, HS_COIL_ZERO, HS_COIL_ON, HS_COIL_RING } hs_coil_t;

typedef struct {
    bool heard, fit, collapse, loud; /* fit: its geophone works and it knows its usual noise */
    uint32_t heard_ms, onset_ms, said_ms;
} hs_partner_t;

typedef struct {
    const sn_hal_t *hal;
    const hs_store_t *store;
    hs_cfg_t cfg;
    hs_detect_t det;
    sn_link_t link;
    sn_rec_t rec;

    uint32_t now, tick_ms, health_due_ms, uptime_s;
    uint8_t faults, told_faults;
    uint32_t samples, tick_samples, adc_retry_ms, same_codes;
    int32_t last_code;

    hs_coil_t coil;
    uint32_t coil_n, coil_due_ms;
    int64_t coil_sum;
    int32_t coil_zero, coil_on, coil_swing, coil_lo, coil_hi;
    uint8_t coil_bad;          /* failed tests in a row */
    uint16_t coil_ohm, ring_dmv;
    bool test_wanted;
    uint8_t test_left;
    uint32_t test_due_ms;

    /* own episode */
    bool voting;               /* a collapse vote is out and is being repeated */
    bool loud;                 /* loud for long enough within the last remember time */
    uint32_t loud_ms, loud_onset_ms;
    bool reported;             /* the episode that began at reported_t has been voted on or cancelled */
    uint32_t reported_t;
    uint32_t onset_ms, voted_ms, vote_due_ms, met_ms;
    uint8_t votes_sent, clear_left;
    bool answer_due;           /* the partner reported a collapse and we were shaken too */
    uint32_t alarms, decided_ms;

    hs_partner_t partner;
    bool agreed, told_agreed;
    uint32_t state_due_ms;

    bool watch, fast;
    uint32_t watch_until_ms, fast_until_ms;
    sn_rx_mode_t rx_mode;

    uint32_t batt_empty_s, batt_full_s;
    uint8_t goodbyes;
    bool off;
} hs_node_t;

void hs_node_init(hs_node_t *n, const sn_hal_t *hal, const hs_store_t *store, const hs_cfg_t *cfg);
void hs_node_on_sample(hs_node_t *n);
void hs_node_on_rx(hs_node_t *n, const uint8_t *buf, int len);
void hs_node_poll(hs_node_t *n);

#endif
