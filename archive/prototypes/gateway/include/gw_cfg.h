/* Settings of one gateway. Read from a small text file, so that thresholds and rules can change
 * without touching the program: port/gateway.conf explains every line. */
#ifndef GW_CFG_H
#define GW_CFG_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define GW_UNITS 8  /* unit numbers 1..8, as in sensornode */
#define GW_SITES 9  /* site 0 is the gateway itself */
#define GW_LINKS 4

typedef enum { GW_ROLE_NONE = 0, GW_ROLE_STATION, GW_ROLE_RIVER } gw_role_t;

/* When the siren contact closes. The owner decides. */
typedef enum {
    GW_RULE_OFF = 0,
    GW_RULE_ONE_STATION,      /* any one head station says FLOW */
    GW_RULE_TWO_STATIONS,     /* two different head stations within pair_window_s */
    GW_RULE_STATION_AND_RIVER /* a head station, and a river unit within river_window_s */
} gw_rule_t;

typedef enum { GW_LINK_NONE = 0, GW_LINK_MOBILE, GW_LINK_NANO, GW_LINK_IRIDIUM, GW_LINK_STARLINK } gw_link_kind_t;

typedef struct {
    uint8_t kind;        /* gw_link_kind_t; GW_LINK_NONE: not fitted */
    uint8_t cost;        /* order of price, 1 is the cheapest */
    bool fast;           /* may carry recordings */
    bool standby;        /* always on and registered; otherwise switched on when needed */
    uint16_t mtu;        /* largest message, bytes */
    uint16_t start_s;    /* time allowed from switching on to ready before it is switched off and on */
    uint16_t ack_s;      /* no acknowledgement after this long: send again */
    uint16_t life_s;     /* time between signs of life when this link carries them */
    uint16_t update_s;   /* time between fresh values while something is going on */
} gw_link_cfg_t;

typedef struct {
    uint8_t net;                /* radio network id */
    uint16_t gateway;           /* number of this gateway, unique at the receiver */
    uint8_t radio_key[16];
    uint8_t line_key[32], packet_key[32];
    uint8_t line_key_len, packet_key_len;
    uint8_t role[GW_UNITS + 1]; /* gw_role_t by unit number */

    uint8_t rule;               /* gw_rule_t */
    bool river_group;           /* the river units' own group ALARM closes the siren too */
    uint16_t pair_window_s, river_window_s, siren_s;

    uint16_t silent_margin_s;   /* silence allowed beyond two intervals between signs of life */
    uint16_t silent_max_s;      /* never wait longer than this */
    uint16_t ping_s;            /* ask a late unit this often */

    uint16_t batt_low_mv;       /* on-demand links only for alarms */
    uint16_t batt_save_mv;      /* one standby link only */
    uint16_t batt_bulk_mv;      /* recordings may switch on a fast link above this */
    gw_link_cfg_t link[GW_LINKS];
} gw_cfg_t;

void gw_cfg_default(gw_cfg_t *c);
/* Reads "name = value" lines. Returns 0, or the number of the first line that is wrong. */
int gw_cfg_parse(gw_cfg_t *c, const char *text, size_t len);
/* NULL if the settings make sense together, else what is wrong. */
const char *gw_cfg_problem(const gw_cfg_t *c);

#endif
