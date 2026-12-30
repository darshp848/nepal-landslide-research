/* The station's program with an empty hardware layer, linked for the memory of the STM32WLE5CC
 * (256 kB program, 64 kB working memory), to see what it needs. It is never run on a board. */
#include <string.h>

#include "hs_node.h"

static hs_node_t node;
extern volatile uint32_t port_register[8];
volatile uint32_t port_register[8];

static uint32_t millis(void *c) { (void)c; return port_register[0]; }
static void spi(void *c, const uint8_t *tx, uint8_t *rx, size_t n)
{
    (void)c;
    for (size_t i = 0; i < n; i++) {
        port_register[1] = tx[i];
        rx[i] = (uint8_t)port_register[1];
    }
}
static void uart(void *c, const uint8_t *b, size_t n) { (void)c; (void)b; (void)n; }
static void delay(void *c, uint32_t us) { (void)c; port_register[2] = us; }
static void pin(void *c, sn_pin_t p, bool on) { (void)c; port_register[3] = (uint32_t)p + on; }
static uint32_t airtime(void *c, size_t n, bool w) { (void)c; (void)n; return w ? 1295u : 226u; }
static bool busy(void *c) { (void)c; return port_register[4] != 0; }
static bool send(void *c, const uint8_t *b, size_t n, bool w) { (void)c; (void)w; port_register[5] = b[n - 1]; return true; }
static void rx(void *c, sn_rx_mode_t m) { (void)c; port_register[6] = m; }
static uint16_t batt(void *c) { (void)c; return (uint16_t)port_register[7]; }
static int8_t temp(void *c) { (void)c; return 0; }
static bool flash(void *c, uint32_t p, const uint8_t *d) { (void)c; port_register[1] = p + d[0]; return true; }
static bool nr(void *c, void *b, size_t n) { (void)c; memset(b, 0, n); return false; }
static bool nw(void *c, const void *b, size_t n) { (void)c; (void)n; port_register[1] = *(const uint8_t *)b; return true; }
static void dog(void *c) { (void)c; }
static bool sr(void *c, unsigned s, void *b, size_t n) { (void)c; (void)s; memset(b, 0, n); return false; }
static bool sw(void *c, unsigned s, const void *b, size_t n) { (void)c; (void)n; port_register[1] = s + *(const uint8_t *)b; return true; }

static const sn_hal_t HAL = {
    .millis = millis, .adc_spi = spi, .radar_uart_send = uart, .delay_us = delay, .pin_set = pin,
    .radio_airtime_ms = airtime, .radio_busy = busy, .radio_send = send, .radio_rx_mode = rx, .battery_mv = batt,
    .temp_c = temp, .flash_write_page = flash, .flash_pages = 65536, .nvm_read = nr, .nvm_write = nw, .watchdog_kick = dog
};
static const hs_store_t STORE = { 0, sr, sw };

int main(void)
{
    static const hs_cfg_t cfg = { .net = 1, .unit = 7 };
    uint8_t frame[SN_FRAME_LEN] = { 0 };
    hs_node_init(&node, &HAL, &STORE, &cfg);
    for (;;) {
        hs_node_on_sample(&node);
        hs_node_poll(&node);
        hs_node_on_rx(&node, frame, SN_FRAME_LEN);
    }
}

extern uint32_t _estack, _sdata, _edata, _sidata, _sbss, _ebss;
void reset(void)
{
    const uint32_t *from = &_sidata;
    for (uint32_t *p = &_sdata; p < &_edata;) {
        *p++ = *from++;
    }
    for (uint32_t *p = &_sbss; p < &_ebss;) {
        *p++ = 0;
    }
    (void)main();
}
__attribute__((section(".vectors"), used)) static void (*const vectors[2])(void) = { (void (*)(void))&_estack, reset };
