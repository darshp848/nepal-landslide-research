/* One sensor unit: ties the parts together.
 *
 * The port calls:
 *   sn_node_on_sample      when the converter signals new data (175 times a second)
 *   sn_node_on_radar_byte  for each byte from the radar UART
 *   sn_node_on_rx          for each radio frame
 *   sn_node_poll           at least 40 times a second
 */
#ifndef SN_NODE_H
#define SN_NODE_H

#include <stdbool.h>
#include <stdint.h>

#include "sn_hal.h"
#include "sn_level.h"
#include "sn_link.h"
#include "sn_msg.h"
#include "sn_radar.h"
#include "sn_rec.h"
#include "sn_seis.h"
#include "sn_vote.h"

#define SN_FW_MAJOR 0
#define SN_FW_MINOR 1

typedef struct {
    uint8_t net, unit;
    uint8_t key[16];
    uint8_t hops;                 /* how many times others may repeat our frames */
    sn_radar_kind_t radar;
    sn_seis_cfg_t seis;
    sn_level_cfg_t level;
    sn_vote_cfg_t vote;
    uint32_t radar_settle_ms;     /* after power-on, before a reading is believed */
    uint32_t radar_idle_ms;       /* time between level readings when all is quiet */
    uint32_t radar_idle_blind_ms; /* the same when the geophone is out of order */
    uint32_t health_ms, coil_test_ms;
    uint32_t background_max_nm;   /* a steady background above this is a bad cable, not a river */
    uint32_t watch_ms, watch_auto_ms; /* how long to watch: on command, and after any vote */
    uint32_t watch_alive_ms;      /* time between signs of life meanwhile */
    uint16_t batt_low_mv;
    uint16_t batt_off_mv, batt_on_mv; /* switch off below, start again above */
    uint16_t coil_ohm, ring_dmv;  /* expected results of the coil test */
} sn_cfg_t;

typedef enum { SN_COIL_IDLE = 0, SN_COIL_ZERO, SN_COIL_ON, SN_COIL_RING } sn_coil_step_t;

typedef struct {
    const sn_hal_t *hal;
    sn_cfg_t cfg;
    sn_seis_t seis;
    sn_level_t level;
    sn_radar_parser_t parser;
    sn_net_t net;
    sn_link_t link;
    sn_rec_t rec;

    uint32_t now, tick_ms, boot_ms;
    uint8_t faults, told_faults;

    /* converter supervision */
    uint32_t samples, tick_samples, adc_retry_ms, noisy_s;

    /* coil test */
    sn_coil_step_t coil;
    uint16_t coil_n;
    int64_t coil_sum;
    int32_t coil_zero, coil_on, coil_lo, coil_hi;
    uint32_t coil_due_ms;
    uint16_t coil_ohm, ring_dmv;
    bool test_wanted;             /* report the next coil test over the radio */

    /* radar */
    bool radar_on;
    uint32_t radar_on_ms, radar_due_ms, radar_ask_ms, radar_bytes;
    int32_t reading[9];
    uint8_t n_readings, idle_misses, same_run;
    int32_t last_idle_mm;

    /* alert mode: radar and receiver stay on */
    bool fast;
    uint32_t fast_until_ms;
    /* watch mode: receiver stays on and signs of life come often */
    bool watch;
    uint32_t watch_until_ms;
    sn_rx_mode_t rx_mode;

    /* battery */
    uint8_t batt_empty_s, goodbyes;
    uint16_t batt_full_s;
    bool off;                     /* asleep until the battery has recovered */

    /* own episode */
    uint8_t evidence;
    uint8_t test_left;           /* copies of the self test result still to send */
    uint32_t test_due_ms;
    uint32_t shake_ms; /* when the present shaking episode began */
    uint32_t onset_ms, episode_ms, vote_due_ms;
    uint8_t votes_sent, clear_left;
    bool level_before_shake;

    sn_state_t told_state;
    sn_reason_t told_reason;
    uint32_t state_due_ms, state_since_ms;
    uint32_t health_due_ms;
} sn_node_t;

void sn_cfg_default(sn_cfg_t *cfg, uint8_t unit);
void sn_node_init(sn_node_t *n, const sn_hal_t *hal, const sn_cfg_t *cfg);
void sn_node_on_sample(sn_node_t *n);
void sn_node_on_radar_byte(sn_node_t *n, uint8_t byte);
void sn_node_on_rx(sn_node_t *n, const uint8_t *buf, int len);
void sn_node_poll(sn_node_t *n);

#endif
