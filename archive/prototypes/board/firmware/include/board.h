/* The board of board/docs/DESIGN.md: pins, and what each source file offers to the others. */
#ifndef BOARD_H
#define BOARD_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "sn_hal.h"
#ifndef HOST_TEST
#include "wle5.h"
#endif

/* ---- pins: port letter and number as in the pin table of DESIGN.md ---- */
#define PIN_A(n) (n)
#define PIN_B(n) (0x10u + (n))
#define PIN_C(n) (0x20u + (n))

#define PIN_ADC_DRDY PIN_A(0u)
#define PIN_FLASH_CS PIN_A(1u)
#define PIN_SVC_TX PIN_A(2u)
#define PIN_SVC_RX PIN_A(3u)
#define PIN_ADC_CS PIN_A(4u)
#define PIN_SPI_SCK PIN_A(5u)
#define PIN_SPI_MISO PIN_A(6u)
#define PIN_SPI_MOSI PIN_A(7u)
#define PIN_RS485_DE PIN_A(8u)
#define PIN_RADAR_ON PIN_A(9u)
#define PIN_LED_N PIN_A(10u)
#define PIN_RADAR_FAULT PIN_A(15u)
#define PIN_SIREN_ON PIN_B(2u)
#define PIN_VBAT_SENSE PIN_B(3u)
#define PIN_CHG_OFF PIN_B(4u)
#define PIN_CHG_STAT1 PIN_B(5u)
#define PIN_RS485_TX PIN_B(6u)
#define PIN_RS485_RX PIN_B(7u)
#define PIN_BUTTON PIN_B(12u)
/* inside the RAK3172-T, no pad of their own; sources in README.md */
#define PIN_RF_SWITCH_RX PIN_B(8u)
#define PIN_RF_SWITCH_TX PIN_C(13u)

typedef enum { PULL_NONE = 0, PULL_UP = 1, PULL_DOWN = 2 } pull_t;
void pin_out(uint32_t pin, bool level);  /* sets the level first, so there is no glitch */
void pin_in(uint32_t pin, pull_t pull);
void pin_af(uint32_t pin, uint32_t function, pull_t pull);
void pin_analog(uint32_t pin);
void pin_write(uint32_t pin, bool level);
bool pin_read(uint32_t pin);

/* ---- sys.c: clock, time, sleep, watchdog, reason of the last reset ---- */
#define STACK_PATTERN 0xA5A5A5A5u
typedef enum { CRASH_NONE = 0, CRASH_FAULT, CRASH_IRQ, CRASH_MAIN_END, CRASH_FLASH_ECC, RESTART_USER } crash_t;
typedef struct { uint32_t magic, why, pc, cfsr; } crash_note_t;

void sys_init(void);
uint32_t sys_millis(void);
void sys_delay_us(uint32_t us);
uint32_t sys_core_hz(void);              /* the 16 MHz RC oscillator, measured with the crystal */
bool sys_has_crystal(void);
void sys_sleep(bool deep);               /* until the next interrupt; call with interrupts locked */
void sys_kick(void);
uint32_t sys_reset_flags(void);
const crash_note_t *sys_crash(void);
__attribute__((noreturn)) void sys_restart(crash_t why);
__attribute__((noreturn)) void sys_fault(const uint32_t *frame);
uint32_t sys_stack_free(void);
void sys_timer_isr(void);

/* ---- bus.c: SPI1 with converter and flash memory; the sample queue ---- */
typedef struct { uint8_t code[3]; uint32_t ms; } sample_t;
void bus_init(void);
void bus_adc(const uint8_t *tx, uint8_t *rx, size_t n); /* a command to the converter; empties the queue */
void bus_flash(const uint8_t *cmd, size_t n_cmd, const uint8_t *tx, uint8_t *rx, size_t n); /* one CS-low transfer */
bool bus_sample(sample_t *s);            /* oldest waiting sample */
bool bus_sample_waiting(void);
uint32_t bus_samples_lost(void);         /* queue was full */
void adc_ready_isr(void);

