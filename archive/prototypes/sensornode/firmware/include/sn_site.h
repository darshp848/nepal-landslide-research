/* Gateway output in the format of the alarm software: valleyalarm/docs/sensor_message.md,
 * version 1. One short signed JSON object for each message that arrives from a unit.
 *
 * The alarm software may raise its level on one FLOW. So a site is only called FLOW when the
 * group agrees, or when the unit is sure and no neighbour is alive to agree or disagree. */
#ifndef SN_SITE_H
#define SN_SITE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "sn_gate.h"
#include "sn_msg.h"

#define SN_SITE_MAX 240 /* bytes allowed by the format */

typedef struct {
    struct {
        bool begun, flow;
        uint16_t boot;
        uint32_t seq;
    } u[SN_GATE_UNITS];
} sn_site_t;

typedef struct {
    uint32_t utc_s;      /* seconds since 1970 */
    bool time_ok;        /* that clock was set in the last day */
    const uint8_t *key;  /* shared with the alarm software; not the radio key */
    size_t key_len;
} sn_site_clock_t;

void sn_site_init(sn_site_t *s);
/* Call after sn_gate_on_msg. Returns the length, 0 if m does not come from a unit, -1 if it does not fit. */
int sn_site_line(sn_site_t *s, const sn_gate_t *g, const sn_msg_t *m, const sn_site_clock_t *c,
                 char *out, size_t n);

#endif
