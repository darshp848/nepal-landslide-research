> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# What was run, what was found

24 December 2026. Everything here ran **in an emulator or on a PC. No board exists yet.**

## Numbers

| | Result | Mark |
|---|---|---|
| Flash | 39.2 kB of 262.1 kB, 8.2 kB of it for settings: **85 % free** | at least 20 % (P6) |
| RAM | 19.3 kB of 65.5 kB with the stack: **71 % free** | at least 20 % (P6) |
| Stack | at most 1488 bytes by adding up all calls; 948 bytes seen in the emulator | |
| Unit tests of `sensornode/firmware`, unchanged, run on a copy | all passed | P5 |
| Finished program in the emulator | 17 scenarios, 206 checks, 0 failed | P7 |
| Recording written by the real recorder, read by `tools/read_flash.py` | 28,080 samples equal | P10 |
| The same through the emulated flash chip | 16,560 samples equal to what the converter gave | P10 |
| miniSEED files | read back by ObsPy, a program made by others (only checked if it is installed) | |
| Settings store, power cut at every write and erase | 4000 changes, always the old or the new value | |
| Recording memory, power cuts at random moments | 600 starts, 197 cuts: nothing written over, newest page found | |
| Register addresses against ST's description file | 79 addresses, 80 bits: no difference | |
| 16 faults planted on purpose (before the last small changes) | 15 noticed. Not noticed: a sample stamped with the time of its use instead of its arrival (differs only while the loop is held up, by at most some 25 ms) | |

ST's description file is `STM32WLE5_CM4.svd` as collected in the public repository `modm-io/cmsis-svd-stm32`. It is not stored here.

## Scenarios

| Scenario | Seen |
|---|---|
| Start, one minute | 173.09 conversions a second for 62 s, none missed; coil test 272 ohm and 14.6 mV (true 272.7 ohm; expected 14.6 mV); radar 6004 mm (true 6000) |
| Quiet minute | Processor stopped 93.7 % of the time, 60 radio searches. Instruction times are guessed |
| Shaking from 80.0 s on, slowest flash chip (400 ms) | First vote on air at 99.6 s; it says the shaking began at 81.4 s. All 15 frames accepted by the gateway code and by `read_messages.py`. Recording without a gap |
| Power off and on | Start number 2, next recording on the page right behind the last one |
| Votes of units 2 and 3 | One alone: siren off. Both: siren on 0.9 s later. After a reset: off |
| ALARM frames | Wrong key, changed byte, bad check sum, repeated frame: nothing happens |
| Waking frames | 25 of 25 heard, at 40 ms steps between the searches |
| Converter dead | Reported 1.8 s after it stops; recovery is reported too. Missing flash chip reported |
| Main loop hangs, siren on | Watchdog after 8.0 s, siren off, works again. The same with interrupts off |
| Charger fault for 2 min | CHG_OFF pulses of 10 ms, never more than 7.4 s apart |
| Radar cable shorted, repaired | Shown in `status`, gone after the repair; the 30 ms at switch-on are not reported |
| Everything erased | 40 s, sampling goes on, next recording at page 0, found again after a restart |
| Others talking, radio stuck, crystal dead, heat, empty battery, other radar, button, lamp | as designed |

## Faults found on the way

In this program, all repaired:

1. **After a power failure while storing, the unit would have restarted for ever.** The handler for damaged flash cells judged by an address field that is too short for 256 KB. Found by the emulator.
2. **A radio setting was missing** (register 0x889, wanted before each transmission), and two were made at the wrong moment. My own model had the same gap. Found by comparing with the radio emulator in Zephyr, which other people wrote.
3. After `erase all-recordings` the next recording began in the middle of a 4 KB block. The search for the newest page after a restart would not have found it. Now it begins at page 0.
4. The radio's automatic listening could not be used: it needs preamble plus header below 1020 ms, ours take about 1150 ms. Found in the manual (RM0461, page 132).

## Found in the unit code and in `sn_hal.h` (nothing changed there)

1. **Replaced boards stay unheard.** A new board, or one whose store is lost, starts at number 1. Its neighbours remember a higher number and refuse everything it says, without a notice. Way out here: console command `counter`. If storing fails, `sn_link.c` does not notice either, and the unit is refused in the same way after its next start.
2. `flash_start` is described as fixed at power-up. But after an empty battery the unit starts itself again without a reset and reads it anew: it would write over old recordings. The port therefore keeps it up to date.
3. A recorded page has no check sum. A page torn by a power failure can only be guessed.
4. A dead flash chip is noticed only at the first event. The port sets `rec.failed` at the start.
5. There is no function for a self test by button. The port sets `test_wanted` and `coil_due_ms` itself.
6. One signed ALARM frame from a single neighbour switches the siren on. It is meant so (that neighbour has counted two votes), but it means that one stolen unit can do it.
7. `radio_busy` takes about 25 ms on a sleeping radio. The times in the message are then too short by that much; harmless with steps of 0.1 s.
8. `sn_rec.c` divides by `flash_pages` without checking for 0.
9. Comments in `sn_hal.h` and `sn_node.h` are outdated: "175 times a second" (173), "open drain output" (now a solid-state relay). The pin table in `sensornode/hardware/README.md` differs from the board: siren, lamp, charger, radar fault.

## Notes on the circuit

1. *Solved.* The loader in the processor pulls PA4 (ADC_CS) down with 25 to 55 kohm (AN2606, table 215); 100 kohm at R32 could not hold it. R32 is now 10 kohm. R4 is now 2.2 kohm, which keeps charging on against the reset pull-up of PB4.
2. The loader also uses PA9 (RADAR_ON) as an output: the radar may be powered while loading. Harmless.
3. The oscillator module needs 3.0 V, and the processor needs 0.2 V more than that: **+3V3 must not fall below 3.2 V**, also while sending.
4. CHG_STAT2 goes only to a test point. The program can see a charger fault, but not whether the cells are being charged.
5. "Too hot to charge" is judged by the processor's temperature, not by that of the cells.
6. A shorted thermistor wire counts as the charger's off button after 10 s (BQ25185, 6.3.8). The program pulses CHG_OFF every 7 s while the charger reports a fault. **Two gaps remain:** it does not pulse while it holds charging off for heat, and it relies on STAT1 being low with a shorted sensor, which the data sheet suggests (table 6-2, "TS HOT") but no test has shown.
7. J9 has 1 kohm in series in both data lines. 115200 baud should not mind; not tested.

## Only written, not tested

- Anything on real parts: current, range, sensitivity, timing, start of the crystals, behaviour in the cold.
- Loading through J9, and the option bytes as the module maker leaves them.
- Whether 16 ms of search once a second find a weak signal. The manual itself says the search settings "must be carefully tested".
