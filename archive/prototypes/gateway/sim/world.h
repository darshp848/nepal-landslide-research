/* A simulated valley with one gateway in it: units, a stranger, power, clock chip, flash, links and
 * the receiver. The gateway code is the real one. Everything follows from one seed. */
#ifndef WORLD_H
#define WORLD_H

#include <setjmp.h>
#include <stdio.h>

#include "gw_core.h"
#include "settings.h"

#define W_UNITS 5
#define W_SECTORS_MAX 128
#define W_AIR 512
#define W_FLY 512
#define W_EVENTS 64
#define W_IDS 400000u
#define W_CAPTURED 64
#define W_OUT 4096 /* outages kept for each link */

typedef struct { uint64_t s; } rng_t;
double uni(rng_t *r);

typedef struct { double at; uint8_t f[SN_FRAME_LEN]; bool genuine, damaged, stranger; } air_t;
typedef struct { double at; int link; bool down; uint16_t n; uint8_t b[GW_PKT_MAX]; } fly_t;

typedef struct {
    double t0;          /* end of the first alarm frame on the air; negative: not yet */
    double start;
    bool both, drill;
    int first;          /* station that hears it best */
    double lasts;
    double got;         /* at the receiver; negative: never */
    bool heard;         /* at least one of its alarm frames reached the box while it had power */
} event_t;

typedef struct {
    double from, to;
    bool silent;
} outage_t;

typedef struct {
    bool alive;
    double dies;
    uint16_t boot, seq;
    double next_health, next_vote, vote_from, vote_to;
    int event;
    bool drill;
    double next_state;
    int stops;
} wunit_t;

typedef struct {
    bool on, ready, hung;
    double on_at, reg_at, busy_until, notice_at, hang_at;
    outage_t out[W_OUT];
    int n_out, at_out;
    bool was_up;
} wmodem_t;

typedef struct {
    rng_t rng;
    double t;                /* s */
    double end;
    gw_t *g;
    gw_cfg_t cfg;
    gw_hal_t hal;

    /* power */
    bool power;
    double power_since, cut_at, back_at;
    jmp_buf cut;
    long budget;             /* bytes and erases until the power goes; negative: no limit */
    long writes;             /* bytes and erases so far */
    bool in_core;
    int cuts;
    double cut_list[2048][2];
    int n_cuts;
    uint16_t mv;

    uint8_t *flash;          /* W_SECTORS_MAX sectors */
    bool flash_dead;
    uint32_t wear[W_SECTORS_MAX];
    double chip_ppm;
    bool chip_lost, flaky, sinks;

    wunit_t u[W_UNITS + 1];
    air_t air[W_AIR];
    int n_air;
    double gw_tx_until;
    uint8_t captured[W_CAPTURED][SN_FRAME_LEN];
    double captured_at[W_CAPTURED];
    int n_captured;
    double next_replay, next_forged;
    bool stranger, radio_perfect;
    bool paced;              /* the stranger knows the box: after a restart it plays two votes with their true distance */

    wmodem_t m[GW_LINKS];
    fly_t fly[W_FLY];
    int n_fly;
    bool links_perfect;      /* no losses, no hangs */

    event_t ev[W_EVENTS];
    int n_ev;

    /* receiver */
    uint8_t *seen;           /* by item number: 1 arrived, 2 was stored in the box */
    uint32_t journal;
    bool journal_known;
    float *made;             /* when the box first held this item */
    long items, doubles, bad_packets, bad_lines, renamed, packets_in;
    uint32_t key_id[4096];   /* which number carried this (site, line): a second number is a fault */
    uint64_t key_of[4096];
    double silent_at[W_UNITS + 1];
    long false_silent, silent_reports;
    long link_bytes[GW_LINKS], link_packets[GW_LINKS];
    long link_first[GW_LINKS];
    FILE *log;

    /* the judge of the siren */
    bool siren;
    double siren_on_at;
    long siren_starts, siren_wrong, siren_late, siren_due, resumed;
    double may_flow[W_UNITS + 1], must_flow[W_UNITS + 1];
    double may_ring, due_since, first_call, voted[W_UNITS + 1];
    int n_voted[W_UNITS + 1];
    int newest[W_UNITS + 1]; /* number of the newest true frame; -1 none yet */
    long on_calls, on_quick, on_slow10;
    double on_worst;
    long on_never;           /* calls that a power cut ended before the siren rang, after more than 2 s */
    long too_long;           /* s of ringing beyond the siren time after the last true reason */
    bool seen_frame[W_UNITS + 1][65536];
    long frames_in, frames_refused_right, forged_sent, replayed_sent, damaged_sent;
    double restart_worst;
} world_t;

world_t *world_new(uint64_t seed, const gw_cfg_t *cfg, uint32_t sectors);
void world_free(world_t *w);
void world_plan_outages(world_t *w, double until);
void world_run(world_t *w, double until);
/* A network that is up from a to b without a break: number of such links. mask gets one bit for each. */
int world_links_up(const world_t *w, double a, double b, unsigned *mask);
bool world_powered(const world_t *w, double a, double b);
void world_cfg(gw_cfg_t *c, int link_set, int rule);
const char *world_set_name(int link_set);
#define W_SETS 5

#endif
