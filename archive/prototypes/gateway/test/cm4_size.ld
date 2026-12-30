MEMORY
{
  CODE (rx)  : ORIGIN = 0x08000000, LENGTH = 256K
  DATA (rwx) : ORIGIN = 0x20000000, LENGTH = 64K
}
ENTRY(reset)
SECTIONS
{
  .text : { *(.text*) *(.rodata*) } > CODE
  .ARM.exidx : { *(.ARM.exidx*) } > CODE
  .data : { *(.data*) } > DATA AT > CODE
  .bss (NOLOAD) : { *(.bss*) *(COMMON) end = .; _end = .; } > DATA
}
