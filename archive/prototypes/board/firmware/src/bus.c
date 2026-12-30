/* SPI1, shared by the geophone converter ADS1220 (mode 1) and the flash memory W25Q128 (mode 0).
 *
 * No sample may be lost while the flash memory or the radio is busy. So the interrupt itself
 * fetches each result and puts it into a queue with its time. If the bus is in use at that
 * moment, whoever uses it fetches the result right after its own transfer: the converter
 * keeps a result until the next one, 5.8 ms later, and no transfer takes longer than 0.6 ms. */
#include "board.h"

#define QUEUE 256u /* 1.5 s */

static sample_t queue[QUEUE];
static volatile uint16_t head, tail;
static volatile uint32_t lost;
static volatile bool in_use, owed;

/* ADS1220: data valid on the falling edge, 150 ns per bit at least (data sheet, 6.6) -> 4 MHz.
 * W25Q128: mode 0, 8 MHz. The clock rests low in both modes. */
#define MODE_ADC (SPI_CR1_MSTR | SPI_CR1_SSM | SPI_CR1_SSI | SPI_CR1_CPHA | SPI_CR1_BR(1u))
#define MODE_FLASH (SPI_CR1_MSTR | SPI_CR1_SSM | SPI_CR1_SSI | SPI_CR1_BR(0u))

static void begin(uint32_t mode, uint32_t cs)
{
    SPI_CR1(SPI1_BASE) = mode; /* mode changes only while the SPI is off */
    SPI_CR1(SPI1_BASE) = mode | SPI_CR1_SPE;
    pin_write(cs, false);
}

static uint8_t swap(uint8_t b)
{
    while ((SPI_SR(SPI1_BASE) & SPI_SR_TXE) == 0) {
    }
    SPI_DR8(SPI1_BASE) = b;
    while ((SPI_SR(SPI1_BASE) & SPI_SR_RXNE) == 0) {
    }
    return SPI_DR8(SPI1_BASE);
}

static void end(uint32_t cs)
{
    while ((SPI_SR(SPI1_BASE) & SPI_SR_BSY) != 0) {
    }
    pin_write(cs, true);
    SPI_CR1(SPI1_BASE) = 0;
}

/* Called from the interrupt, or with interrupts locked. */
static void fetch(void)
{
    sample_t s = { .ms = sys_millis() };
    begin(MODE_ADC, PIN_ADC_CS);
    for (int i = 0; i < 3; i++) {
        s.code[i] = swap(0);
    }
    end(PIN_ADC_CS);
    const uint16_t next = (uint16_t)((head + 1u) % QUEUE);
    if (next == tail) {
        lost++;
        return;
    }
    queue[head] = s;
    head = next;
}

void adc_ready_isr(void)
{
    EXTI_PR1 = 1u << PIN_ADC_DRDY;
    if (in_use) {
        owed = true;
    } else {
        fetch();
    }
}

static void take(void)
{
    in_use = true;
    __asm volatile("" ::: "memory");
}

static void give(bool still_wanted)
{
    const uint32_t lock = irq_lock();
    if (owed && still_wanted) {
        fetch();
    }
    owed = false;
    in_use = false;
    irq_unlock(lock);
}

void bus_adc(const uint8_t *tx, uint8_t *rx, size_t n)
{
    take();
    begin(MODE_ADC, PIN_ADC_CS);
    for (size_t i = 0; i < n; i++) {
        rx[i] = swap(tx[i]);
    }
    end(PIN_ADC_CS);
    /* Results from before the command were made with the old settings. */
    const uint32_t lock = irq_lock();
    tail = head;
    irq_unlock(lock);
    give(false);
}

void bus_flash(const uint8_t *cmd, size_t n_cmd, const uint8_t *tx, uint8_t *rx, size_t n)
{
    take();
    begin(MODE_FLASH, PIN_FLASH_CS);
    for (size_t i = 0; i < n_cmd; i++) {
        (void)swap(cmd[i]);
    }
    for (size_t i = 0; i < n; i++) {
        const uint8_t b = swap(tx != NULL ? tx[i] : 0xFFu);
        if (rx != NULL) {
            rx[i] = b;
        }
    }
    end(PIN_FLASH_CS);
    give(true);
}

bool bus_sample(sample_t *s)
{
    if (tail == head) {
        return false;
    }
    *s = queue[tail];
    tail = (uint16_t)((tail + 1u) % QUEUE);
    return true;
}

bool bus_sample_waiting(void) { return tail != head; }
uint32_t bus_samples_lost(void) { return lost; }

void bus_init(void)
{
    pin_out(PIN_ADC_CS, true);
    pin_out(PIN_FLASH_CS, true);
    pin_af(PIN_SPI_SCK, 5u, PULL_NONE); /* AF5: data sheet, table 20 */
    pin_af(PIN_SPI_MOSI, 5u, PULL_NONE);
    pin_af(PIN_SPI_MISO, 5u, PULL_DOWN); /* nobody drives it between transfers */
    RCC_APB2ENR |= RCC_APB2ENR_SPI1;
    (void)RCC_APB2ENR;
    SPI_CR2(SPI1_BASE) = SPI_CR2_DS_8BIT | SPI_CR2_FRXTH;

    pin_in(PIN_ADC_DRDY, PULL_NONE);
    EXTI_FTSR1 |= 1u << PIN_ADC_DRDY; /* port A is the default of SYSCFG_EXTICR1 */
    EXTI_PR1 = 1u << PIN_ADC_DRDY;
    EXTI_IMR1 |= 1u << PIN_ADC_DRDY;
    irq_on(IRQ_EXTI0);
}
