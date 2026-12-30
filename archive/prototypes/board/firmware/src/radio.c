/* The LoRa radio inside the processor (RM0461, section 4). LoRa SF9, 125 kHz, 4/5, 865-868 MHz.
 *
 * What is special about the RAK3172-T (sources in README.md): the 32 MHz oscillator module gets
 * its 3.0 V from the radio; only the strong output RFO_HP is connected; PB8 = 1 connects the
 * antenna to the receiver, PC13 = 1 to the transmitter; the DC-DC parts are fitted.
 *
 * Listening once a second: the radio could do that alone (Set_RxDutyCycle), but RM0461 demands
 * preamble + header < 2 x listening + sleeping time. Our wake-up preamble is longer than one
 * whole cycle, so a sleeper that hears its beginning would give up before the message starts.
 * Therefore the processor, awake 173 times a second anyway, starts a search for LoRa symbols
 * (CAD, 4 symbols = 16 ms) every second. A hit leaves the receiver on for 1.4 s. */
#include <string.h>

#include "board.h"

#define SYMBOL_US 4096u          /* 2^9 / 125 kHz */
#define PREAMBLE_SHORT 8u
#define PREAMBLE_WAKE 269u       /* 1.102 s */
#define SNIFF_EVERY_MS 1000u
#define STAY_MS 1400u            /* the longest frame takes 1.295 s */
#define TX_LIMIT_MS 3000u
#define TICKS(ms) ((ms) * 64u)   /* radio times in 15.625 us */
#define TX_BASE 0x00u
#define RX_BASE 0x80u

enum { /* RM0461, table 33 */
    OP_CLR_IRQ = 0x02, OP_CLR_ERROR = 0x07, OP_CFG_IRQ = 0x08, OP_WRITE_REG = 0x0D, OP_WRITE_BUF = 0x0E,
    OP_GET_IRQ = 0x12, OP_GET_RX_BUF = 0x13, OP_GET_PKT_STATUS = 0x14, OP_GET_ERROR = 0x17,
    OP_READ_REG = 0x1D, OP_READ_BUF = 0x1E, OP_STANDBY = 0x80, OP_RX = 0x82, OP_TX = 0x83,
    OP_SLEEP = 0x84, OP_FREQ = 0x86, OP_CAD_PARAMS = 0x88, OP_CALIBRATE = 0x89, OP_PKT_TYPE = 0x8A,
    OP_MODULATION = 0x8B, OP_PKT_PARAMS = 0x8C, OP_TX_PARAMS = 0x8E, OP_BUF_BASE = 0x8F,
    OP_PA = 0x95, OP_REGULATOR = 0x96, OP_TCXO = 0x97, OP_CAL_IMAGE = 0x98, OP_CAD = 0xC5
};
enum { /* RM0461, table 29 */
    I_TX_DONE = 1 << 0, I_RX_DONE = 1 << 1, I_PREAMBLE = 1 << 2, I_HEADER = 1 << 4, I_HEADER_ERR = 1 << 5,
    I_CRC_ERR = 1 << 6, I_CAD_DONE = 1 << 7, I_CAD_HIT = 1 << 8, I_TIMEOUT = 1 << 9
};
#define I_LINE (I_TX_DONE | I_RX_DONE | I_CRC_ERR | I_CAD_DONE | I_TIMEOUT)
#define I_ALL (I_LINE | I_PREAMBLE | I_HEADER | I_HEADER_ERR | I_CAD_HIT)

typedef enum { DEAD = 0, SLEEPING, STANDBY, SNIFFING, LISTENING, WOKEN, SENDING } state_t;

static state_t state;
static sn_rx_mode_t want = SN_RX_OFF;
static uint32_t state_ms, sniff_ms, retry_ms, signal_ms;
static bool signal_seen;
static volatile bool event;
static uint32_t freq = 866000000u;
static int8_t power = 14;
static radio_stat_t stat;

/* ---- one transfer ---- */

static bool wait_ready(void)
{
    for (uint32_t us = 0; us < 50000u; us += 5u) {
        if ((PWR_SR2 & PWR_SR2_RFBUSYMS) == 0) {
            return true;
        }
        sys_delay_us(5);
    }
    return false;
}

