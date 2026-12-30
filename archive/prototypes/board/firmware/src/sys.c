/* Clock, time, sleep, watchdog, reason of the last reset.
 *
 * One clock for everything: the 16 MHz RC oscillator HSI16. It starts in a few us after a
 * Stop and needs no flash wait states. Time comes from the 32.768 kHz crystal through
 * LPTIM1, which goes on counting in Stop mode. */
#include "board.h"

#define TICK_MS_25 819u           /* 25 ms: the unit wants to be polled 40 times a second */
#define CRASH_MAGIC 0x43525348u
#define NOMINAL_HZ 16000000u

static bool crystal;
static uint64_t ticks;
static uint16_t last_cnt;
static uint32_t reset_flags;
static uint32_t core_hz = NOMINAL_HZ;
static crash_note_t crash;
__attribute__((section(".noinit"))) static crash_note_t crash_kept;

extern uint32_t _end, _estack;

/* The counter runs on another clock than the bus: RM0461 wants two equal readings. */
static uint16_t lptim_count(void)
{
    uint32_t a = LPTIM1_CNT, b;
    while ((b = LPTIM1_CNT) != a) {
        a = b;
    }
    return (uint16_t)a;
}

/* Extends the 16-bit counter. The timer interrupt calls this every 25 ms; it must run at
 * least every 2 s. Interrupts are never locked that long. */
static uint64_t now_ticks(void)
{
    const uint32_t lock = irq_lock();
    const uint16_t c = lptim_count();
    ticks += (uint16_t)(c - last_cnt);
    last_cnt = c;
    const uint64_t t = ticks;
    irq_unlock(lock);
    return t;
}

uint32_t sys_millis(void)
{
    const uint64_t t = now_ticks() * 1000u;
    return (uint32_t)(crystal ? t >> 15 : t / 32000u);
}

void sys_timer_isr(void)
{
    if ((LPTIM1_ISR & LPTIM_CMPM) != 0) {
        LPTIM1_ICR = LPTIM_CMPM;
        if ((LPTIM1_ISR & LPTIM_CMPOK) != 0) { /* else the last write is still on its way */
            LPTIM1_ICR = LPTIM_CMPOK;
            const uint32_t next = (LPTIM1_CMP + TICK_MS_25) & 0xFFFFu;
            LPTIM1_CMP = next == 0xFFFFu ? 0xFFFEu : next; /* must stay below ARR */
        }
    }
    (void)now_ticks();
}

void sys_delay_us(uint32_t us)
{
    uint32_t left = us * (NOMINAL_HZ / 1000000u), at = SYST_CVR;
    while (left > 0) {
        const uint32_t c = SYST_CVR, d = (at - c) & 0xFFFFFFu;
        at = c;
        left = d >= left ? 0 : left - d;
    }
}

/* HSI16 may be 3 % off in the cold (data sheet, table 62), too much for a serial port.
 * Count its cycles during 256 ticks of the crystal, 7.8 ms. */
uint32_t sys_core_hz(void)
{
    if (!crystal) {
        return NOMINAL_HZ;
    }
    uint32_t at[2];
    uint16_t c = lptim_count();
    for (int i = 0; i < 2; i++) {
        const uint16_t goal = i == 0 ? (uint16_t)(c + 2u) : (uint16_t)(c + 256u);
        while ((int16_t)(lptim_count() - (uint16_t)(goal - 1u)) < 0) {
        }
        const uint32_t lock = irq_lock(); /* the last tick undisturbed */
        while ((int16_t)(lptim_count() - goal) < 0) {
        }
        at[i] = SYST_CVR;
        c = lptim_count();
        irq_unlock(lock);
        if (c != goal) {
            return core_hz; /* an interrupt came in between: keep the last good value */
        }
    }
    const uint32_t hz = ((at[0] - at[1]) & 0xFFFFFFu) * (32768u / 256u);
    if (hz > NOMINAL_HZ / 100u * 94u && hz < NOMINAL_HZ / 100u * 106u) {
        core_hz = hz;
    }
    return core_hz;
}

