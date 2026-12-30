/* Hardware layer. The firmware core calls only these functions.
 *
 * sim/sim.c implements them on a PC. A port to the STM32WL must implement
 * the same table; that port has NOT been written (see docs/STATUS.md).
 * Every function takes a context pointer so that several units can run inside
 * one PC program.
 */
#ifndef SN_HAL_H
#define SN_HAL_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef enum {
    SN_RX_DUTY = 0,   /* radio sleeps and sniffs for a preamble once a second */
    SN_RX_CONTINUOUS, /* radio listens all the time */
    SN_RX_OFF
} sn_rx_mode_t;

typedef enum {
    SN_PIN_RADAR_POWER = 0, /* high side switch feeding the level radar */
    SN_PIN_ALARM_OUT,       /* open drain output for a siren or strobe relay */
    SN_PIN_COUNT
} sn_pin_t;

typedef struct {
    void *ctx;
    uint32_t (*millis)(void *ctx);                      /* wraps after 49 days */
    void (*adc_spi)(void *ctx, const uint8_t *tx, uint8_t *rx, size_t n); /* one CS-low transfer */
    void (*radar_uart_send)(void *ctx, const uint8_t *buf, size_t n); /* replies come in through sn_node_on_radar_byte */
    void (*delay_us)(void *ctx, uint32_t us);
    void (*pin_set)(void *ctx, sn_pin_t pin, bool on);

    uint32_t (*radio_airtime_ms)(void *ctx, size_t len, bool wake_preamble);
    bool (*radio_busy)(void *ctx);                      /* channel activity, or own TX running */
    bool (*radio_send)(void *ctx, const uint8_t *buf, size_t len, bool wake_preamble);
    void (*radio_rx_mode)(void *ctx, sn_rx_mode_t mode);

    uint16_t (*battery_mv)(void *ctx);
    int8_t (*temp_c)(void *ctx);

    /* 256-byte pages; the port hides erase and wear levelling */
    bool (*flash_write_page)(void *ctx, uint32_t page, const uint8_t *data);
    uint32_t flash_pages;
    uint32_t flash_start; /* page after the newest record; the port finds it at power-up */

    /* small non-volatile store: boot counter and last boot seen from each peer */
    bool (*nvm_read)(void *ctx, void *buf, size_t n);
    bool (*nvm_write)(void *ctx, const void *buf, size_t n);

    void (*watchdog_kick)(void *ctx);
} sn_hal_t;

#endif