static void select(bool on)
{
    PWR_SUBGHZSPICR = on ? 0 : PWR_SUBGHZSPICR_NSS;
}

static uint8_t swap(uint8_t b)
{
    while ((SPI_SR(SUBGHZSPI_BASE) & SPI_SR_TXE) == 0) {
    }
    SPI_DR8(SUBGHZSPI_BASE) = b;
    while ((SPI_SR(SUBGHZSPI_BASE) & SPI_SR_RXNE) == 0) {
    }
    return SPI_DR8(SUBGHZSPI_BASE);
}

static bool failing; /* the radio did not become ready in time */

static void transfer(const uint8_t *head, size_t n_head, const uint8_t *tx, uint8_t *rx, size_t n)
{
    if (!wait_ready()) {
        failing = true;
        return;
    }
    select(true);
    for (size_t i = 0; i < n_head; i++) {
        (void)swap(head[i]);
    }
    for (size_t i = 0; i < n; i++) {
        const uint8_t b = swap(tx != NULL ? tx[i] : 0);
        if (rx != NULL) {
            rx[i] = b;
        }
    }
    while ((SPI_SR(SUBGHZSPI_BASE) & SPI_SR_BSY) != 0) {
    }
    select(false);
}

static void command(uint8_t op, const uint8_t *p, size_t n) { transfer(&op, 1, p, NULL, n); }
#define COMMAND(op, ...) \
    do { \
        const uint8_t p_[] = { __VA_ARGS__ }; \
        command(op, p_, sizeof p_); \
    } while (0)

static void query(uint8_t op, uint8_t *answer, size_t n) /* the first byte is the status */
{
    const uint8_t head[2] = { op, 0 };
    memset(answer, 0, n);
    transfer(head, 2, NULL, answer, n);
}

static uint8_t reg_read(uint16_t at)
{
    const uint8_t head[4] = { OP_READ_REG, (uint8_t)(at >> 8), (uint8_t)at, 0 };
    uint8_t v = 0;
    transfer(head, 4, NULL, &v, 1);
    return v;
}

static void reg_write(uint16_t at, uint8_t v) { COMMAND(OP_WRITE_REG, (uint8_t)(at >> 8), (uint8_t)at, v); }

static uint16_t irq_status(void)
{
    uint8_t a[2];
    query(OP_GET_IRQ, a, 2);
    return (uint16_t)((a[0] << 8) | a[1]);
}

static void irq_clear(uint16_t w) { COMMAND(OP_CLR_IRQ, (uint8_t)(w >> 8), (uint8_t)w); }

/* ---- states ---- */

typedef enum { ANT_OFF, ANT_RX, ANT_TX } antenna_t;
static void antenna(antenna_t a)
{
    pin_write(PIN_RF_SWITCH_RX, false);
    pin_write(PIN_RF_SWITCH_TX, false);
    if (a != ANT_OFF) {
        pin_write(a == ANT_RX ? PIN_RF_SWITCH_RX : PIN_RF_SWITCH_TX, true);
    }
}

static void enter(state_t s)
{
    state = s;
    state_ms = sys_millis();
    signal_seen = false;
}

void radio_isr(void)
{
    /* The line stays high until the flags are cleared over SPI; the main loop does that. */
    irq_off(IRQ_RADIO);
    event = true;
}

static void rearm(void)
{
    event = false;
    NVIC_ICPR(IRQ_RADIO) = 1u << (IRQ_RADIO % 32u);
    irq_on(IRQ_RADIO);
}

/* Semtech's data sheet, chapter 15, wants these before every frame; sleep may forget them. */
static void packet(uint16_t preamble, uint8_t len)
{
    reg_write(0x0736, reg_read(0x0736) | 0x04); /* normal polarity */
    reg_write(0x0889, reg_read(0x0889) | 0x04); /* better modulation below 500 kHz */
    COMMAND(OP_PKT_PARAMS, (uint8_t)(preamble >> 8), (uint8_t)preamble, 0, len, 1, 0);
}

static void wake_up(void)
{
    if (state == SLEEPING) {
        select(true);
        sys_delay_us(50);
        select(false);
        sys_delay_us(5);
        enter(STANDBY);
    }
}