/* ---- xflash.c: recordings in the W25Q128 ---- */
#ifndef XF_PAGES
#define XF_PAGES 65536u
#endif
#define XF_SECTOR 16u                    /* pages in one 4 KB sector */
bool xf_init(void);                      /* false: chip does not answer */
uint32_t xf_start(void);                 /* page after the newest recording */
bool xf_write(uint32_t page, const uint8_t *data); /* copies the page and returns */
void xf_poll(void);                      /* one short step of programming, checking or erasing ahead */
bool xf_ready(void);                     /* the chip is not busy inside, so xf_read makes sense */
void xf_read(uint32_t page, uint8_t *data);
void xf_erase_all(void);
typedef struct { uint32_t written, failed, dropped, erased; bool present, erasing_all; } xf_stat_t;
const xf_stat_t *xf_stat(void);

/* ---- nvm.c: small records in the processor's own flash ---- */
#define NVM_ID_LINK 1u
#define NVM_ID_SETTINGS 2u
#define NVM_MAX 48u                      /* bytes in one record */
void nvm_init(void);                     /* before sampling starts: may stop the processor for 25 ms */
bool nvm_get(uint8_t id, void *buf, size_t n);
bool nvm_put(uint8_t id, const void *buf, size_t n);
void nvm_nmi_isr(void);

/* ---- uart.c: radar on USART1, service port on USART2 ---- */
void radar_uart_on(void);
void radar_uart_off(void);               /* pins cannot feed the unpowered RS-485 chip */
bool radar_uart_active(void);
bool radar_uart_byte(uint8_t *b);
void radar_uart_send(const uint8_t *buf, size_t n);
void radar_uart_isr(void);
void console_init(void);
bool console_awake(void);                /* somebody typed in the last minute, or text is leaving */
bool console_byte(uint8_t *b);
size_t console_room(void);
void console_put(const char *text, size_t n);
void console_uart_isr(void);
void console_wake_isr(void);

/* ---- analog.c ---- */
void analog_measure(void);
uint16_t analog_battery_mv(void);
uint16_t analog_supply_mv(void);
int8_t analog_temp_c(void);

/* ---- radio.c ---- */
#define RADIO_MAX 64u
typedef struct { uint8_t data[RADIO_MAX]; uint8_t len; int16_t rssi_dbm; int8_t snr_db; } radio_frame_t;
typedef struct {
    uint32_t sent, received, bad_crc, sniffs, wakes, busy, restarts;
    uint16_t errors;                     /* last answer to Get_Error */
} radio_stat_t;
bool radio_init(uint32_t freq_hz, int8_t power_dbm);
void radio_mode(sn_rx_mode_t mode);
bool radio_busy(void);
bool radio_send(const uint8_t *buf, size_t len, bool wake_preamble);
uint32_t radio_airtime_ms(size_t len, bool wake_preamble);
bool radio_poll(radio_frame_t *f);       /* true: a frame has arrived */
bool radio_event_waiting(void);
bool radio_transmitting(void);
const radio_stat_t *radio_stat(void);
void radio_isr(void);

/* ---- port.c, console.c ---- */
typedef struct {
    uint8_t net, unit, radar, n_units;
    int8_t power_dbm;
    uint8_t set;                         /* 1: somebody has stored settings */
    uint8_t spare[2];
    uint32_t freq_hz;
    uint8_t key[16];
    uint16_t pos_m[8];
} settings_t;
extern settings_t settings;
void settings_default(settings_t *s);
bool settings_key_is_example(const settings_t *s);

void out(const char *format, ...);       /* %s %d %u %x %c, width, leading zeros */
void console_poll(void);
void console_banner(void);
void console_frame(const radio_frame_t *f);
bool console_listening(void);
bool console_busy(void);                 /* a dump is running */

#endif
