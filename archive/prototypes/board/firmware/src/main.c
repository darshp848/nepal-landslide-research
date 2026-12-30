/* Ties the unit (sensornode/firmware/src) to the board.
 *
 * The functions of sn_node must never interrupt each other. So interrupts only fill queues, and
 * everything of the unit runs in the one loop below. */
#include <string.h>

#include "board.h"
#include "sn_node.h"

sn_node_t node;
settings_t settings;

static sn_hal_t hal;
static sample_t sample;           /* the one that sn_node_on_sample is about to read */
static bool in_sample;
static bool flash_ok;

#define HOT_C 50                  /* LiFePO4 cells are not charged above this... */
#define COOL_C 45                 /* ...until it is cooler again */
#define CHARGER_PULSE_MS 6500u    /* looked at once a second: 7 s */
#define POLL_MS 20u

/* ---- settings ---- */

static const char example_key[17] = "EXAMPLE-KEY-0000";

void settings_default(settings_t *s)
{
    memset(s, 0, sizeof *s);
    s->net = 1;
    s->unit = 1;
    s->radar = SN_RADAR_LD2413;
    s->freq_hz = 866000000u;
    s->power_dbm = 14;
    memcpy(s->key, example_key, 16);
    s->n_units = 3;
    s->pos_m[1] = 1000;
    s->pos_m[2] = 2000;
}

bool settings_key_is_example(const settings_t *s) { return memcmp(s->key, example_key, 16) == 0; }

static void settings_load(void)
{
    if (!nvm_get(NVM_ID_SETTINGS, &settings, sizeof settings) || settings.unit < 1u || settings.unit > 8u ||
        settings.n_units < 1u || settings.n_units > 8u) {
        settings_default(&settings);
    }
}

/* ---- the table that the unit calls ---- */

static uint32_t hal_millis(void *ctx)
{
    (void)ctx;
    return in_sample ? sample.ms : sys_millis(); /* a sample keeps the time at which it was taken */
}

static void hal_adc_spi(void *ctx, const uint8_t *tx, uint8_t *rx, size_t n)
{
    (void)ctx;
    if (in_sample && n == 3 && tx[0] == 0) {
        memcpy(rx, sample.code, 3); /* the interrupt has fetched it already */
    } else {
        bus_adc(tx, rx, n);
    }
}

static void hal_radar_send(void *ctx, const uint8_t *buf, size_t n)
{
    (void)ctx;
    radar_uart_send(buf, n);
}

static void hal_delay(void *ctx, uint32_t us)
{
    (void)ctx;
    sys_delay_us(us);
}

static void hal_pin(void *ctx, sn_pin_t pin, bool on)
{
    (void)ctx;
    if (pin == SN_PIN_ALARM_OUT) {
        pin_write(PIN_SIREN_ON, on);
    } else if (on) {
        pin_write(PIN_RADAR_ON, true);
        radar_uart_on();
    } else {
        radar_uart_off(); /* first the pins, or they would feed the switched-off chip */
        pin_write(PIN_RADAR_ON, false);
    }
}

static uint32_t hal_airtime(void *ctx, size_t len, bool wake)
{
    (void)ctx;
    return radio_airtime_ms(len, wake);
}

static bool hal_busy(void *ctx)
{
    (void)ctx;
    return radio_busy();
}

static bool hal_send(void *ctx, const uint8_t *buf, size_t len, bool wake)
{
    (void)ctx;
    return radio_send(buf, len, wake);
}

static void hal_rx_mode(void *ctx, sn_rx_mode_t mode)
{
    (void)ctx;
    radio_mode(console_listening() ? SN_RX_CONTINUOUS : mode);
}

static uint16_t hal_battery(void *ctx)
{
    (void)ctx;
    return analog_battery_mv();
}

static int8_t hal_temp(void *ctx)
{
    (void)ctx;
    return analog_temp_c();
}

