/* Radio message format, version 1. Described for users in docs/message.md.
 *
 * Every frame is 28 bytes, little endian:
 *   0      version (high nibble, 1) and type (low nibble)
 *   1      network id
 *   2      sender unit id, 1..8, or SN_GATEWAY_ID
 *   3      hops done (high nibble) and hops left (low nibble)
 *   4..5   sender boot count
 *   6..7   sequence number since that boot
 *   8..23  body, by type
 *   24..27 first four bytes of SipHash-2-4 over bytes 0..23
 *
 * A relay counts the hop, adds the time it held the frame to every "ago" field and signs
 * again: all units of a network share one key. So no unit needs to know the time of day. */
#ifndef SN_MSG_H
#define SN_MSG_H

#include <stdbool.h>
#include <stdint.h>

#define SN_FRAME_LEN 28
#define SN_MSG_VERSION 1
#define SN_GATEWAY_ID 0xF0
#define SN_UNIT_ALL 0xFF
#define SN_NONE_U16 0xFFFFu

typedef enum {
    SN_T_HEALTH = 1,
    SN_T_VOTE = 2,
    SN_T_STATE = 3,   /* what this unit concludes for the whole group */
    SN_T_TEST = 4,    /* result of a self test */
    SN_T_COMMAND = 5  /* gateway to units */
} sn_type_t;

/* flags, present in every body */
#define SN_F_TEST 0x01u        /* drill: nothing in this frame is real */
#define SN_F_SEIS_OK 0x02u     /* geophone channel healthy */
#define SN_F_LEVEL_OK 0x04u    /* level radar healthy */
#define SN_F_LEARNING 0x08u    /* background not learnt yet after a restart */
#define SN_F_BATT_LOW 0x10u
#define SN_F_CLIPPED 0x20u     /* geophone hit the top of its range: true motion is larger */
#define SN_F_SHUTDOWN 0x40u    /* battery empty: this unit is about to switch itself off */

/* evidence bits in a VOTE */
#define SN_E_SHAKE 0x01u       /* shaking above threshold and sustained */
#define SN_E_STRONG 0x02u      /* shaking above the fixed strong level */
#define SN_E_LONG 0x04u        /* sustained for a long time */
#define SN_E_RISE 0x08u        /* water or debris surface rose fast */
#define SN_E_ECHO_LOST 0x10u   /* radar was good, then lost its echo during sustained shaking */

typedef enum { SN_VOTE_NONE = 0, SN_VOTE_SUSPECT = 1, SN_VOTE_FLOW = 2 } sn_vote_t;
typedef enum { SN_NORMAL = 0, SN_WATCH = 1, SN_ALARM = 2 } sn_state_t;

/* why a state was reached */
typedef enum {
    SN_R_NONE = 0,
    SN_R_SINGLE = 1,       /* only one unit sees something and others are alive */
    SN_R_SINGLE_ALONE = 2, /* one unit is sure, but no neighbour is alive to agree */
    SN_R_SOFT = 3,         /* two or more units shake but none has firm evidence */
    SN_R_COMMON = 4,       /* all began shaking together: probably an earthquake */
    SN_R_AGREE = 5,        /* two or more units agree, at least one with firm evidence */
    SN_R_CANCELLED = 6,    /* cancelled by the gateway */
    SN_R_UPSTREAM = 7      /* the shaking moves up the valley: not a flow */
} sn_reason_t;

typedef enum {
    SN_DIR_UNKNOWN = 0, SN_DIR_DOWNSTREAM = 1, SN_DIR_UPSTREAM = 2, SN_DIR_TOGETHER = 3
} sn_dir_t;

typedef enum {
    SN_CMD_PING = 1,
    SN_CMD_SELFTEST = 2,
    SN_CMD_DRILL = 3,
    SN_CMD_CANCEL = 4,
    SN_CMD_WATCH = 5       /* send a sign of life every 30 s for the next hour */
} sn_cmd_t;

/* fault bits in HEALTH */
#define SN_FAULT_ADC 0x01u         /* converter silent, stuck or misconfigured */
#define SN_FAULT_GEO_OPEN 0x02u    /* coil or cable open */
#define SN_FAULT_GEO_SHORT 0x04u   /* coil or cable shorted */
#define SN_FAULT_GEO_STUCK 0x08u   /* coil electrically fine, mass does not move */
#define SN_FAULT_GEO_NOISY 0x10u   /* shaking for a long time that nothing else confirms */
#define SN_FAULT_RADAR_SILENT 0x20u /* no data from the radar */
#define SN_FAULT_RADAR_ECHO 0x40u  /* radar talks but the distance is missing or impossible */
#define SN_FAULT_FLASH 0x80u

typedef struct {
    uint8_t type, net, src, hops_done, hops_left, flags;
    uint16_t boot, seq;
    union {
        struct {
            uint8_t faults;
            uint16_t batt_mv;
            int8_t temp_c;
            uint8_t peers;           /* bit n-1 set: unit n heard recently */
            uint16_t background_dums; /* 0.1 um/s */
            uint16_t distance_cm;    /* radar to surface; 0xFFFF none */
            uint16_t uptime_h;
            uint16_t next_s;         /* the next HEALTH follows within this time */
            uint8_t fw_major, fw_minor; /* 0..15 each */
        } health;
        struct {
            uint8_t vote, evidence;
            uint16_t onset_ago_ds;   /* 0.1 s before the END of this frame; 0xFFFF none */
            uint16_t rms_dums, background_dums; /* 0.1 um/s, 1 s RMS */
            int16_t rise_cm;
            uint16_t distance_cm;
            uint16_t duration_s;
            uint16_t rise_ago_ds;    /* when the surface passed the rise limit; 0xFFFF unknown */
        } vote;
        struct {
            uint8_t state, reason, flow_mask, suspect_mask, alive_mask, direction;
            uint16_t onset_ago_ds;
            uint16_t speed_dmps;     /* front speed, 0.1 m/s; 0xFFFF unknown */
            uint16_t max_rise_cm;
            uint16_t max_rms_dums;
        } state;
        struct {
            uint8_t passed;          /* 1 pass, 0 fail */
            uint8_t faults;
            uint16_t coil_ohm;
            uint16_t ring_dmv;       /* geophone ring peak, 0.1 mV */
            uint16_t distance_cm;
            uint16_t batt_mv;
        } test;
        struct {
            uint8_t cmd, dst;
        } command;
    } u;
} sn_msg_t;

void sn_msg_encode(const sn_msg_t *m, const uint8_t key[16], uint8_t out[SN_FRAME_LEN]);
/* False if the length, version, type, value ranges or signature are wrong. */
bool sn_msg_decode(const uint8_t *in, int len, const uint8_t key[16], sn_msg_t *m);
/* Turn a received frame into its relayed copy. held_ms: from the end of reception to the
 * end of the new transmission. False if no hops are left. */
bool sn_msg_relay(uint8_t frame[SN_FRAME_LEN], const uint8_t key[16], uint32_t held_ms);

#endif