static void clock_init(void)
{
    RCC_CR |= RCC_CR_HSION;
    while ((RCC_CR & RCC_CR_HSIRDY) == 0) {
    }
    FLASH_ACR &= ~FLASH_ACR_LATENCY_MASK; /* 0 wait states up to 18 MHz: RM0461, table 5 */
    RCC_CFGR = (RCC_CFGR & ~3u) | RCC_CFGR_SW_HSI | RCC_CFGR_STOPWUCK_HSI;
    while ((RCC_CFGR & (3u << 2)) != RCC_CFGR_SWS_HSI) {
    }
    RCC_AHB2ENR |= RCC_AHB2ENR_GPIOA | RCC_AHB2ENR_GPIOB | RCC_AHB2ENR_GPIOC | RCC_AHB2ENR_GPIOH;
    (void)RCC_AHB2ENR;

    SYST_RVR = 0xFFFFFFu;
    SYST_CVR = 0;
    SYST_CSR = 5u; /* processor clock, no interrupt */

    RCC_CSR |= RCC_CSR_LSION;
    while ((RCC_CSR & RCC_CSR_LSIRDY) == 0) {
    }
}

static void time_init(void)
{
    PWR_CR1 |= PWR_CR1_DBP; /* the crystal belongs to the backup domain */
    while ((PWR_CR1 & PWR_CR1_DBP) == 0) {
    }
    RCC_BDCR |= RCC_BDCR_LSEON; /* lowest drive, as the module maker does */
    crystal = false;
    for (uint32_t ms = 0; ms < 5000u && !crystal; ms++) { /* typical start: 2 s when cold */
        crystal = (RCC_BDCR & RCC_BDCR_LSERDY) != 0;
        if (!crystal) {
            sys_delay_us(1000);
            sys_kick();
        }
    }
    if (crystal) {
        RCC_BDCR |= RCC_BDCR_LSESYSEN;
        while ((RCC_BDCR & RCC_BDCR_LSESYSRDY) == 0) {
        }
    }
    RCC_CCIPR = (RCC_CCIPR & ~RCC_CCIPR_LPTIM1_MASK) |
                (crystal ? RCC_CCIPR_LPTIM1_LSE : RCC_CCIPR_LPTIM1_LSI);
    RCC_APB1ENR1 |= RCC_APB1ENR1_LPTIM1;
    (void)RCC_APB1ENR1;
    LPTIM1_CFGR = 0;
    LPTIM1_IER = LPTIM_CMPM; /* only while the timer is off */
    LPTIM1_CR = LPTIM_CR_ENABLE;
    LPTIM1_ARR = 0xFFFFu;
    while ((LPTIM1_ISR & LPTIM_ARROK) == 0) {
    }
    LPTIM1_CMP = TICK_MS_25;
    while ((LPTIM1_ISR & LPTIM_CMPOK) == 0) {
    }
    LPTIM1_CR = LPTIM_CR_ENABLE | LPTIM_CR_CNTSTRT;
    EXTI_IMR1 |= EXTI_IMR1_LPTIM1;
    irq_on(IRQ_LPTIM1);
}

static void watchdog_init(void)
{
    IWDG_KR = 0xCCCCu;
    IWDG_KR = 0x5555u;
    IWDG_PR = 6u;     /* 32 kHz / 256 */
    IWDG_RLR = 1000u; /* 8 s */
    while (IWDG_SR != 0) {
    }
    IWDG_KR = 0xAAAAu;
}

void sys_kick(void)
{
    IWDG_KR = 0xAAAAu;
}

void sys_init(void)
{
    SCB_VTOR = 0x08000000u;
    reset_flags = RCC_CSR;
    RCC_CSR |= RCC_CSR_RMVF;
    RCC_CSR &= ~RCC_CSR_RMVF;
    if (crash_kept.magic == CRASH_MAGIC) {
        crash = crash_kept;
    }
    crash_kept.magic = 0;
    for (uint32_t i = 0; i < 62u; i++) {
        NVIC_IPR(i) = 0x40u;
    }
    NVIC_IPR(IRQ_EXTI0) = 0x20u; /* samples come first */
    clock_init();
    watchdog_init();
    time_init();
}

