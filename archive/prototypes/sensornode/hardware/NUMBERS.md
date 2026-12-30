> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Numbers behind the hardware

Written by `python3 hardware/calc/run_all.py`. Do not edit by hand.
Words in capitals such as ESTIMATE and UNVERIFIED in the scripts mark what is not from a source.

## Signal against noise

### Geophone front end

| Quantity | Value |
|---|---|
| Sensitivity with the 1 kohm resistor | 20.95 V/(m/s) |
| One converter step at gain 8 | 30.52 nV = 1.46 nm/s |
| Converter noise, 1.82 uV RMS | 87 nm/s RMS |
| Thermal noise of 273 ohm, 5-40 Hz | 0.6 nm/s RMS |
| Largest signal before clipping | 12.2 mm/s peak |
| Range between them | 100 dB |
| Coil test: mass moves 24 um, then swings back | 14.7 mV peak |

### Shaking: own noise of the sensor, and a small flow at a stated distance

Flow: 100 um/s at 15 m (middle of S04-S06), 15 Hz, loss in the ground from S68. River at the bank: 3-10 um/s (S38).

| Sensor | Own noise, um/s RMS | Flow at 15 m | Flow at 30 m | Flow at 100 m | Flow at 300 m |
|---|---|---|---|---|---|
| Flow strength, um/s | | 100 | 69 | 33 | 13 |
| Geophone SM-24 + ADS1220 | 0.09 | 1151 times | 792 times | 382 times | 154 times |
| MEMS ADXL355, 25 ug/rtHz | 17.20 | 5.8 times | 4.0 times | 1.9 times | 0.8 times |
| MEMS LIS2DW12, 90 ug/rtHz | 61.94 | 1.6 times | 1.1 times | 0.5 times | 0.2 times |

With the loud river (10 um/s at 15 m, weaker further away just like the flow) the ratio is 10 at every
distance until the sensor's own noise takes over. The river, not the geophone, sets the limit.

### Every sensor choice

| Sensor | Signal | Noise | Ratio | Mean current | What fools or kills it |
|---|---|---|---|---|---|
| **Geophone**, 30 m | 69 um/s, small flow | 3-10 um/s river (S38); 0.09 own | 10-33 | 0.4 mA (converter) | trucks, earthquakes, cable damage |
| MEMS accelerometer, 30 m | 69 um/s | 17 um/s own (ADXL355) | 4 | 0.2 mA | the same as the geophone, and less sensitive |
| Infrasound, 10-20 m | 0.57-0.78 Pa (S58-S60) | 0.05 Pa quiet site (S63); wind not found in Pa | 11-16 without wind | 3.8 mA (SDP810) | wind, thunder; the smallest flows were not heard |
| **Radar level**, above the water | 1-2 m front (S81, S82) | 0.02 m waves (assumed), 0.003 m own | 50-100 | 1.1 mA (on for 3 s a minute) | bridge or bank torn away, animal in the beam, foam |
| Ultrasonic level, up to 4.5 m | 1-2 m front | 0.02 m waves (assumed), 0.01 m own | 45-89 | 8 mA while on | A02YYUW is rated only to -15 C and 4.5 m; wind and air temperature |
| Trip wire or tilt switch | one break | none | yes or no | almost 0 | works once, animals and rockfall break it, cannot show that it still works |

## Digital filters

| Filter | Coefficients in Q2.29 | Same as the firmware |
|---|---|---|
| HP5 | 472854949, -945709899, 472854949, -938049371, 416499514 | yes |
| LP40 | 136650492, 273300983, 136650492, -84748194, 94479248 | yes |

| Frequency, Hz | 1 | 5 | 10 | 20 | 40 | 60 | 80 |
|---|---|---|---|---|---|---|---|
| Gain | 0.04 | 0.71 | 0.97 | 0.98 | 0.71 | 0.22 | 0.01 |

## Power

| Use | Quiet day, mAh | Day with ten trucks, mAh |
|---|---|---|
| Converter for the geophone, always on | 15.0 | 15.0 |
| Processor, 2 % awake | 2.0 | 2.0 |
| Receiver: 20 ms every second | 3.0 | 2.5 |
| Receiver: all the time during an alert | 0.0 | 27.5 |
| Transmitter | 12.6 | 35.6 |
| Radar and its cable | 34.9 | 112.0 |
| Sleep currents | 0.8 | 0.8 |
| Self-discharge of the cells | 18.0 | 18.0 |
| **Sum** | **86** | **213** |
| Mean current from the cell | 3.6 mA | 8.9 mA |
| 30 days | 2.6 Ah | 6.4 Ah |

