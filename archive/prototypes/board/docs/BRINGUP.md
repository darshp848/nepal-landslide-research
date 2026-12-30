> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# First power-up

For the first board, one step after the other. **Stop at the first value outside the limits.** You need: bench supply with current limit, multimeter, oscilloscope, SWD debugger, a 50 ohm load, a 270 ohm and a 1 kohm resistor. No cells and no antenna until the step says so. Expected values are calculated or from data sheets; none has been measured yet.

Cut the board along the groove before the screw terminals and the tall capacitors are soldered. Leave the antenna socket closed with the 50 ohm load whenever the radio may send.

## Main half

| Step | Do | Expect | Stop if |
|---|---|---|---|
| 1 | Look: U6, U7, D2, D3, Q1, C10 the right way round, no bridges under a magnifier | - | any doubt |
| 2 | Without power: resistance from TP13 (ground) to TP1, TP2, TP3, TP4, J1 pin 1 | more than 1 kohm, rising while capacitors fill | below 100 ohm |
| 3 | R41 (copper bridge): ground to earth lug | below 0.1 ohm | more |
| 4 | F1 out. 3.30 V, limit 50 mA, **reversed** on J2 | 0 mA | any current |
| 5 | F1 in, right way round, still 3.30 V, 50 mA | TP1 3.3 V; TP2 above 3.2 V; TP3 3.30 V +-2 %; TP4 3.00 V +-2 %; TP5 1.50 V +-3 %. Module empty: a few mA at most | over 20 mA for more than 2 s, TP3 above 3.5 V, anything warm |
| 6 | TP3 with the oscilloscope | saw-tooth below 60 mV | more than 100 mV |
| 7 | Debugger on J10, read the chip, write the program from `board/firmware`. Module locked: erase it completely first (this removes the maker's program for good) | console on J9 at 115200 baud answers | chip not found: check pin 1 of J10 |
| 8 | **Noise.** 270 ohm across J4 pins 1 and 2, box closed, console `status` or a recording | about 1.8 uV RMS, 60 codes of 30.5 nV; as ground speed 0.09 um/s | over 5 uV (160 codes). Then repeat with radio, radar and charger off, one by one |
| 9 | Coil test with the 270 ohm: self test from the console | 212 ohm (270 parallel to R22) +-8 % | outside 190 to 235 |
| 10 | Real geophone, self test, then tap the table | 273 ohm +-8 %, swing about 14.6 mV | open, short or stuck reported |
| 11 | Limit up to 200 mA. Radio sends into the 50 ohm load at +14 dBm | supply current 80 to 110 mA while sending, TP3 never below 3.2 V (the module's clock needs it), noise of step 8 unchanged | restarts |
| 12 | Radar supply on, nothing on J6 | TP9 equals TP2 less about 0.2 V (D14), TP10 3.3 V | below 3.0 V |
| 13 | **Short J6 pin 1 to 2** for 5 s, supply limit 1 A | 0.48 to 0.57 A, then on and off as U4 warms up; TP3 stays at 3.3 V, unit keeps running, console shows the fault | unit restarts |
| 14 | Supply slowly from 3.3 to 2.9 V, then back | off near 3.0 V, on again between 3.09 and 3.21 V | works on below 2.9 V; still off at 3.25 V |
| 15 | Siren contact J7 with 12 V and a 100 ohm load, `siren test` on the console (closes for 2 s, works only on J9) | open after every restart, during loading (JP1 closed) and with the module held in reset; closed only on command | closed at any other time |

## Charger

| Step | Do | Expect | Stop if |
|---|---|---|---|
| 16 | One cell at 3.2 V on J2, thermistor on J3, 7 V with limit 0.6 A on J1 | TP2 4.4 to 4.6 V; TP12 near 1.0 V at 0.5 A; U6 up to 80 C warmer than the air | smell, TP2 above 4.8 V |
| 17 | Pull the thermistor off J3 | charging stops | goes on |
| 18 | Thermistor in ice water; then in water of 60 C | stops in both | goes on |
| 19 | Panel supply **reversed**, limit 0.3 A | about 0.8 V at J1, TP2 stays on cell voltage | TP2 falls |
| 20 | Full charge | ends at 3.60 V +-1 % on TP1 | above 3.65 V |

## Radar half

| Step | Do | Expect | Stop if |
|---|---|---|---|
| 21 | JP2 1-2 joined. 3.3 V, limit 0.3 A on J12 | TP17 3.30 V +-3 %; a few mA | over 50 mA after 1 s |
| 22 | Down to 1.5 V on J12 | TP17 stays | drops out above 1.4 V |
| 23 | **Look up the pin order of the radar module**, then solder four wires | distance frames at 115200 baud on J13 pin 3 | module warm |
| 24 | Both halves with the real 20 m cable, radar cycle 160 ms, main half at 3.05 V | TP16 never below 2.0 V; level reading correct to 1 cm | restarts of the radar |

Then: everything again at -20 C and, without cells, at -40 C, before the board leaves the table. After that the tests in `sensornode/docs/TEST_PLAN.md`.
