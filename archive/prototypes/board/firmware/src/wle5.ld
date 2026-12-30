/* STM32WLE5CC: 256 KB flash, 64 KB RAM (SRAM1 and SRAM2 follow each other; RM0461, table 1).
 * The last 8 KB of flash hold the settings and the boot counter (src/nvm.c). */
MEMORY
{
    FLASH (rx) : ORIGIN = 0x08000000, LENGTH = 248K
    NVM   (r)  : ORIGIN = 0x0803E000, LENGTH = 8K
    RAM  (rwx) : ORIGIN = 0x20000000, LENGTH = 64K
}
_estack = ORIGIN(RAM) + LENGTH(RAM);
_nvm_start = ORIGIN(NVM);
ENTRY(reset)
SECTIONS
{
    .vectors : { KEEP(*(.vectors)) } > FLASH
    .text : { *(.text .text.* .rodata .rodata.*) . = ALIGN(8); } > FLASH
    .ARM.exidx : { *(.ARM.exidx*) } > FLASH
    .data : { . = ALIGN(4); _sdata = .; *(.data .data.*) . = ALIGN(4); _edata = .; } > RAM AT > FLASH
    _sidata = LOADADDR(.data);
    .bss (NOLOAD) : { . = ALIGN(4); _sbss = .; *(.bss .bss.* COMMON) . = ALIGN(4); _ebss = .; } > RAM
    .noinit (NOLOAD) : { . = ALIGN(4); *(.noinit) . = ALIGN(4); _end = .; } > RAM
}
