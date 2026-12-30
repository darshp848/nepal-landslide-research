/* Vector table and the first instructions after a reset. */
#include "board.h"

extern uint32_t _estack, _sdata, _edata, _sidata, _sbss, _ebss, _end;
int main(void);

__attribute__((noreturn)) void reset(void)
{
    /* Fill the stack with a pattern first, so that its deepest use can be read later. */
    register uint32_t *sp __asm("sp");
    for (uint32_t *p = &_end; p < sp - 16; p++) {
        *p = STACK_PATTERN;
    }
    const uint32_t *from = &_sidata;
    for (uint32_t *p = &_sdata; p < &_edata;) {
        *p++ = *from++;
    }
    for (uint32_t *p = &_sbss; p < &_ebss;) {
        *p++ = 0;
    }
    (void)main();
    sys_restart(CRASH_MAIN_END);
}

__attribute__((naked)) static void crash(void)
{
    __asm volatile("mov r0, sp\n b sys_fault");
}

static void unexpected(void)
{
    sys_restart(CRASH_IRQ);
}

/* RM0461, table 78: 16 for the core, 62 for the peripherals. */
typedef void (*vector_t)(void);
__attribute__((section(".vectors"), used)) static const vector_t vectors[16 + 62] = {
    [0] = (vector_t)(uintptr_t)&_estack,
    [1] = reset,
    [2] = nvm_nmi_isr,
    [3 ... 6] = crash,
    [11 ... 12] = unexpected, [14 ... 15] = unexpected,
    [16 ... 16 + 5] = unexpected, [16 + 7 ... 16 + 8] = unexpected, [16 + 10 ... 16 + 35] = unexpected,
    [16 + 38] = unexpected, [16 + 40 ... 16 + 49] = unexpected, [16 + 51 ... 16 + 61] = unexpected,
    [16 + IRQ_EXTI0] = adc_ready_isr,
    [16 + IRQ_EXTI3] = console_wake_isr,
    [16 + IRQ_USART1] = radar_uart_isr,
    [16 + IRQ_USART2] = console_uart_isr,
    [16 + IRQ_LPTIM1] = sys_timer_isr,
    [16 + IRQ_RADIO] = radio_isr,
};
