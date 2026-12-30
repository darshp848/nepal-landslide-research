> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Firmware for the board

This program lets the unit code of `sensornode/firmware` run on the real processor of the board (RAK3172-T, an STM32WLE5CC). The unit code is used **unchanged**; this folder adds what lies between it and the chips.

**It has never run on real hardware.** It was run in an emulator only. What was tested, with numbers and faults found: [RESULTS.md](RESULTS.md). It is a research prototype: nobody may rely on it for safety.

## Build and test

```
make                 build/board.bin, with sizes; fails if less than 20 % of flash or RAM is free
pip install unicorn  once, for the emulator
make test            host tests, then 17 scenarios with the finished program, about 3 minutes
```

Needed: `arm-none-eabi-gcc` with newlib, `gcc`, Python 3.

**Loading:** with a debugger on J10, or through the service port J9: close JP1, reset, and use STM32CubeProgrammer (serial, 115200, even parity). This deletes the module maker's own program. Open JP1 again afterwards.

## First start

Connect 3.3 V serial (115200, 8N1) to J9. The port sleeps: **press Enter once to wake it**, then type.

```
unit 2                    number of this unit, 1 to 8
key <32 hex digits>       the secret key of the group
pos 0 950 2100            distances of all units along the river, in m
save                      stores and restarts
```

Until a key is set, every start prints a warning that the public example key is in use. The key is never shown.
`help` lists the rest: `status`, `test`, `listen on`, `dump`, `erase all-recordings`, `freq`, `power`, `radar`, `counter`, `siren test` (2 s, loud).

**A new board for an old unit number** starts counting at 1, and the neighbours refuse messages with an old start number. Give it a higher one with `counter <n>`: the last known number plus 100.

**Button:** press it for the self test. Lamp: 3 slow blinks = good, 10 quick ones = a fault.

**Siren contact on the bench:** `siren test` closes it for 2 s, then it opens again unless there is a real alarm. The command works only at the service port, never by radio. The contact must stay open during every restart and while a program is loaded.

**Radar supply:** `status` shows `SUPPLY OVERLOAD` when the cable is shorted. The first 0.1 s after switching on does not count, because the capacitors are filling.

## Recordings

`dump 0 500` prints 500 pages as text; save it to a file. All 16 MB would take about 50 minutes, so ask only for the pages in use (`status` shows the next one), or read the chip with a programmer.

```
python3 tools/read_flash.py saved.txt --csv out        or --mseed out
```

It lists the recordings, checks for gaps and order, and converts to um/s.

## How it works

| Question | Answer |
|---|---|
| How is no sample lost? | The converter's interrupt fetches every result itself, 173 times a second, into a queue of 1.5 s. If the bus is busy, whoever uses it fetches the result right afterwards |
| Erasing the flash memory takes up to 0.4 s | Nothing waits for it. At least 80 pages (55 s) are always erased ahead, and the bus is free while the chip erases |
| Where does time come from? | From the 32.768 kHz crystal in the module; it runs on during sleep. If it fails, a less exact clock takes over and the console says so |
| Sleep | Stop 1. Stop 2 would need a little less but forgets the settings of the serial buses |
| Listening once a second | The processor starts a 16 ms search for radio symbols. The radio's own automatic mode cannot hear a preamble longer than its cycle, and ours is |
| Power fails while storing settings | The old or the new settings count, never half of them |
| The program hangs | The watchdog restarts it after 8 s; the siren goes off |
| Order of work | Interrupts only fill queues. Everything of the unit runs in one loop, so its functions never interrupt each other |

`include/wle5.h` was written by hand from the manual; `make regcheck` compares it with ST's own description file. No vendor code is used.

## Facts about the module, and where they come from

| Fact | Source |
|---|---|
| Oscillator module fed with 3.0 V from PB0 | Maker's program: [`radio_conf.h`](https://github.com/RAKWireless/RAK-STM32-RUI/blob/main/variants/WisDuo_RAK3172-T_Board/radio_conf.h); [maker's staff](https://forum.rakwireless.com/t/rak3172-and-radiolib/16764) |
| Antenna switch: receive PB8 = 1, PC13 = 0; send the other way round | The same program, `radio_board_if.c`; [Zephyr](https://github.com/zephyrproject-rtos/zephyr/blob/main/dts/vendor/rakwireless/rak3172.dtsi) |
| Only the strong output (RFO_HP); DC-DC parts fitted | `radio_board_if.h` of the maker |
| 32.768 kHz crystal is there | Maker's program and Zephyr both switch it on. **A [reply from the maker's staff](https://forum.rakwireless.com/t/rak3172-t-does-the-module-include-a-32-768-khz-lse-crystal-what-is-the-default-mib-system-max-rx-error-in-rui3/17166) says "only one oscillator".** Check it on the first board: `status` tells |
| Three radio settings that the manual does not explain (registers 0x736, 0x889, 0x8D8) | [Zephyr's driver](https://github.com/zephyrproject-rtos/zephyr/tree/main/drivers/lora/native/sx126x) and Semtech's SX1261/2 data sheet, chapter 15 |

## What the emulator cannot show

The processor core in the emulator is Unicorn, made by others. **All models around it were written by the author of the firmware, from the same manuals. A misread sentence can be in both, and then no test notices.** Two things limit this: register addresses were compared with ST's file, and messages are judged by the code in `sensornode`.

Not covered at all: current consumption, the real radio (range, sensitivity, whether the 16 ms search finds weak signals), exact timing, analog behaviour, start-up of the crystals, cold, the factory option bytes, loading the program through J9.
