/* What the gateway core needs from the box it runs in. port/ and sim/ implement it. */
#ifndef GW_HAL_H
#define GW_HAL_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define GW_SECTOR 4096u

typedef enum { GW_LS_OFF = 0, GW_LS_STARTING, GW_LS_READY } gw_link_state_t;

typedef struct {
    void *ctx;
    uint64_t (*millis)(void *ctx);                 /* since power-up, does not wrap */
    bool (*clock_get)(void *ctx, uint32_t *utc_s); /* battery-backed clock chip; false: it has lost the time */
    void (*clock_set)(void *ctx, uint32_t utc_s);
    uint32_t (*random32)(void *ctx);
    uint16_t (*battery_mv)(void *ctx);
    int8_t (*temp_c)(void *ctx);
    void (*siren)(void *ctx, bool on);

    /* NOR flash: program only clears bits, erase sets a whole sector to FF */
    uint32_t flash_sectors;
    bool (*flash_read)(void *ctx, uint32_t addr, void *buf, size_t n);
    bool (*flash_program)(void *ctx, uint32_t addr, const void *buf, size_t n);
    bool (*flash_erase)(void *ctx, uint32_t sector);

    /* LoRa radio, as in sn_hal.h */
    uint32_t (*radio_airtime_ms)(void *ctx, size_t len, bool wake_preamble);
    bool (*radio_busy)(void *ctx);
    bool (*radio_send)(void *ctx, const uint8_t *buf, size_t len, bool wake_preamble);

    /* links, by their place in the settings */
    void (*link_power)(void *ctx, int link, bool on);
    gw_link_state_t (*link_state)(void *ctx, int link);
    bool (*link_send)(void *ctx, int link, const uint8_t *buf, size_t len); /* false: not taken */

    /* recordings; may be NULL */
    bool (*rec_next)(void *ctx, uint32_t *name, uint32_t *size);
    size_t (*rec_read)(void *ctx, uint32_t name, uint32_t off, uint8_t *buf, size_t n);
    void (*rec_done)(void *ctx, uint32_t name);
} gw_hal_t;

#endif
