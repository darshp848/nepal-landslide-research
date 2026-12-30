/* A journal in NOR flash that survives a power cut at any moment.
 *
 * Each sector has a running number and begins with a snapshot of the state that must survive.
 * Records follow, each with a CRC. A record counts only if it is complete, so everything one
 * record says (this frame was seen, this alarm waits, the siren is on) becomes true at once.
 *
 * Only a sector that holds nothing that still matters is ever erased. When few such sectors are
 * left, records that matter are first copied out of the oldest one. A cut between copy and
 * erase leaves two copies with the same number, never none. */
#ifndef GW_STORE_H
#define GW_STORE_H

#include "gw_hal.h"

#define GW_REC_MAX 512u /* largest payload */
#define GW_SECTORS_MAX 128u
#define GW_SECTORS_MIN 8u

typedef enum { GW_REC_STATE = 1, GW_REC_EVENT = 2, GW_REC_COPY = 3, GW_REC_ACK = 4 } gw_rec_t;

typedef struct {
    void *ctx;
    /* writes the state that must survive; returns its length */
    size_t (*snapshot)(void *ctx, uint8_t *buf, size_t max);
    /* one good record, oldest first, while the journal is opened */
    void (*replay)(void *ctx, uint8_t type, const uint8_t *data, size_t len, uint32_t addr);
    /* does anything between these addresses still matter? */
    bool (*live)(void *ctx, uint32_t from, uint32_t to);
    /* copy everything in this sector that still matters by calling gw_store_add */
    void (*evacuate)(void *ctx, uint32_t from, uint32_t to);
} gw_store_user_t;

typedef struct {
    const gw_hal_t *hal;
    gw_store_user_t user;
    uint32_t number[GW_SECTORS_MAX]; /* 0: free or unreadable */
    uint32_t head, off, seq; /* sector being written, next free byte, its number */
    uint32_t state;          /* sector with the newest good snapshot */
    bool open, moving;
    uint32_t erases, errors, copies;
} gw_store_t;

/* False if the flash does not work. A fresh or foreign flash becomes an empty journal. */
bool gw_store_open(gw_store_t *s, const gw_hal_t *hal, const gw_store_user_t *user);
/* True when the record is safely in flash. *addr is where its payload lies. */
bool gw_store_add(gw_store_t *s, uint8_t type, const void *data, size_t len, uint32_t *addr);
uint32_t gw_crc32(uint32_t crc, const void *data, size_t n);

#endif
