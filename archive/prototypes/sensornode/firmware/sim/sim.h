/* A simulated river reach for running the real unit firmware on a PC.
 *
 * Three units and a gateway share one simulated radio channel. Each unit gets
 * a register-level ADS1220 model, a geophone with real mass and damping, and a
 * radar that sends the real byte protocol. Sources put ground motion and water
 * level into this world. Everything follows from one seed. */
#ifndef SIM_H
#define SIM_H

#include <stdbool.h>
#include <stdio.h>

#include "sn_gate.h"
#include "sn_node.h"

#define SIM_UNITS 3
#define SIM_GW SIM_UNITS /* radio index of the gateway */
#define SIM_FS 175
#define SIM_MAX_TRUCKS 24

typedef enum {
    GEO_GOOD = 0, GEO_OPEN, GEO_SHORT, GEO_JAMMED, GEO_NOISY_CABLE, ADC_FROZEN, ADC_SILENT
} sim_geo_fault_t;
typedef enum { RAD_GOOD = 0, RAD_SILENT, RAD_FROZEN, RAD_NO_ECHO } sim_radar_fault_t;

typedef struct {
    /* reach */
    double pos_m[SIM_UNITS];
    double offset_m[SIM_UNITS];  /* geophone to channel */
    double site_gain[SIM_UNITS]; /* local ground amplification */
    double river_ums;            /* background RMS at a unit, um/s */
    double water_m;              /* radar to water at the start */
    double minutes;

    /* debris flow or flood wave */
    bool flow;
    double flow_t0, flow_x0, flow_v, flow_len_m;
    double flow_ref_ums, flow_ref_m; /* RMS at this distance from a long flow */
    double flow_h_m, flow_rise_s;
    double decay_n, decay_m;     /* amplitude ~ r^-n * exp(-r / decay_m) */
    bool flow_upstream;          /* a shaking source that moves the wrong way and carries no water */
    double kill_h_m, kill_after_s; /* a front at least this high destroys the unit */

    /* road traffic */
    int n_trucks;
    double truck_t0[SIM_MAX_TRUCKS], truck_v[SIM_MAX_TRUCKS], truck_ref_ums; /* RMS at 10 m */
    double road_offset_m[SIM_UNITS];

    /* rain */
    bool rain;
    double rain_drop_ums, rain_drops_per_s, river_rise_m_per_h, river_noise_gain;

    /* animals */
    bool animals;
    double animal_t0, animal_t1, step_peak_ums, steps_per_s;
    double herd_v;               /* walks along the river from unit 1 (or, if negative, from the last);
                                    0: herds at all units at once */
    int animal_unit;             /* also walks under this unit's radar; -1 none */
    double animal_height_m;

    /* earthquake */
    bool quake;
    double quake_t0, quake_pgv_ums, quake_sp_s, quake_dur_s;

    /* breakage */
    sim_geo_fault_t geo_fault[SIM_UNITS];
    double geo_fault_t[SIM_UNITS];
    sim_radar_fault_t radar_fault[SIM_UNITS];
    double radar_fault_t[SIM_UNITS];
    double dead_t[SIM_UNITS];    /* unit stops for good at this time; negative: never */
    double loss;                 /* chance that any one frame is lost on any one link */
    bool no_link[SIM_UNITS + 1][SIM_UNITS + 1];
    double batt_mv[SIM_UNITS], batt_fall_mv_per_min[SIM_UNITS];
    sn_radar_kind_t radar_kind;
} sim_world_t;

typedef struct {
    /* what happened, on the simulation clock; negative: never */
    double t_first_vote[SIM_UNITS], t_flow_vote[SIM_UNITS];
    double t_alarm[SIM_UNITS];   /* unit reached ALARM */
    double t_gw_alarm;           /* gateway got a real ALARM */
    double t_gw_watch;
    double t_gw_drill;
    double t_fault_gw[SIM_UNITS]; /* gateway learnt of any fault in this unit */
    double t_front[SIM_UNITS];   /* true arrival of the front */
    int reasons_seen;            /* bit mask of sn_reason_t values in STATE messages */
    int alarm_out;               /* how often any siren output was switched on */
    double first_speed_mps, speed_mps; /* first and last front speed the gateway heard; negative none */
    int direction;               /* last direction the gateway heard, sn_dir_t; -1 none */
    double t_goodbye[SIM_UNITS]; /* gateway got "switching off" */
    double t_silent[SIM_UNITS];  /* gateway gave up on the unit */
    sn_gone_t gone[SIM_UNITS];   /* and why */
    int false_silent;            /* the gateway gave up on a unit that was alive */
    double t_dead[SIM_UNITS];    /* when the unit really stopped */
    double max_rms_ums[SIM_UNITS];
    uint32_t airtime_ms[SIM_UNITS];
    uint32_t radar_on_ms[SIM_UNITS], fast_ms[SIM_UNITS];
    uint32_t listen_ms[SIM_UNITS];   /* receiver on all the time */
    uint32_t frames_sent, collisions, gw_frames;
    uint32_t rejected;
    int test_passed[SIM_UNITS];  /* -1 no report, else the result */
} sim_result_t;

typedef struct sim sim_t;

void sim_world_default(sim_world_t *w);
sim_t *sim_new(const sim_world_t *w, uint64_t seed);
void sim_free(sim_t *s);
void sim_run_until(sim_t *s, double t_s);
const sim_result_t *sim_result(const sim_t *s);
void sim_log_json(sim_t *s, FILE *f);         /* write gateway lines here as they come */
void sim_log_site(sim_t *s, FILE *f);         /* the same in the format of the alarm software */
void sim_command(sim_t *s, uint8_t cmd, uint8_t dst); /* gateway sends a command */
void sim_inject(sim_t *s, const uint8_t *frame, int len); /* a stranger transmits */
bool sim_capture(const sim_t *s, uint8_t type, uint8_t src, uint8_t frame[SN_FRAME_LEN]);
const sn_node_t *sim_node(const sim_t *s, int unit);
void sim_restart(sim_t *s, int unit);         /* power cycle one unit */
void sim_wave_log(sim_t *s, int unit, FILE *f); /* once a second: time, rms, threshold, level */
uint32_t sim_airtime_ms(size_t len, bool wake);
uint32_t sim_flash_pages(const sim_t *s, int unit); /* pages written so far */

#endif