static void standby(void)
{
    wake_up();
    if (state != STANDBY) {
        COMMAND(OP_STANDBY, 0);
        enter(STANDBY);
    }
    antenna(ANT_OFF);
    irq_clear(I_ALL);
    rearm();
}

static void go_to_sleep(void)
{
    standby();
    COMMAND(OP_SLEEP, 0x04); /* settings are kept */
    sys_delay_us(500); /* it must not be woken earlier */
    enter(SLEEPING);
}

static void receiver_ready(void)
{
    standby();
    /* A receiver that does not know the preamble length must be told the longest. */
    packet(PREAMBLE_WAKE, 0xFF);
    reg_write(0x08AC, 0x96); /* RXGAINCR, 4.10.44: best sensitivity; forgotten in sleep */
    antenna(ANT_RX);
}

static void sniff(void)
{
    const uint32_t stay = TICKS(STAY_MS);
    receiver_ready();
    /* 4 symbols, table 28 for SF9; after a hit stay in reception */
    COMMAND(OP_CAD_PARAMS, 2, 23, 10, 1, (uint8_t)(stay >> 16), (uint8_t)(stay >> 8), (uint8_t)stay);
    command(OP_CAD, NULL, 0);
    enter(SNIFFING);
    stat.sniffs++;
}

static void listen(void)
{
    receiver_ready();
    COMMAND(OP_RX, 0xFF, 0xFF, 0xFF);
    enter(LISTENING);
}

static void follow_wish(void)
{
    if (want == SN_RX_CONTINUOUS) {
        listen();
    } else {
        go_to_sleep();
    }
}

/* ---- start ---- */

/* RM0461, table 27; what is less than the row allows is taken off the power setting. */
static void set_power(int8_t dbm)
{
    const int8_t p = dbm > 22 ? 22 : dbm < 0 ? 0 : dbm;
    static const struct { int8_t dbm; uint8_t duty, hp; } row[] = { { 14, 2, 2 }, { 17, 2, 3 }, { 20, 3, 5 }, { 22, 4, 7 } };
    int i = 0;
    while (row[i].dbm < p) {
        i++;
    }
    COMMAND(OP_PA, row[i].duty, row[i].hp, 0, 1);
    reg_write(0x08E7, 0x38); /* PAOCPR, 4.10.50: 140 mA for the strong output */
    COMMAND(OP_TX_PARAMS, (uint8_t)(22 - (row[i].dbm - p)), 0x04);
}

