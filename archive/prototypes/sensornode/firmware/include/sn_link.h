/* Radio link: send queue, listen before talk, replay and duplicate check, relay. */
#ifndef SN_LINK_H
#define SN_LINK_H

#include <stdbool.h>
#include <stdint.h>

#include "sn_hal.h"
#include "sn_msg.h"

#define SN_TXQ 8
#define SN_PEERS 9 /* units 1..8 and the gateway in slot 0 */

/* Moments on this unit's own clock. They leave as "so long ago". */
typedef struct {
    bool has_onset, has_rise;
    uint32_t onset_ms, rise_ms;
} sn_when_t;

typedef struct {
    bool used, raw, wake;
    uint32_t due_ms;
    sn_when_t when;
    sn_msg_t msg;              /* own message; signed when it is sent */
    uint8_t frame[SN_FRAME_LEN]; /* received frame to relay */
    uint32_t rx_ms;            /* when it was received */
} sn_tx_t;

typedef struct {
    bool known;
    uint16_t boot, seq;
    uint32_t window;           /* bit k: seq - k was seen */
} sn_seen_t;

typedef struct {
    uint32_t magic;
    uint16_t boot;
    uint16_t peer_boot[SN_PEERS];
} sn_nvm_t;

typedef struct {
    const sn_hal_t *hal;
    const uint8_t *key;
    uint8_t net, id, hops;
    bool relay;
    uint16_t seq;
    uint32_t rng;
    bool woke;
    uint32_t woke_ms;          /* last relay that used the long wake-up preamble */
    sn_nvm_t nvm;
    bool unstored;             /* the count of starts is not in storage: the next start would use it again */
    uint32_t store_ms;         /* last try */
    sn_seen_t seen[SN_PEERS];
    sn_tx_t q[SN_TXQ];
    uint32_t airtime_ms;       /* total, for the duty cycle and energy checks */
    uint32_t sent, relayed, rejected, dropped;
} sn_link_t;

void sn_link_init(sn_link_t *l, const sn_hal_t *hal, uint8_t net, uint8_t id, const uint8_t *key,
                  uint8_t hops, bool relay);
/* Queue a message of our own. `when` may be NULL; its times are filled in as the frame leaves. */
void sn_link_send(sn_link_t *l, const sn_msg_t *m, bool wake, const sn_when_t *when, uint32_t now);
/* True while something is waiting to be sent. */
bool sn_link_pending(const sn_link_t *l);
void sn_link_poll(sn_link_t *l, uint32_t now);
/* Check a received frame. True if it is authentic, new and not our own. Queues the relay copy. */
bool sn_link_receive(sn_link_t *l, const uint8_t *buf, int len, sn_msg_t *m, uint32_t now);

#endif