static bool hal_flash(void *ctx, uint32_t page, const uint8_t *data)
{
    (void)ctx;
    if (!xf_write(page, data)) {
        return false;
    }
    /* After an empty battery the unit starts itself again without a reset and reads this anew. */
    hal.flash_start = (page + 1u) % XF_PAGES;
    return true;
}

static bool hal_nvm_read(void *ctx, void *buf, size_t n)
{
    (void)ctx;
    return nvm_get(NVM_ID_LINK, buf, n);
}

static bool hal_nvm_write(void *ctx, const void *buf, size_t n)
{
    (void)ctx;
    return nvm_put(NVM_ID_LINK, buf, n);
}

static void hal_kick(void *ctx)
{
    (void)ctx;
    sys_kick();
}

uint32_t port_flash_next(void) { return hal.flash_start; }

/* ---- charger ---- */

/* BQ25185, table 6-2: STAT1 low means a fault. CHG_OFF high for 10 ms every 7 s helps twice:
 *  - it clears the 6 h charge timer; 0.5 A need 36 h to fill 18 Ah, so that does run out;
 *  - it restarts the 10 s of the "off button" (6.3.8). A shorted thermistor wire looks like that
 *    button, and the chip would switch the whole unit off as soon as the sun goes. */
static void charger_second(uint32_t now)
{
    static bool hot, pulsed;
    static uint32_t pulse_ms;
    const int8_t c = analog_temp_c();
    hot = c >= HOT_C || (hot && c > COOL_C);
    pin_write(PIN_CHG_OFF, hot);
    if (!hot && !pin_read(PIN_CHG_STAT1) && (!pulsed || now - pulse_ms >= CHARGER_PULSE_MS)) {
        pulsed = true;
        pulse_ms = now;
        pin_write(PIN_CHG_OFF, true);
        sys_delay_us(10000); /* samples go on arriving by interrupt */
        pin_write(PIN_CHG_OFF, false);
    }
}

/* ---- radar supply ---- */

static bool overload;

/* U4 also reports the 30 ms in which it fills the capacitors: look only after 100 ms. The radar
 * is on for a few seconds a minute, so the last answer is kept while it is off. */
static void radar_supply_poll(void)
{
    static uint32_t on_ms;
    static bool was_on;
    const bool on = radar_uart_active();
    if (on && !was_on) {
        on_ms = sys_millis();
    }
    was_on = on;
    if (on && sys_millis() - on_ms >= 100u) {
        overload = !pin_read(PIN_RADAR_FAULT);
    }
}

bool port_radar_overload(void) { return overload; }

/* ---- button and lamp ---- */

static bool testing;

/* The same as the command "self test" by radio, minus the radio. There is no function for it in
 * sn_node.h, so the port sets the wish itself; see RESULTS.md. */
void port_selftest(void)
{
    testing = true;
    if ((node.faults & SN_FAULT_ADC) != 0) {
        node.test_left = 2;
        node.test_due_ms = node.now;
    } else {
        node.test_wanted = true;
        node.coil_due_ms = node.now;
    }
}

/* Lamp: on while the button is down and during the test; then 3 slow blinks = good, 10 fast = not. */
static void button_poll(uint32_t now)
{
    static uint32_t down_ms, blink_ms;
    static uint8_t blinks, half;
    static bool was_down, taken;
    const bool down = !pin_read(PIN_BUTTON);
    if (down && !was_down) {
        down_ms = now;
        taken = false;
    }
    was_down = down;
    if (down && !taken && now - down_ms >= 50u) {
        taken = true;
        port_selftest();
    }
    if (testing && !node.test_wanted) {
        testing = false;
        half = node.faults == 0 ? 10u : 3u; /* tenths of a second */
        blinks = node.faults == 0 ? 6u : 20u;
        blink_ms = now;
    }
    if (blinks > 0 && now - blink_ms >= half * 100u) {
        blinks--;
        blink_ms = now;
    }
    pin_write(PIN_LED_N, !(down || testing || (blinks & 1u) != 0));
}

/* ---- start and loop ---- */

