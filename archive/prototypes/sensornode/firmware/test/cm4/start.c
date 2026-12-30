/* Smallest start-up code for running the unit tests on an emulated Cortex-M4
 * (qemu-system-arm, machine mps2-an386). Not for the real board. */
#include <stdint.h>

extern uint32_t _estack, _sdata, _edata, _sidata, _sbss, _ebss;
extern void initialise_monitor_handles(void);
extern void exit(int);
extern int main(void);

/* The C library asks for these two; there is nothing to do. */
void _init(void) {}
void _fini(void) {}

static void stop(void)
{
    exit(99);
}

void reset(void)
{
    const uint32_t *from = &_sidata;
    for (uint32_t *p = &_sdata; p < &_edata;) {
        *p++ = *from++;
    }
    for (uint32_t *p = &_sbss; p < &_ebss;) {
        *p++ = 0;
    }
    initialise_monitor_handles();
    exit(main());
}

__attribute__((section(".vectors"), used)) static void (*const vectors[16])(void) = {
    (void (*)(void))&_estack, reset, stop, stop, stop, stop, stop, 0, 0, 0, 0, stop, stop, 0, stop, stop
};