static bool start(void)
{
    failing = false;
    event = false;
    irq_off(IRQ_RADIO);
    enter(DEAD);
    retry_ms = sys_millis();
    pin_out(PIN_RF_SWITCH_RX, false);
    pin_out(PIN_RF_SWITCH_TX, false);
    RCC_APB3ENR |= RCC_APB3ENR_SUBGHZSPI;
    (void)RCC_APB3ENR;
    SPI_CR1(SUBGHZSPI_BASE) = 0;
    SPI_CR2(SUBGHZSPI_BASE) = SPI_CR2_DS_8BIT | SPI_CR2_FRXTH;
    SPI_CR1(SUBGHZSPI_BASE) = SPI_CR1_MSTR | SPI_CR1_SSM | SPI_CR1_SSI | SPI_CR1_BR(0u); /* 8 MHz */
    SPI_CR1(SUBGHZSPI_BASE) |= SPI_CR1_SPE;

    select(false);
    RCC_CR |= RCC_CR_HSEBYPPWR; /* PB0 becomes the supply of the oscillator module: RM0461, 6.2.1 */
    RCC_CSR |= RCC_CSR_RFRST;
    sys_delay_us(200);
    RCC_CSR &= ~RCC_CSR_RFRST;
    for (int i = 0; i < 100 && (RCC_CSR & RCC_CSR_RFRSTF) != 0; i++) {
        sys_delay_us(10);
    }
    enter(SLEEPING); /* after a reset the radio waits for its first select */
    wake_up();
    if (!wait_ready()) {
        enter(DEAD);
        return false;
    }
    COMMAND(OP_STANDBY, 0);
    reg_write(0x0916, reg_read(0x0916) | 0x40); /* SMPSC0R.CLKDE before the DC-DC converter is used */
    COMMAND(OP_REGULATOR, 1);
    COMMAND(OP_TCXO, 0x06, 0, (uint8_t)(TICKS(5u) >> 8), (uint8_t)TICKS(5u)); /* 3.0 V, ready in 5 ms */
    COMMAND(OP_STANDBY, 1);                     /* oscillator on */
    reg_write(0x0911, 0);                       /* HSEINTRIMR: figure 23 wants 0 with an oscillator module */
    COMMAND(OP_STANDBY, 0);
    COMMAND(OP_CLR_ERROR, 0);                   /* the calibration at power-up had no clock yet */
    COMMAND(OP_CALIBRATE, 0x7F);
    COMMAND(OP_CAL_IMAGE, 0xD7, 0xDB);          /* 863-870 MHz: table 30 */
    COMMAND(OP_PKT_TYPE, 1);
    const uint32_t f = (uint32_t)(((uint64_t)freq << 25) / 32000000u);
    COMMAND(OP_FREQ, (uint8_t)(f >> 24), (uint8_t)(f >> 16), (uint8_t)(f >> 8), (uint8_t)f);
    reg_write(0x08D8, reg_read(0x08D8) | 0x1E); /* clamp of the strong output for a poor antenna match: README.md */
    set_power(power);
    COMMAND(OP_BUF_BASE, TX_BASE, RX_BASE);
    COMMAND(OP_MODULATION, 9, 4, 1, 0);         /* SF9, 125 kHz, 4/5 */
    COMMAND(OP_WRITE_REG, 0x07, 0x40, 0x14, 0x24); /* LSYNCR: private network */
    COMMAND(OP_CFG_IRQ, I_ALL >> 8, I_ALL & 0xFF, I_LINE >> 8, I_LINE & 0xFF, 0, 0, 0, 0);
    EXTI_IMR2 |= EXTI_IMR2_RADIO;
    uint8_t e[2];
    query(OP_GET_ERROR, e, 2);
    stat.errors = (uint16_t)((e[0] << 8) | e[1]);
    if (failing || (stat.errors & 0x7Fu) != 0) {
        enter(DEAD);
        return false;
    }
    enter(STANDBY);
    follow_wish();
    return true;
}

bool radio_init(uint32_t freq_hz, int8_t power_dbm)
{
    freq = freq_hz;
    power = power_dbm;
    want = SN_RX_OFF;
    return start();
}

/* ---- what the unit asks for ---- */

/* LoRa time on air: Semtech SX1261/2 data sheet, 6.1.4, for SF9, 4/5, header and check sum. */
uint32_t radio_airtime_ms(size_t len, bool wake_preamble)
{
    const uint32_t bits = 8u * (uint32_t)len + 44u - 36u;
    const uint32_t body = 8u + (bits + 35u) / 36u * 5u;
    const uint32_t quarter = 4u * ((wake_preamble ? PREAMBLE_WAKE : PREAMBLE_SHORT) + body) + 17u;
    return (quarter * (SYMBOL_US / 4u) + 999u) / 1000u;
}

void radio_mode(sn_rx_mode_t mode)
{
    want = mode;
    if (mode == SN_RX_DUTY) {
        sniff_ms = sys_millis();
    }
    if (state == SLEEPING || state == LISTENING || state == STANDBY) {
        follow_wish();
    }
}

/* In reception a signal shows in the flags, without disturbing the reception. Otherwise search
 * for LoRa symbols; a hit leaves the receiver on, so that the message is not lost. */
bool radio_busy(void)
{
    if (state == SENDING || state == WOKEN) {
        stat.busy++;
        return true;
    }
    if (state == LISTENING) {
        const uint16_t f = irq_status();
        if ((f & (I_PREAMBLE | I_HEADER)) == 0) {
            return false;
        }
        const uint32_t now = sys_millis();
        if (!signal_seen) {
            signal_seen = true;
            signal_ms = now;
        }
        if (now - signal_ms > STAY_MS) { /* nothing came of it */
            signal_seen = false;
            irq_clear(I_PREAMBLE | I_HEADER);
            return false;
        }
        stat.busy++;
        return true;
    }
    if (state == DEAD) {
        return false; /* radio_send will say no */
    }
    if (state != SNIFFING) {
        sniff();
    }
    for (int i = 0; i < 80 && !event; i++) {
        sys_delay_us(500);
    }
    const uint16_t f = irq_status();
    irq_clear(I_CAD_DONE | I_CAD_HIT);
    rearm();
    if ((f & I_CAD_HIT) != 0) {
        enter(WOKEN);
        stat.wakes++;
        stat.busy++;
        return true;
    }
    standby();
    return false;
}