3 cells give 3 x 6 Ah x 0.7 (cold) x 0.8 (old) x 0.9 (stops early) = 9.07 Ah. Without any sun:

- quiet days only: **105 days**
- ten trucks every day: **43 days**
- each truck loud enough to start the alert mode costs 13 mAh, so 30 days allow 17 a day
- in the alert mode day and night, as beside a busy road: about 1129 mAh a day, **8 days** (radio time ESTIMATE)
- if the radar draws 40 mA (its fastest cycle) instead of 23 mA: 82 quiet days

### What the sign of life costs

| Sign of life | Own radio time a day | Share of the day | mAh a day | Of the usable charge in 30 days |
|---|---|---|---|---|
| every 10 min, with wake-up (chosen for quiet times) | 187 s | 0.22 % | 5.8 | 2% |
| every 60 s, with wake-up | 1865 s | 2.16 % | 57.8 | 19% |
| every 60 s, short: only the gateway hears it | 326 s | 0.38 % | 10.1 | 3% |
| every 30 s, short, all receivers on (chosen while on watch) | 652 s | 0.75 % | 172.2 | 57% |

In the first two rows neighbours also relay each message, which costs them the same again for each neighbour.
One hour of watch costs 7.2 mAh.

### Sun

- quiet day: the 2 W panel (330 mA in full sun) needs 0.3 h of full sun a day
- ten trucks: the 2 W panel (330 mA in full sun) needs 0.6 h of full sun a day
- refilling the empty cells takes 27 h of full sun, and at least 5 days: the charger stops after 6 h until the next morning.
- the charger refuses to charge a cell colder than about +2 C (the cell allows 0 C). **A day that stays below freezing counts as a day without sun**, except that the panel then still runs the unit itself while it is light.

## Radar supply through the cable

Steady 14.7 mA plus 1.33 mC for each report. Check with the third value: at a 50 ms cycle this gives 41 mA, the manual says 40 mA.
At 740 mA a burst lasts 1.8 ms. Cable: 20 m of 2 x 0.25 mm2 = 2.8 ohm. Battery at its lowest, 3.0 V.

| Capacitor in the radar box | Lowest voltage there | Converter needs | |
|---|---|---|---|
| 470 uF | collapses | 1.3 V | too small |
| 1000 uF | collapses | 1.3 V | too small |
| 2200 uF | 2.19 V | 1.3 V | chosen |
| 2200 uF with 40 % lost to cold and age | 1.55 V | 1.3 V | works |
| 4700 uF | 2.63 V | 1.3 V | works |

## Radio

| Quantity | Value |
|---|---|
| Settings | SF9, 125 kHz, 865-868 MHz |
| Short message, 28 bytes | 226 ms on air |
| Message that wakes sleeping units | 1295 ms on air |
| Sensitivity (between ST's figures for SF7 and SF12) | -130 dBm |
| Largest path loss that still works | 14 + 2 x 5.8 - 2 x 1.5 - (-130) = 153 dB |
| Loss at 1 km in free view | 91 dB, so 62 dB to spare |
| Loss at 5 km in free view | 105 dB, so 48 dB to spare |
| Free space needed around the line of sight at 1 km (60 % of the first Fresnel zone) | 5.6 m radius at mid-way |

Reach with 20 dB kept back for rain, wet leaves and poor aiming, by how fast the signal falls with distance:

| Terrain | Path loss exponent | Reach |
|---|---|---|
| free view | 2.0 | more than 10 km |
| bends, some view | 3.0 | 2.4 km |
| winding gorge | 3.5 | 799 m |
| no view, trees | 4.0 | 347 m |

## Cost

| What | US$ | Of this from checked prices |
|---|---|---|
| One unit as designed | 217 | 196 |
| The same with post, cable and earth rod | 247 | 196 |
| One unit with the cheaper geophone, panel and antenna | 134 | 81 |
| Gateway with mobile modem | 175 | 30 |
| Satellite modem on top | 280 | 280 |
| **Group: three units, mounting, mobile gateway** | **916** | |

Without freight, customs duty, type approval, tools, spares and labour.
The four largest items: Geophone, vertical, 10 Hz 70; Antenna 5.8 dBi with N connector 30; Solar panel 6 V, 2 W 21; Boxes: main and radar 20.
