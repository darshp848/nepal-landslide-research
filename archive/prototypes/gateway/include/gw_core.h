/* The gateway: hears the units, rings the siren, stores what matters and gets it out by any link.
 *
 * The box calls gw_init once, gw_poll at least 10 times a second, and the gw_on_ functions when
 * something arrives, all from one place: nothing here may be called from an interrupt.
 * No memory is ever requested after start: everything lives in gw_t. */
#ifndef GW_CORE_H
#define GW_CORE_H

#include "gw_cfg.h"
#include "gw_hal.h"
#include "gw_store.h"
#include "gw_wire.h"
#include "sn_gate.h"
#include "sn_link.h"
#include "sn_site.h"

#define GW_PEND 1024  /* stored items that wait for an acknowledgement */
#define GW_SLOTS 24   /* the most urgent of them, being sent */
#define GW_PKT_MAX 1200
#define GW_HOLD_MS 600000u /* an episode of a site ends after so long without evidence */

/* What must survive a power cut, for each unit. */
typedef struct {
    uint32_t heard_utc, flow_utc, rank_utc;
    uint32_t line_seq;
    uint32_t window;      /* replay window, as in sn_seen_t */
    uint16_t boot, seq;   /* newest message */
    uint16_t limit_s, batt_mv, line_boot;
    uint8_t flags, faults, known, silent, rank, begun, health, shutdown;
    uint8_t answers;      /* it has answered a question of this box before */
    uint8_t ended;        /* it said that its event is over: the next vote begins a new one */
} gw_keep_unit_t;

/* And for the box. */
typedef struct {
    uint32_t version;
    uint32_t journal;     /* random number given to an empty journal: item numbers count within it */
    uint32_t next_id, oldest_id;
    uint32_t line_seq;    /* of the gateway's own line */
    uint32_t clock_set_utc;
    uint32_t siren_utc;   /* when the siren was started */
    uint32_t mute_utc;    /* the button was pressed: quiet until then ... */
    uint8_t siren, mute_units; /* ... for the units that were speaking (bits) */
    uint16_t mute_min;    /* when it was pressed, in minutes: the hour goes on over a power cut */
    sn_nvm_t nvm;         /* of the radio link: own starts, and the last start of each unit */
} gw_keep_box_t;

typedef struct {
    uint32_t id, addr;    /* FFFFFFFF: only in memory, the flash has failed */
    uint8_t cls, site;
    bool bad;             /* cannot be read back at the moment */
} gw_pend_t;

typedef struct {
    bool used;
    uint32_t id;
    uint8_t cls, len, coding;
    uint8_t data[GW_ITEM_MAX];
    uint64_t born;
    uint64_t due[GW_LINKS];
    uint8_t tries[GW_LINKS];
} gw_slot_t;

typedef struct {
    bool on, waiting;     /* waiting for an acknowledgement until deadline */
    gw_link_state_t state;
    uint64_t on_ms, off_until, ready_ms, deadline, sent_ms, ack_ms, need_ms;
    uint32_t fails, cycles;
    uint32_t packets, bytes, acks;
} gw_link_t;

typedef struct {
    uint8_t len, coding;  /* len 0: nothing yet */
    bool fresh;
    uint8_t data[GW_ITEM_MAX];
} gw_latest_t;

#define GW_VOTES 3
/* Is a unit really speaking now, or is it a recording? See in_doubt() in gw_core.c. */
typedef struct {
    bool on, ask, answered; /* in doubt; ask the unit; it has answered */
    uint8_t asked;
    uint8_t n, at;          /* its last votes: a recording among them must not push out the true one */
    uint16_t duration_s[GW_VOTES];
    uint64_t ms[GW_VOTES], clear_ms;
} gw_doubt_t;


typedef struct {
    gw_cfg_t cfg;
    const gw_hal_t *hal;
    sn_hal_t shal;
    gw_store_t store;
    bool store_ok, starting;
    bool behind;          /* something is not in flash that should be: try again */
    uint64_t behind_ms;

    sn_link_t radio;
    sn_gate_t gate;
    sn_site_t site;
    gw_keep_unit_t ku[GW_UNITS + 1]; /* [0] unused */
    gw_keep_box_t kb;
    /* The same as far as flash knows it. A snapshot may only contain this: otherwise it could say
     * "this frame was seen" before the alarm in it is stored, and a cut in between would lose it. */
    gw_keep_unit_t cu[GW_UNITS + 1];
    gw_keep_box_t cb;
    bool box_dirty, told_start;

    uint64_t start_ms;
    uint32_t utc0;        /* time of day at utc0_ms */
    uint64_t utc0_ms, clock_read_ms;
    bool clock_valid;
    uint32_t odd_utc;     /* a first, surprising time from the network */
    uint64_t odd_ms;

    /* siren */
    uint64_t flow_ms[GW_UNITS + 1]; /* newest FLOW vote; 0 none */
    uint64_t group_ms[GW_UNITS + 1], began_ms[GW_UNITS + 1]; /* newest group alarm, and when its event began */
    uint64_t heard_ms[GW_UNITS + 1]; /* newest message since the start; 0 none */
    gw_doubt_t doubt[GW_UNITS + 1];
    uint64_t siren_until, mute_until, mute_most;
    bool siren;

    uint64_t rank_ms[GW_SITES], ping_ms[GW_UNITS + 1], drill_ms[GW_UNITS + 1], item_ms[GW_UNITS + 1];
    uint64_t any_ping_ms;
    uint32_t next_ms[GW_UNITS + 1]; /* it has announced its next sign of life within this time */
    uint16_t lasted_s[GW_UNITS + 1];

    gw_pend_t pend[GW_PEND];
    uint32_t n_pend;
    gw_slot_t slot[GW_SLOTS];
    gw_latest_t latest[GW_SITES];
    gw_link_t link[GW_LINKS];
    int life_link;
    uint64_t life_ms, none_ms; /* newest sign of life; since when no standby link works */

    uint32_t rec_name, rec_size, rec_off;
    bool rec_open;

    /* one transaction on its way to flash */
    uint8_t txn[GW_REC_MAX];
    size_t txn_len;
    uint8_t txn_items;

    uint32_t odd_clock, frames, refused, old_start, jumped, late, lost, flash_fails, siren_starts;
} gw_t;

/* False if the settings make no sense. A dead flash does not stop the box: it then works from memory. */
bool gw_init(gw_t *g, const gw_cfg_t *cfg, const gw_hal_t *hal);
void gw_poll(gw_t *g);
void gw_on_radio(gw_t *g, const uint8_t *buf, int len);
void gw_on_packet(gw_t *g, int link, const uint8_t *buf, size_t len);
/* A link has learnt the time of day from its network. */
void gw_on_time(gw_t *g, uint32_t utc_s);
/* The button on the box: silence the siren until this event is over. */
void gw_button(gw_t *g);
/* A unit was replaced or its memory was cleared: accept its new count of starts. */
void gw_forget(gw_t *g, uint8_t unit);
uint32_t gw_utc(const gw_t *g);
bool gw_time_ok(const gw_t *g);

#endif
