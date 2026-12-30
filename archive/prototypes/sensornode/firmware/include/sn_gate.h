/* What the gateway knows about each unit, and why a unit may have gone silent. */
#ifndef SN_GATE_H
#define SN_GATE_H

#include <stdbool.h>
#include <stdint.h>

#include "sn_msg.h"

#define SN_GATE_UNITS 8

typedef enum {
    SN_GONE_NOT = 0,
    SN_GONE_BATTERY,      /* it said that its battery is empty and that it switches off */
    SN_GONE_BATTERY_LOW,  /* no goodbye, but the battery was low */
    SN_GONE_AFTER_SHAKING, /* it, or a neighbour, felt shaking shortly before: perhaps swept away */
    SN_GONE_SUDDEN        /* no explanation */
} sn_gone_t;

typedef struct {
    bool known, silent, shutdown;
    sn_gone_t gone;
    uint32_t heard_ms;
    uint32_t base_ms, limit_ms; /* silence allowed in general, and right now */
    uint8_t flags, faults;
    uint16_t batt_mv;     /* 0: not told yet */
    uint16_t rms_dums;    /* newest signal level; SN_NONE_U16 not told yet */
    uint16_t background_dums;
    uint8_t vote;         /* newest vote, SN_VOTE_NONE when it is over */
    uint32_t vote_until_ms; /* without a new vote it is over then */
    bool has_onset;
    uint32_t onset_ms;    /* when the shaking began, or else the rise, by the gateway's counter */
} sn_unit_view_t;

typedef struct {
    sn_unit_view_t u[SN_GATE_UNITS];
    sn_state_t state;     /* newest state any unit reported for the group */
    uint8_t reason;       /* and why */
    uint32_t state_ms;
    bool shaken;
    uint32_t shaken_ms;   /* newest vote with shaking from any unit */
} sn_gate_t;

void sn_gate_init(sn_gate_t *g);
/* An authentic message has arrived. True if its sender had been given up as silent. */
bool sn_gate_on_msg(sn_gate_t *g, const sn_msg_t *m, uint32_t now);
/* Number of a unit that has just gone silent, or 0. Its u[n - 1].gone says why. Call until it is 0. */
uint8_t sn_gate_poll(sn_gate_t *g, uint32_t now);
const char *sn_gone_text(sn_gone_t g);

#endif
