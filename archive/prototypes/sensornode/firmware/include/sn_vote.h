/* Group decision. Every unit runs the same rule on its own copy of the votes.
 *
 * ALARM needs at least two units, and firm evidence from at least one of them
 * (or a fast rise seen by two radars). One unit alone never raises ALARM.
 * Shaking that starts at two units at nearly the same time is treated as an
 * earthquake until it has lasted hold_ms. Shaking that moves up the valley is
 * not a flow. A rise in level is never discounted for either reason.
 */
#ifndef SN_VOTE_H
#define SN_VOTE_H

#include <stdbool.h>
#include <stdint.h>

#include "sn_msg.h"

#define SN_MAX_UNITS 8

/* A unit that votes repeats its vote this often: fast at first, then slowly. */
#define SN_VOTE_MS 5000u
#define SN_VOTE_SLOW_MS 60000u
#define SN_VOTE_FAST_FOR_S 600u
/* So many votes missing in a row mean that a unit is silent. */
#define SN_VOTE_MISSED 6u
/* A vote that needed a relay gets through less often: allow this many times more silence. */
#define SN_VOTE_RELAY_PATIENCE 2u

typedef struct {
    uint8_t n_units;
    uint16_t pos_m[SN_MAX_UNITS]; /* distance along the river from the first unit, upstream first */
    uint16_t v_max_mps;           /* fastest flow believed possible */
    uint32_t common_min_ms;       /* smallest "same time" window */
    uint32_t hold_ms;             /* how long simultaneous shaking is discounted */
    uint32_t hold_big_ms;         /* the same after very strong shaking: a big earthquake lasts longer */
    uint16_t big_dums;            /* 1 s RMS that counts as very strong, 0.1 um/s */
    uint16_t lost_dums;           /* silence is firm evidence only after shaking at least this strong */
    uint32_t latch_ms;            /* how long evidence stays valid after it was last seen */
    uint32_t alive_ms;
    uint32_t alarm_hold_ms;
} sn_vote_cfg_t;

/* How long may a unit that is voting stay silent before it counts as lost? */
static inline uint32_t sn_vote_patience_ms(uint16_t duration_s, bool relayed)
{
    return SN_VOTE_MISSED * (duration_s < SN_VOTE_FAST_FOR_S ? SN_VOTE_MS : SN_VOTE_SLOW_MS) *
           (relayed ? SN_VOTE_RELAY_PATIENCE : 1u);
}

/* One vote as it arrives. Times are on this unit's own clock. */
typedef struct {
    uint8_t evidence;
    bool has_onset, has_rise, relayed;
    uint32_t onset_ms, rise_ms;
    uint16_t rms_dums, duration_s;
    int16_t rise_cm;
} sn_cast_t;

typedef struct {
    bool heard;
    uint32_t heard_ms;
    uint8_t flags;
    bool active;       /* last vote still reported shaking */
    uint32_t lost_after_ms; /* silence that is too long for a voting unit */
    bool shake, strong, long_run, rise, echo;
    uint32_t onset_ms, shake_ms, strong_ms, long_ms, rise_ms, rise_first_ms, echo_ms;
    bool rise_sharp;   /* rise_first_ms is the true moment, good enough for a speed */
    bool mute_shake, mute_rise; /* cancelled by the gateway until it stops and starts again */
    uint32_t mute_ms;
    uint16_t max_rms_dums;
    int16_t max_rise_cm;
} sn_ballot_t;

typedef struct {
    sn_vote_cfg_t cfg;
    uint8_t self; /* unit id, 1..n */
    sn_ballot_t b[SN_MAX_UNITS];
    bool alarm_latched;
    uint32_t alarm_ms;  /* last time the rule was met */
    bool adopted;
    uint32_t adopted_ms;

    /* results of sn_vote_eval */
    sn_state_t state;
    sn_reason_t reason;
    uint8_t flow_mask, suspect_mask, alive_mask;
    bool has_onset;
    uint32_t onset_ms;
    sn_dir_t direction;
    uint16_t speed_dmps;
    uint16_t max_rise_cm, max_rms_dums;
} sn_net_t;

void sn_vote_init(sn_net_t *n, const sn_vote_cfg_t *cfg, uint8_t self);
/* Any authentic frame from a unit proves that it is alive, unless it says goodbye. */
void sn_vote_heard(sn_net_t *n, uint8_t unit, uint8_t flags, uint32_t now);
/* A vote, from this unit or from a peer. */
void sn_vote_cast(sn_net_t *n, uint8_t unit, const sn_cast_t *v, uint32_t now);
/* A peer reached ALARM by its own count. */
void sn_vote_adopt(sn_net_t *n, uint32_t now);
void sn_vote_cancel(sn_net_t *n, uint32_t now);
void sn_vote_eval(sn_net_t *n, uint32_t now);

#endif