bool sys_has_crystal(void) { return crystal; }
uint32_t sys_reset_flags(void) { return reset_flags; }
const crash_note_t *sys_crash(void) { return &crash; }

/* Stop 1 keeps all registers and the RAM. Stop 2 would save another 2 to 3 uA, but it forgets
 * the settings of SPI, serial ports and converter (RM0461, 5.4.9), 200 times a second. */
void sys_sleep(bool deep)
{
    if (deep) {
        PWR_CR1 = (PWR_CR1 & ~PWR_CR1_LPMS_MASK) | PWR_CR1_LPMS_STOP1;
        SCB_SCR |= SCB_SCR_SLEEPDEEP;
    } else {
        SCB_SCR &= ~SCB_SCR_SLEEPDEEP;
    }
    __asm volatile("dsb\n wfi\n isb" ::: "memory");
}

__attribute__((noreturn)) static void restart_at(crash_t why, uint32_t pc)
{
    crash_kept = (crash_note_t){ .magic = CRASH_MAGIC, .why = why, .pc = pc, .cfsr = SCB_CFSR };
    __asm volatile("dsb");
    SCB_AIRCR = SCB_AIRCR_SYSRESET;
    for (;;) {
    }
}

__attribute__((noreturn)) void sys_restart(crash_t why)
{
    restart_at(why, (uint32_t)(uintptr_t)__builtin_return_address(0));
}

/* After a fault the processor has pushed 8 registers; the seventh is the place of the fault. */
__attribute__((noreturn, used)) void sys_fault(const uint32_t *frame)
{
    restart_at(CRASH_FAULT, frame[6]);
}

uint32_t sys_stack_free(void)
{
    const uint32_t *p = &_end;
    while (p < &_estack && *p == STACK_PATTERN) {
        p++;
    }
    return (uint32_t)(p - &_end) * 4u;
}

/* ---- pins ---- */

static uint32_t port(uint32_t pin) { return GPIOA_BASE + (pin >> 4) * 0x400u; }

static void mode(uint32_t pin, uint32_t m)
{
    const uint32_t p = port(pin), s = 2u * (pin & 15u);
    const uint32_t lock = irq_lock();
    GPIO_MODER(p) = (GPIO_MODER(p) & ~(3u << s)) | (m << s);
    irq_unlock(lock);
}

static void pull(uint32_t pin, pull_t w)
{
    const uint32_t p = port(pin), s = 2u * (pin & 15u);
    const uint32_t lock = irq_lock();
    GPIO_PUPDR(p) = (GPIO_PUPDR(p) & ~(3u << s)) | ((uint32_t)w << s);
    irq_unlock(lock);
}

void pin_write(uint32_t pin, bool level)
{
    GPIO_BSRR(port(pin)) = 1u << ((pin & 15u) + (level ? 0u : 16u));
}

bool pin_read(uint32_t pin) { return ((GPIO_IDR(port(pin)) >> (pin & 15u)) & 1u) != 0; }

void pin_out(uint32_t pin, bool level)
{
    pin_write(pin, level);
    pull(pin, PULL_NONE);
    mode(pin, 1u);
}

void pin_in(uint32_t pin, pull_t w)
{
    pull(pin, w);
    mode(pin, 0u);
}

void pin_af(uint32_t pin, uint32_t function, pull_t w)
{
    const uint32_t p = port(pin), s = 4u * (pin & 7u);
    const uint32_t lock = irq_lock();
    GPIO_AFR(p, pin & 15u) = (GPIO_AFR(p, pin & 15u) & ~(15u << s)) | (function << s);
    irq_unlock(lock);
    pull(pin, w);
    mode(pin, 2u);
}

void pin_analog(uint32_t pin)
{
    pull(pin, PULL_NONE);
    mode(pin, 3u);
}
