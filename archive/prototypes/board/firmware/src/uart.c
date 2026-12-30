/* Serial ports, both 115200 8N1: USART1 to the radar (RS-485), USART2 service port. */
#include "board.h"

#define BAUD 115200u
#define AWAKE_MS 60000u

/* A ring that one side fills and the other empties. */
typedef struct { volatile uint16_t head, tail; } ring_t;
#define RADAR_N 128u
#define CON_RX_N 128u
#define CON_TX_N 2048u

static uint8_t radar_buf[RADAR_N], rx_buf[CON_RX_N], tx_buf[CON_TX_N];
static ring_t radar, rx, tx;
static bool radar_on;
static volatile bool wake_edge;
static uint32_t typed_ms;
static bool awake;

static void start(uint32_t port, uint32_t irq)
{
    USART_CR1(port) = 0;
    USART_BRR(port) = (sys_core_hz() + BAUD / 2u) / BAUD;
    USART_CR1(port) = USART_CR1_TE | USART_CR1_RE | USART_CR1_RXNEIE | USART_CR1_UE;
    irq_on(irq);
}

static void receive(uint32_t port, uint8_t *buf, uint32_t n, ring_t *r)
{
    const uint32_t s = USART_ISR(port);
    if ((s & USART_ISR_RXNE) != 0) {
        const uint8_t b = (uint8_t)USART_RDR(port);
        const uint16_t next = (uint16_t)((r->head + 1u) % n);
        if (next != r->tail) {
            buf[r->head] = b;
            r->head = next;
        }
    }
    if ((s & (USART_ISR_ORE | USART_ISR_FE | USART_ISR_NE)) != 0) {
        USART_ICR(port) = USART_ISR_ORE | USART_ISR_FE | USART_ISR_NE; /* same bit places */
    }
}

/* ---- radar ---- */

void radar_uart_on(void)
{
    RCC_APB2ENR |= RCC_APB2ENR_USART1;
    (void)RCC_APB2ENR;
    pin_out(PIN_RS485_DE, false);
    pin_af(PIN_RS485_TX, 7u, PULL_NONE);
    pin_af(PIN_RS485_RX, 7u, PULL_UP);
    radar.head = radar.tail = 0;
    start(USART1_BASE, IRQ_USART1);
    radar_on = true;
}

void radar_uart_off(void)
{
    irq_off(IRQ_USART1);
    if (radar_on) {
        USART_CR1(USART1_BASE) = 0;
        RCC_APB2ENR &= ~RCC_APB2ENR_USART1;
    }
    radar_on = false;
    pin_out(PIN_RS485_DE, false);
    pin_out(PIN_RS485_TX, false);
    pin_analog(PIN_RS485_RX);
}

bool radar_uart_active(void) { return radar_on; }

bool radar_uart_byte(uint8_t *b)
{
    if (radar.tail == radar.head) {
        return false;
    }
    *b = radar_buf[radar.tail];
    radar.tail = (uint16_t)((radar.tail + 1u) % RADAR_N);
    return true;
}

/* Only radars that must be asked need this: 8 bytes, 0.7 ms. */
void radar_uart_send(const uint8_t *buf, size_t n)
{
    if (!radar_on) {
        return;
    }
    pin_write(PIN_RS485_DE, true);
    for (size_t i = 0; i < n; i++) {
        while ((USART_ISR(USART1_BASE) & USART_ISR_TXE) == 0) {
        }
        USART_TDR(USART1_BASE) = buf[i];
    }
    while ((USART_ISR(USART1_BASE) & USART_ISR_TC) == 0) {
    }
    pin_write(PIN_RS485_DE, false);
}

void radar_uart_isr(void) { receive(USART1_BASE, radar_buf, RADAR_N, &radar); }

/* ---- service port ---- */

/* The port sleeps with the processor. The first character only wakes it (falling edge on the
 * pin) and is usually lost; after that it stays awake for a minute after the last one. */
void console_init(void)
{
    RCC_APB1ENR1 |= RCC_APB1ENR1_USART2;
    (void)RCC_APB1ENR1;
    pin_af(PIN_SVC_TX, 7u, PULL_NONE);
    pin_af(PIN_SVC_RX, 7u, PULL_UP);
    start(USART2_BASE, IRQ_USART2);
    EXTI_FTSR1 |= 1u << PIN_SVC_RX;
    EXTI_IMR1 |= 1u << PIN_SVC_RX;
    irq_on(IRQ_EXTI3);
    typed_ms = sys_millis();
    awake = true;
}

void console_wake_isr(void)
{
    EXTI_IMR1 &= ~(1u << PIN_SVC_RX); /* armed again before the next sleep */
    EXTI_PR1 = 1u << PIN_SVC_RX;
    wake_edge = true;
}

bool console_awake(void)
{
    if (wake_edge) {
        wake_edge = false;
        typed_ms = sys_millis();
        awake = true;
    }
    if (awake && sys_millis() - typed_ms > AWAKE_MS) {
        awake = false;
    }
    const bool leaving = tx.head != tx.tail || (USART_ISR(USART2_BASE) & USART_ISR_TC) == 0;
    if (!awake && !leaving) {
        EXTI_PR1 = 1u << PIN_SVC_RX;
        EXTI_IMR1 |= 1u << PIN_SVC_RX;
    }
    return awake || leaving;
}

bool console_byte(uint8_t *b)
{
    if (rx.tail == rx.head) {
        return false;
    }
    *b = rx_buf[rx.tail];
    rx.tail = (uint16_t)((rx.tail + 1u) % CON_RX_N);
    typed_ms = sys_millis();
    awake = true;
    return true;
}

size_t console_room(void) { return (size_t)((tx.tail + CON_TX_N - tx.head - 1u) % CON_TX_N); }

/* Never waits: text that does not fit is cut off. */
void console_put(const char *text, size_t n)
{
    const size_t room = console_room();
    n = n < room ? n : room;
    for (size_t i = 0; i < n; i++) {
        tx_buf[tx.head] = (uint8_t)text[i];
        tx.head = (uint16_t)((tx.head + 1u) % CON_TX_N);
    }
    if (n > 0) {
        const uint32_t lock = irq_lock();
        USART_CR1(USART2_BASE) |= USART_CR1_TXEIE;
        irq_unlock(lock);
    }
}

void console_uart_isr(void)
{
    receive(USART2_BASE, rx_buf, CON_RX_N, &rx);
    if ((USART_CR1(USART2_BASE) & USART_CR1_TXEIE) != 0 && (USART_ISR(USART2_BASE) & USART_ISR_TXE) != 0) {
        if (tx.tail == tx.head) {
            USART_CR1(USART2_BASE) &= ~USART_CR1_TXEIE;
        } else {
            USART_TDR(USART2_BASE) = tx_buf[tx.tail];
            tx.tail = (uint16_t)((tx.tail + 1u) % CON_TX_N);
        }
    }
}
