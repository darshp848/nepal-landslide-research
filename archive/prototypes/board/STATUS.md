> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Status of the board, 24 December 2026

**Nothing here has been built or measured. Nothing was ordered. Not a warning system.**

## Run here

| What | Result |
|---|---|
| Electrical check of the schematic, KiCad 10.0.9 | 0 errors, 0 warnings |
| Layout check, with "layout equals schematic" and again after refilling the copper | 0 errors, 0 warnings, nothing unconnected |
| Netlist against a pin table that another agent wrote from the data sheets without seeing the schematic | 222 pins, 0 differences |
| Every copper edge straight | yes |
| Parts list complete, every price from an opened page | 70 rows, US$41.77 a board without bare board, assembly, freight, duty |
| Firmware tests of pull request 1, unchanged | all passed |
| Program for the real processor in an emulator | 17 scenarios, 206 checks, 0 failed; 85 % of flash and 71 % of RAM free ([firmware/RESULTS.md](firmware/RESULTS.md)) |
| One skeptical review by a separate agent | 2 serious and 8 smaller faults, all corrected ([docs/FAULTS.md](docs/FAULTS.md)). The same agent looked at the corrections and found two small new weaknesses (ground at U8, thin places in the cell track), corrected too; that last layout was checked by program only |

The emulator's models of the chips were written by the same agent as the program. Where both misread a manual, the test passes and the board fails.

## Calculated

Noise at the geophone input 0.087 um/s, coil test, surges, radar supply through 20 m of cable, charging limits, antenna line 51 ohm, battery life 104 quiet days at -20 C: [docs/CALCULATIONS.md](docs/CALCULATIONS.md). Surges and reversed cells were simulated with ngspice and simple models.

## Reported by sources

Limits and pin numbers from the makers' data sheets; prices and stock from shop pages on 24 December 2026; other boards from their own pages ([docs/PRIOR_ART.md](docs/PRIOR_ART.md)).

## Guessed

- Resistance of the big capacitors in the cold, ripple of the 3.3 V converter that reaches the geophone input, voltage along the ground copper: marked ESTIMATE in the calculations.
- That a cheap board maker accepts the layer build assumed for the 50 ohm line, and two different circuits on one grooved panel at the normal price.
- That one 0.3 mm via carries the short surge currents.

## Only designed

- Everything about real behaviour: noise with a cable, radio range, cold, lightning, water.
- Use as head station and as radio end of the gateway: the connections are there, but no program for the gateway role exists in this folder, and the rule of the head station is made elsewhere.

## Missing, and known weak points

1. **Pin order of the LD2413 radar** was not found in any open document. Check it before soldering the four wires.
2. The charger's data sheet contradicts itself on the highest input voltage (5.5 or 18 V); the panel gives up to 10 V. Ask the maker.
3. The siren relay U12 is recommended only from -20 C. In the cold it should still switch; test it.
4. U3 (memory) was almost sold out; the slower and better RS-485 driver THVD2410DR was sold out, so its faster sister is fitted.
5. A direct strike destroys the unit. Between two boxes 20 m apart there is no isolation; only one earth rod may be used.
6. Head stations where it always freezes: the cells are not charged below about 5 C (up to 6.4 C with bad tolerances) and restart only near 9 C. This board does not solve winter at 4,000 m.
7. In full sun the charger heats up by about 80 C over the air in the box and then slows down.
8. With empty cells and weak sun the radio or the radar can pull the supply down again and again. Test at dawn.
9. One signed alarm message from a single neighbour switches the siren on: so the unit code is meant, but the owner should know.
10. A replaced board starts counting at 1 and its neighbours ignore it, without a word, until `counter` is set on it (fault in the unit code, not changed here).
11. +3V3 must stay above 3.2 V for the clock of the module; the converter gives 3.3 V, so little room is left. Sources disagree on whether the module holds a 32 kHz crystal: `status` on the first board tells.
12. If the wire of the cell sensor is shorted, the program pulses the charger every 7 s so that it does not switch the unit off at sunset. That this works is read from the data sheet, not tried.
13. Radio approval in Nepal and transmit power: open, see pull request 1.

## What I need from other folders

- `sensornode/hardware/README.md`: the pin map there is out of date for this board (siren on PB2, lamp on PA10, radar fault on PA15, charger off on PB4).
- `gateway/`: J9 gives 3.3 V serial at 115200 baud; the program in `firmware/` speaks the text console there, not a gateway protocol.

## For the person who reviews it

Look first at: the geophone corner (sheet 4, upper left of the board), the two converters U7 and U8, the way of a surge from J4, J6 and J12 to the earth lugs, and the terminal footprints. Then [docs/BRINGUP.md](docs/BRINGUP.md).