bool radio_send(const uint8_t *buf, size_t len, bool wake_preamble)
{
    if (state == DEAD || state == SENDING || len == 0 || len > RX_BASE) {
        return false;
    }
    standby();
    packet(wake_preamble ? PREAMBLE_WAKE : PREAMBLE_SHORT, (uint8_t)len);
    const uint8_t head[2] = { OP_WRITE_BUF, TX_BASE };
    transfer(head, 2, buf, NULL, len);
    antenna(ANT_TX);
    const uint32_t limit = TICKS(TX_LIMIT_MS);
    COMMAND(OP_TX, (uint8_t)(limit >> 16), (uint8_t)(limit >> 8), (uint8_t)limit);
    enter(SENDING);
    return !failing;
}

static bool read_frame(radio_frame_t *f)
{
    uint8_t a[3];
    query(OP_GET_RX_BUF, a, 2);
    if (a[0] == 0 || a[0] > RADIO_MAX) {
        return false;
    }
    f->len = a[0];
    const uint8_t head[3] = { OP_READ_BUF, a[1], 0 };
    transfer(head, 3, NULL, f->data, f->len);
    query(OP_GET_PKT_STATUS, a, 3);
    f->rssi_dbm = (int16_t)(-(int16_t)a[0] / 2);
    f->snr_db = (int8_t)((int8_t)a[1] / 4);
    return true;
}

static bool on_event(radio_frame_t *f)
{
    bool got = false;
    const uint16_t flags = irq_status();
    irq_clear(flags);
    rearm();
    if (state == SENDING && (flags & (I_TX_DONE | I_TIMEOUT)) != 0) {
        stat.sent += (flags & I_TX_DONE) != 0 ? 1u : 0u;
        enter(STANDBY); /* the radio went there by itself */
        antenna(ANT_OFF);
    } else if (state == SNIFFING && (flags & I_CAD_DONE) != 0) {
        if ((flags & I_CAD_HIT) != 0) {
            enter(WOKEN);
            stat.wakes++;
        } else {
            enter(STANDBY);
        }
    } else if (state == LISTENING || state == WOKEN) {
        signal_seen = false;
        if ((flags & I_CRC_ERR) != 0) {
            stat.bad_crc++;
        } else if ((flags & I_RX_DONE) != 0) {
            got = read_frame(f);
            stat.received += got ? 1u : 0u;
        }
        if (state == WOKEN && (flags & (I_RX_DONE | I_CRC_ERR | I_TIMEOUT)) != 0) {
            enter(STANDBY);
        }
    }
    return got;
}

bool radio_poll(radio_frame_t *f)
{
    bool got = false;
    const uint32_t now = sys_millis();
    if (event && state != DEAD) {
        got = on_event(f);
    }
    if (state == STANDBY) {
        follow_wish();
    }
    if (want == SN_RX_DUTY && (int32_t)(now - sniff_ms) >= 0) {
        sniff_ms = now - sniff_ms > SNIFF_EVERY_MS ? now + SNIFF_EVERY_MS : sniff_ms + SNIFF_EVERY_MS;
        if (state == SLEEPING) {
            sniff();
        }
    }
    const uint32_t limit = state == SENDING ? TX_LIMIT_MS + 500u : state == SNIFFING ? 200u : STAY_MS + 500u;
    const bool stuck = (state == SENDING || state == SNIFFING || state == WOKEN) && sys_millis() - state_ms > limit;
    if (stuck || (failing && state != DEAD) || (state == DEAD && now - retry_ms > 60000u)) {
        stat.restarts++;
        (void)start();
    }
    return got;
}

bool radio_event_waiting(void) { return event || state == STANDBY; }
bool radio_transmitting(void) { return state == SENDING; }
const radio_stat_t *radio_stat(void) { return &stat; }
