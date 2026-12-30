/* Gateway output: one signed JSON object per line. Fields: docs/message.md. */
#ifndef SN_JSON_H
#define SN_JSON_H

#include <stdbool.h>
#include <stddef.h>

#include "sn_gate.h"
#include "sn_msg.h"

typedef struct {
    const char *time;    /* the gateway's UTC clock as text, for example 2026-12-24T02:10:00.500Z */
    bool time_ok;        /* that clock was set from the network or a satellite in the last day */
    uint32_t line;       /* counts up; the reader refuses a number it has seen */
    int rssi_dbm, snr_db;
    const uint8_t *key;  /* shared with the alarm software; not the radio key */
    size_t key_len;
} sn_line_t;

/* All return the number of characters, or -1 if the line does not fit. 1024 bytes are enough. */
int sn_json_message(const sn_msg_t *m, const sn_gate_t *g, const sn_line_t *l, char *out, size_t n);
/* A line the gateway writes by itself when a unit has gone silent or comes back. */
int sn_json_link(uint8_t net, uint8_t unit, const sn_gate_t *g, const sn_line_t *l, uint32_t silent_s,
                 char *out, size_t n);

#endif
