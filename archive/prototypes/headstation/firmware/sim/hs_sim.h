/* A head station's surroundings on a PC: converter with geophone, radio channel, battery, memory. */
#ifndef HS_SIM_H
#define HS_SIM_H

#include "hs_node.h"

#define SIM_FRAMES 64

typedef struct {
    uint8_t b[SN_FRAME_LEN];
    uint64_t start_ms, end_ms;
    bool wake;
} sim_frame_t;

typedef struct {
    uint64_t ms;              /* true time; the unit sees ms + clock_offset, 32 bits */
    uint32_t clock_offset;
    int32_t code;             /* what the geophone gives now */
    bool adc_dead, coil_open, mass_stuck;
    bool idac;
    uint64_t idac_ms;
    uint16_t battery_mv;
    int8_t temp_c;
    double busy_share;        /* share of the time that others talk */
    uint64_t busy_from, busy_to;
    uint32_t rng;
    uint64_t tx_end;
    sim_frame_t frame[SIM_FRAMES];
    uint32_t frames;          /* sent since the start */
    sn_rx_mode_t rx;
    bool siren;
    uint8_t nvm[64];
    bool nvm_set;
    hs_day_t day[HS_DAY_SLOTS];
    bool day_set[HS_DAY_SLOTS];
    uint32_t pages, kicks;
    sn_hal_t hal;
    hs_store_t store;
} sim_t;

void sim_init(sim_t *s, uint32_t seed);
double sim_uniform(sim_t *s);
double sim_normal(sim_t *s);

#endif
