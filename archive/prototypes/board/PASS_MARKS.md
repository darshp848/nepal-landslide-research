> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Pass marks for the board

Written on 24 December 2026, before the schematic was drawn, before any check was run and before any firmware was compiled.
The marks come from the task sheet; the right-hand column says how each one is judged. Later changes are listed at the end with the reason.

| No. | Mark | Judged by |
|---|---|---|
| P1 | Electrical rules check: 0 errors, every warning explained | `kicad-cli sch erc` with all severities, no rule switched off to get there |
| P2 | Layout check: 0 errors, 0 unconnected, layout equals schematic, every warning explained | `kicad-cli pcb drc --schematic-parity`, all severities |
| P3 | An independently written pin table agrees with the netlist on every pin | The table is written from the data sheets and `docs/DESIGN.md` by somebody who has not seen the schematic; a script compares it with the exported netlist, every pin of every part with 3 or more pins |
| P4 | Every part has a maker's number, a data sheet link, rating against stress, and a price with source and date or the word "guess" | A script fails on an empty field |
| P5 | The firmware tests of pull request 1 still pass | `make -C sensornode/firmware test`, unchanged |
| P6 | The target program builds and fits: at least 20 % of the 256 KB flash and of the 64 KB RAM free | linker map |
| P7 | The target program runs in an emulator as far as possible; what is not covered is listed | test log |
| P8 | Noise at the geophone input, calculated, below the smallest signal the detectors need, with the sum shown | River unit: trigger floor 20 um/s RMS; noise at most a tenth of it (2 um/s). Head station: no rule is fixed yet, so 1 um/s RMS is taken (the Alpine alarms use 1 to 2 um/s); noise at most a third of it (0.33 um/s) |
| P9 | Copper areas have straight edges, clearance cut in straight steps, no round bites | A script walks every filled copper area: every edge horizontal, vertical or 45 degrees |
| P10 | Recordings can be read out of the flash image | Round trip: recorder writes, tool reads, samples equal |

## Settings fixed beforehand

| Setting | Value |
|---|---|
| Layers | 4 (signal, ground, supply and ground, signal), 1.6 mm |
| Smallest track and gap | 0.15 mm (0.2 mm wherever there is room) |
| Smallest hole | 0.3 mm |
| Smallest resistor or capacitor | 0603 |
| Smallest chip pitch | 0.4 mm (the charger comes in no larger package) |
| Copper to board edge | 0.3 mm, 0.5 mm at the cut line between the two halves |
| Coldest and warmest use | -40 C and +60 C air in the box; cells -20 C |
| Supply range | battery 3.0 to 3.65 V; SYS line 3.0 to 4.6 V; panel to 13 V |

## Results, 24 December 2026

| No. | Result | Where |
|---|---|---|
| P1 | **Passed.** 0 errors, 0 warnings, with the four checks switched on that KiCad leaves out by default | `out/erc.json` |
| P2 | **Passed.** 0 errors, 0 warnings, 0 unconnected, board equals schematic, all checks switched on; the same after KiCad refills the copper areas | `out/drc.json` |
| P3 | **Passed.** First comparison: 214 pins of 39 parts, no difference. After changes of the circuit: 222 pins of 43 parts, no difference. The rows for parts changed or added later (U5, U11, C10, C30, C31, D14 and new net names) were written by the drawing side and are marked in the table | `check/compare_pins.py` |
| P4 | **Passed.** 70 rows, 140 parts, 70 prices from opened pages, none guessed. Two parts are not fully rated for -40 C: U12 (recommended from -20 C, absolute -40 C) and the earth screws (no figure from the maker) | `check/parts_check.py` |
| P5 | **Passed.** All host tests of pull request 1, unchanged, with the checks on the emulated Cortex-M4 | `make -C sensornode/firmware test` |
| P6 | **Passed.** Flash 85.0 % free, RAM 70.6 % free with the largest possible stack | `make -C board/firmware` |
| P7 | **Passed as far as an emulator goes.** The finished program, 17 scenarios, 206 checks, 0 failed. Not covered: current, real radio, timing of real parts, cold, loading through J9 | `board/firmware/RESULTS.md` |
| P8 | **Passed by calculation.** 0.087 um/s RMS; marks 2 and 0.33 um/s. Pick-up by the cable is not in the sum and must be measured | `docs/CALCULATIONS.md` |
| P9 | **Passed.** Every edge of every copper area horizontal, vertical or at 45 degrees. Around round pads and vias the cut is an octagon or a square | `check/straight_edges.py` |
| P10 | **Passed.** 28,080 samples equal after recorder, flash image and reader | `board/firmware/RESULTS.md` |

A passed mark means that a program found no contradiction. It does not mean that the board works.

## Changes after this commit

No mark was changed. The settings held. Added after the review: 0.45 mm of room for wires that can carry a surge, 0.4 mm for the siren contact (`kicad/valley-board.kicad_dru`).