static void pins_first(void)
{
    RCC_AHB2ENR |= RCC_AHB2ENR_GPIOA | RCC_AHB2ENR_GPIOB | RCC_AHB2ENR_GPIOC;
    (void)RCC_AHB2ENR;
    pin_out(PIN_SIREN_ON, false);
    pin_out(PIN_RADAR_ON, false);
    pin_out(PIN_CHG_OFF, false);
    pin_out(PIN_LED_N, true);
    pin_out(PIN_ADC_CS, true);
    pin_out(PIN_FLASH_CS, true);
    radar_uart_off();
    pin_in(PIN_RADAR_FAULT, PULL_NONE); /* R12 pulls it up */
    pin_in(PIN_CHG_STAT1, PULL_UP);
    pin_in(PIN_BUTTON, PULL_UP);
}

static void unit_start(void)
{
    sn_cfg_t cfg;
    sn_cfg_default(&cfg, settings.unit);
    cfg.net = settings.net;
    memcpy(cfg.key, settings.key, 16);
    cfg.radar = settings.radar == SN_RADAR_LD2413 ? SN_RADAR_LD2413 : SN_RADAR_SEN0676;
    cfg.level.max_mm = sn_radar_max_mm(cfg.radar);
    cfg.vote.n_units = settings.n_units;
    memcpy(cfg.vote.pos_m, settings.pos_m, sizeof cfg.vote.pos_m);
    hal = (sn_hal_t){
        .millis = hal_millis, .adc_spi = hal_adc_spi, .radar_uart_send = hal_radar_send, .delay_us = hal_delay,
        .pin_set = hal_pin, .radio_airtime_ms = hal_airtime, .radio_busy = hal_busy, .radio_send = hal_send,
        .radio_rx_mode = hal_rx_mode, .battery_mv = hal_battery, .temp_c = hal_temp, .flash_write_page = hal_flash,
        .flash_pages = XF_PAGES, .flash_start = xf_start(), .nvm_read = hal_nvm_read, .nvm_write = hal_nvm_write,
        .watchdog_kick = hal_kick
    };
    sn_node_init(&node, &hal, &cfg);
}

int main(void)
{
    static radio_frame_t frame;
    uint32_t polled_ms, second_ms;

    pins_first();
    sys_init();
    nvm_init();
    settings_load();
    console_init();
    bus_init();
    flash_ok = xf_init();
    sys_kick();
    analog_measure();
    (void)radio_init(settings.freq_hz, settings.power_dbm);
    unit_start();
    console_banner();
    polled_ms = second_ms = sys_millis();

    for (;;) {
        while (bus_sample(&sample)) {
            in_sample = true;
            sn_node_on_sample(&node);
            in_sample = false;
        }
        for (uint8_t b; radar_uart_byte(&b);) {
            sn_node_on_radar_byte(&node, b);
        }
        if (radio_poll(&frame)) {
            console_frame(&frame);
            sn_node_on_rx(&node, frame.data, frame.len);
        }
        const uint32_t now = sys_millis();
        if (now - polled_ms >= POLL_MS) {
            polled_ms = now;
            node.rec.failed = node.rec.failed || !flash_ok; /* say it now, not at the first event */
            sn_node_poll(&node);
            button_poll(now);
            radar_supply_poll();
        }
        if (now - second_ms >= 1000u && !radio_transmitting()) { /* the transmitter pulls the battery down */
            second_ms = now;
            analog_measure();
            charger_second(now);
        }
        const bool erasing = xf_stat()->erasing_all;
        xf_poll();
        if (erasing && !xf_stat()->erasing_all) { /* everything deleted: the recorder begins again as well */
            hal.flash_start = node.rec.next_page = xf_start();
        }
        console_poll();

        const bool deep = !console_awake() && !radar_uart_active();
        const uint32_t lock = irq_lock();
        if (!bus_sample_waiting() && !radio_event_waiting()) {
            sys_sleep(deep); /* an interrupt that came in since irq_lock ends the sleep at once */
        }
        irq_unlock(lock);
    }
}
