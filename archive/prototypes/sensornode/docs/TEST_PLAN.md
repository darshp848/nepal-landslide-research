> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Bench and field test plan

**Written before any hardware exists. No test here has been done.** Write the result next to each mark, also when it fails. Do not move a mark after seeing a result; write a new row with the reason instead.

**No test in Nepal without local partners and written permission.** The same holds for the land, the bridge and the radio band anywhere else. No siren is connected and no public message is sent in any of these tests.

## A. On a table

| No. | Test | Pass mark | Design value |
|---|---|---|---|
| B1 | Geophone replaced by a 270 ohm resistor, record 10 min | 5-40 Hz noise at most 0.2 um/s RMS | 0.09 |
| B2 | Sine wave from a generator through a divider: 5, 10, 20, 40, 80 Hz | Each within 10 % of the curve in NUMBERS.md, or 0.03 at 80 Hz | 0.71, 0.97, 0.98, 0.71, 0.01 |
| B3 | Coil test 100 times. Then 10 times each: wire open, wires shorted, geophone lying on its side | Good coil: 273 ohm +-10 %, swing 14.7 mV +-30 %, no false fault. Each fault found 10 of 10 | |
| B4 | Radar through the closed lid, above water at 1, 3, 6 and 9.5 m | Error at most 3 cm; a valid distance in 99 % of 1000 reports; stable within 5 s after switching on in 95 of 100 starts | 3 mm, 2.4 s |
| B5 | One cell in a freezer at -20 C, load 100 mA down to 3.10 V | At least 3.8 Ah (63 % of 6 Ah) | 0.7 x 0.9 |
| B6 | Mean current from the battery: 24 h quiet; 1 h in alert mode | At most 3.4 mA; at most 55 mA | 2.8; 46 |
| B7 | Radar box on 20 m of cable, supply 3.10 V, box at -20 C, oscilloscope on C1 and on the 3.3 V | C1 never below 1.5 V, 3.3 V never below 3.0 V, no restart in 1 h | 2.2 V |
| B8 | Each box closed, with dry paper inside, 1 m under water for 30 min. Again after ten changes from -20 to +40 C | Paper dry both times | |
| B9 | Battery replaced by a supply that falls from 3.3 V by 5 mV a minute | Low battery notice, then goodbye received before the power is cut at 3.0 V, 10 of 10 | |
| B10 | Two units, attenuators with 136 dB in total between them | At most 10 % of 200 frames lost | 144 dB without antennas |
| B11 | Three units switched on at different times on one table, one loudspeaker shakes all | Start times agree within 1 s in 19 of 20 runs, and still after a run of 10 min | |
| B12 | Signals of the simulator played through a sound card and a divider into the geophone input: 20 flows, 20 trucks, 20 earthquakes | Vote within 30 s for 20 of 20 flows; no "strong" for any truck; same votes as on the PC in 57 of 60 | |
| B13 | Pull each cable while running; stop the processor clock | Reported with the right name 10 of 10; restarts by itself within 1 min | |

Go outdoors only when B1 to B9, B11 and B13 have passed.

## B. Beside a road

Three units at 20, 50 and 100 m from a road with trucks, 7 days, a camera for counting. The radars look at the ground.

| No. | Question | Pass mark |
|---|---|---|
| R1 | False alarms | 0 ALARM in 7 days with at least 100 trucks. (Even so the true rate may be 3 % per truck) |
| R2 | How loud are trucks? | Peak against distance within a factor of 3 of S41 to S44. If louder: raise the levels, start again |
| R3 | Do the geophones hear? | 90 % of the trucks on camera that pass at 20 m show in the recording |
| R4 | Radio reach at 300 m, 1 km, 2 km, in view and round a bend | 90 % of 200 frames at 300 m in every direction; write down the rest |
| R5 | Earthquakes and blasts in the week | Listed against the public catalogue; none gives ALARM |

## C. Beside a local creek

Three units, 100 to 300 m apart (set `pos_m`), 60 days, at least one heavy rain. Radars on footbridges.

| No. | Question | Pass mark |
|---|---|---|
| C1 | False alarms | 0 ALARM in 60 days. (Even so up to 18 a year are possible at 95 %. A yearly rate needs years) |
| C2 | Signs of life | 99 % arrive; every silence explained and compared with `why` |
| C3 | Water level | Within 3 cm of a staff gauge, read by eye twice a week and once in a flood |
| C4 | River noise | Measured at 5, 15, 30 m, low and high water. If above 10 um/s: calculate the signal against noise again |
| C5 | Made-up flow: a board of 1 m2 is pushed under each radar 0.6 m above the water while somebody shakes the ground, unit after unit, timed like 3 m/s | ALARM in 19 of 20, direction right in 19 of 20, speed within 25 % in 18 of 20 |
| C6 | The same with the units in the wrong order | "Upstream" or no direction in 19 of 20 |
| C7 | Take one unit away: cable, antenna, battery | Alarm still works with two; the reason fits in 9 of 10 |
| C8 | Battery with the panel covered for 30 days | Unit still alive |

## D. The test that counts

A creek never has a debris flow on order. The only honest proof is a season **beside a real channel with flows several times a year and a trusted reference system**, for example Illgraben (Switzerland) or Gadria (Italy), if the operators agree.

- Pass mark, written now: at least 5 flows; ALARM before the front passes the third unit in at least 4 of 5; at most 1 false alarm in the season.
- With 5 of 5 the true hit rate may still be as low as 55 % (95 % limit).

Only then does a silent trial in Nepal make sense: with the Department of Hydrology and Meteorology, the municipality and the people who live there, radio approval from the regulator, a plan for who repairs the units, and no public alarms for at least one monsoon.
