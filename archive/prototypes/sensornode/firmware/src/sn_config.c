/* Default settings. Every number here has a reason in docs/DECISIONS.md. */
#include <string.h>

#include "sn_node.h"

void sn_cfg_default(sn_cfg_t *c, uint8_t unit)
{
    memset(c, 0, sizeof *c);
    c->net = 1;
    c->unit = unit;
    /* A public example key. Every real group needs its own random key. */
    memcpy(c->key, "EXAMPLE-KEY-0000", 16);
    c->hops = 2;
    c->radar = SN_RADAR_LD2413;

    c->seis = (sn_seis_cfg_t){
        .floor_nm = 20000,    /* 20 um/s: above footsteps and wind bursts */
        .ratio_x10 = 40,      /* 4 times the background (12 dB) */
        .strong_nm = 1000000, /* 1 mm/s RMS: more than the worst truck 5 m away */
        .busy_subframes = 6,
        .sustain_need = 18, .sustain_window = 20,
        .strong_need = 5, .strong_window = 6,
        .long_s = 180,
        .learn_s = 60,
    };
    c->level = (sn_level_cfg_t){
        .min_mm = 300, .max_mm = 10500,
        .rise_mm = 500,
        .rise_confirm = 3, .lost_confirm = 5,
        .baseline_um_per_s = 800, /* 2.9 m/h: ordinary river floods are slower */
    };
    c->vote = (sn_vote_cfg_t){
        .n_units = 3,
        .pos_m = { 0, 1000, 2000 },
        .v_max_mps = 60,
        .common_min_ms = 3000,
        .hold_ms = 90000, .hold_big_ms = 300000, .big_dums = 30000,
        .lost_dums = 2500, /* 250 um/s: louder than the worst truck at 20 m */
        .latch_ms = 600000,
        .alive_ms = 35u * 60000u, /* three missed signs of life */
        .alarm_hold_ms = 30u * 60000u,
    };
    c->radar_settle_ms = 3000; /* LD2413 manual, 9.4: 2.4 s to reach 90 % of a new distance */
    c->radar_idle_ms = 60000;
    c->radar_idle_blind_ms = 10000;
    c->health_ms = 10u * 60000u;
    c->background_max_nm = 60000; /* rivers at the bank: 3 to 10 um/s */
    c->watch_ms = 60u * 60000u;
    c->watch_auto_ms = 20u * 60000u; /* the receiver costs 5 mA */
    c->watch_alive_ms = 30000;
    c->coil_test_ms = 6u * 3600000u;
    c->batt_low_mv = 3200;
    c->batt_off_mv = 3100; /* the charger BQ25185 cuts the battery off at 3.0 V: say goodbye before */
    c->batt_on_mv = 3250;
    c->coil_ohm = 273; /* 375 ohm coil in parallel with 1 kohm */
    c->ring_dmv = 146; /* 14.6 mV: hardware/calc/signal_noise.py */
}
