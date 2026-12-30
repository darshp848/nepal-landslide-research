/* What travels between the gateway and the receiver over any link. Described in docs/link_messages.md.
 *
 * Packet:  0 'G', 1 version (high half, 1) and kind (low half), 2-3 gateway, 4-7 journal number,
 *          then the content, then the first 8 bytes of HMAC-SHA256 over everything before.
 * All numbers are little endian. */
#ifndef GW_WIRE_H
#define GW_WIRE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "sn_msg.h"

#define GW_PKT_HEAD 8u
#define GW_PKT_TAG 8u
#define GW_PKT_MIN (GW_PKT_HEAD + GW_PKT_TAG)

typedef enum {
    GW_P_ITEMS = 1,  /* items; no answer wanted */
    GW_P_ITEMS_ACK = 2, /* items; please acknowledge */
    GW_P_ACK = 3,    /* receiver to gateway: numbers of items that have arrived safely */
    GW_P_PART = 4,   /* part of a recording */
    GW_P_PART_ACK = 5 /* receiver to gateway: name and next byte wanted */
} gw_pkt_t;

/* Item: 0-3 number, 4 content (high half) and class (low half), 5 length, then the content.
 * A reader that does not know a content skips it by its length. Number 0: a sign of life
 * that is not stored; the receiver does not acknowledge the number, only the packet. */
#define GW_ITEM_HEAD 6u
typedef enum { GW_C_FLOW = 1, GW_C_WATCH = 2, GW_C_NOTICE = 3, GW_C_UPDATE = 4, GW_C_LIFE = 5 } gw_class_t;
typedef enum {
    GW_I_LINE = 1,   /* a site line in short form, 36 bytes */
    GW_I_FRAME = 2,  /* the same, followed by bytes 0-23 of the radio frame it came from */
    GW_I_SILENT = 3, /* a unit fell silent or came back, 12 bytes */
    GW_I_SELF = 4    /* the box about itself, 16 bytes */
} gw_item_t;

#define GW_LINE_LEN 36u
#define GW_FRAME_BODY 24u
#define GW_SILENT_LEN 12u
#define GW_SELF_LEN 16u
#define GW_ITEM_MAX (GW_LINE_LEN + GW_FRAME_BODY)

typedef enum { GW_S_OK = 0, GW_S_WATCH, GW_S_FLOW, GW_S_FAULT, GW_S_TEST } gw_site_state_t;

/* One line in the format of valleyalarm/docs/sensor_message.md, as numbers. */
typedef struct {
    uint8_t net, unit;      /* unit 0: the gateway itself, site "n1-gw" */
    uint32_t seq, t;
    uint8_t state;          /* gw_site_state_t */
    uint32_t level_d;       /* tenths; UINT32_MAX: null */
    uint16_t interval;
    uint16_t batt_mv;       /* 0: null */
    uint8_t health;
    uint8_t sig[16];
} gw_line_t;

void gw_p16(uint8_t *p, uint16_t v);
void gw_p32(uint8_t *p, uint32_t v);
uint16_t gw_g16(const uint8_t *p);
uint32_t gw_g32(const uint8_t *p);

void gw_line_pack(const gw_line_t *l, uint8_t out[GW_LINE_LEN]);
void gw_line_unpack(const uint8_t in[GW_LINE_LEN], gw_line_t *l);
/* The line as JSON without its signature, names in alphabetical order: exactly the signed bytes. */
int gw_line_text(const gw_line_t *l, char *out, size_t n);
/* The whole line with signature, as the alarm software reads it. */
int gw_line_json(const gw_line_t *l, char *out, size_t n);
void gw_line_sign(gw_line_t *l, const uint8_t *key, size_t key_len);
bool gw_line_check(const gw_line_t *l, const uint8_t *key, size_t key_len);
/* Reads back a line written by sn_site_line. */
bool gw_line_read(const char *json, gw_line_t *l);

/* Starts a packet in buf and returns its length so far. */
size_t gw_pkt_begin(uint8_t *buf, uint8_t kind, uint16_t gateway, uint32_t journal);
size_t gw_pkt_end(uint8_t *buf, size_t len, const uint8_t *key, size_t key_len);
/* True if whole and authentic. Content is buf + GW_PKT_HEAD, *len bytes. */
bool gw_pkt_open(const uint8_t *buf, size_t n, const uint8_t *key, size_t key_len, uint8_t *kind,
                 uint16_t *gateway, uint32_t *journal, size_t *len);

#endif
