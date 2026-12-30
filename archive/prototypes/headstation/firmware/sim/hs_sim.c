#include "hs_sim.h"

#include <math.h>
#include <string.h>

double sim_uniform(sim_t *s)
{
    s->rng ^= s->rng << 13;
    s->rng ^= s->rng >> 17;
    s->rng ^= s->rng << 5;
    return (double)s->rng / 4294967296.0;
}

double sim_normal(sim_t *s)
{
    const double u = sim_uniform(s) + 1e-12, v = sim_uniform(s);
    return sqrt(-2.0 * log(u)) * cos(6.283185307179586 * v);
}

static uint32_t millis(void *c)
{
    const sim_t *s = c;
    return (uint32_t)s->ms + s->clock_offset;
}

static void adc(void *c, const uint8_t *tx, uint8_t *rx, size_t n)
{
    sim_t *s = c;
    static uint8_t reg[4]; /* only read back at once */
    memset(rx, 0, n);
    if (s->adc_dead) {
        return;
    }
    if (n == 5 && tx[0] == 0x43) {
        memcpy(reg, tx + 1, 4);
        const bool on = (tx[3] & 7u) != 0;
        if (on != s->idac) {
            s->idac = on;
            s->idac_ms = s->ms;
        }
    } else if (n == 5) {
        memcpy(rx + 1, reg, 4);
    } else if (n == 3) {
        int64_t v = s->code;
        const double t = (double)(s->ms - s->idac_ms) / 1000.0;
        if (s->idac) {
            v += s->coil_open ? 8000000 : 614400; /* 375 ohm x 50 uA */
        }
        if (s->idac_ms != 0 && t < 3 && !s->mass_stuck && !s->coil_open) {
            v += (int64_t)((s->idac ? 1 : -1) * 5270000.0 * exp(-15.8 * t) * sin(23.4 * t));
        }
        v = v > 8388607 ? 8388607 : v < -8388608 ? -8388608 : v;
        const uint32_t u = (uint32_t)v & 0xffffffu;
        rx[0] = (uint8_t)(u >> 16);
        rx[1] = (uint8_t)(u >> 8);
        rx[2] = (uint8_t)u;
    }
}

static void uart(void *c, const uint8_t *b, size_t n) { (void)c; (void)b; (void)n; }
static void delay(void *c, uint32_t us) { (void)c; (void)us; }

static void pin(void *c, sn_pin_t p, bool on)
{
    if (p == SN_PIN_ALARM_OUT) {
        ((sim_t *)c)->siren = on;
    }
}

static uint32_t airtime(void *c, size_t n, bool wake)
{
    (void)c;
    (void)n;
    return wake ? 1295u : 226u; /* 28 bytes: sensornode/hardware/calc/airtime.py */
}

static bool busy(void *c)
{
    sim_t *s = c;
    if (s->busy_share > 0) {
        while (s->busy_to <= s->ms) { /* the next frame of somebody else */
            const double len = sim_uniform(s) < 0.3 ? 1295 : 226, mean = 546.7;
            const double gap = -log(sim_uniform(s) + 1e-12) * mean * (1 - s->busy_share) / s->busy_share;
            s->busy_from = s->busy_to + (uint64_t)gap;
            s->busy_to = s->busy_from + (uint64_t)len;
        }
    }
    return s->ms < s->tx_end || (s->ms >= s->busy_from && s->ms < s->busy_to);
}

static bool send(void *c, const uint8_t *b, size_t n, bool wake)
{
    sim_t *s = c;
    sim_frame_t *f = &s->frame[s->frames++ % SIM_FRAMES];
    memcpy(f->b, b, n);
    f->wake = wake;
    f->start_ms = s->ms;
    f->end_ms = s->tx_end = s->ms + airtime(c, n, wake);
    return true;
}

static void rx_mode(void *c, sn_rx_mode_t m) { ((sim_t *)c)->rx = m; }
static uint16_t battery(void *c) { return ((sim_t *)c)->battery_mv; }
static int8_t temp(void *c) { return ((sim_t *)c)->temp_c; }

static bool flash(void *c, uint32_t page, const uint8_t *d)
{
    (void)page;
    (void)d;
    ((sim_t *)c)->pages++;
    return true;
}

static bool nvm_read(void *c, void *b, size_t n)
{
    const sim_t *s = c;
    if (!s->nvm_set || n > sizeof s->nvm) {
        return false;
    }
    memcpy(b, s->nvm, n);
    return true;
}

static bool nvm_write(void *c, const void *b, size_t n)
{
    sim_t *s = c;
    if (n > sizeof s->nvm) {
        return false;
    }
    memcpy(s->nvm, b, n);
    s->nvm_set = true;
    return true;
}

static void kick(void *c) { ((sim_t *)c)->kicks++; }

static bool store_read(void *c, unsigned slot, void *b, size_t n)
{
    const sim_t *s = c;
    if (slot >= HS_DAY_SLOTS || !s->day_set[slot] || n != sizeof(hs_day_t)) {
        return false;
    }
    memcpy(b, &s->day[slot], n);
    return true;
}

static bool store_write(void *c, unsigned slot, const void *b, size_t n)
{
    sim_t *s = c;
    if (slot >= HS_DAY_SLOTS || n != sizeof(hs_day_t)) {
        return false;
    }
    memcpy(&s->day[slot], b, n);
    s->day_set[slot] = true;
    return true;
}

void sim_init(sim_t *s, uint32_t seed)
{
    memset(s, 0, sizeof *s);
    s->rng = seed * 2654435761u + 1u;
    s->rng = s->rng != 0 ? s->rng : 1u;
    s->battery_mv = 3300;
    s->temp_c = -10;
    s->ms = 1000;
    s->hal = (sn_hal_t){ .ctx = s, .millis = millis, .adc_spi = adc, .radar_uart_send = uart, .delay_us = delay,
                         .pin_set = pin, .radio_airtime_ms = airtime, .radio_busy = busy, .radio_send = send,
                         .radio_rx_mode = rx_mode, .battery_mv = battery, .temp_c = temp,
                         .flash_write_page = flash, .flash_pages = 65536, .nvm_read = nvm_read,
                         .nvm_write = nvm_write, .watchdog_kick = kick };
    s->store = (hs_store_t){ s, store_read, store_write };
}
