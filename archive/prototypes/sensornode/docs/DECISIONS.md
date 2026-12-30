> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Decisions and their reasons

S-numbers are rows of [SIGNALS.csv](SIGNALS.csv). "Assumed" means: no source, my choice.

## Which sensors

**Chosen: a vertical geophone and a radar level gauge.** They fail in different ways: the geophone is fooled by trucks and earthquakes, which do not lift the water; the radar is fooled by an animal under it or a lost bridge, which does not shake the ground for 18 seconds.
Signal against noise for all six choices is in [NUMBERS.md](../hardware/NUMBERS.md).

| Not chosen | Why |
|---|---|
| MEMS accelerometer | About 200 to 700 times noisier than the geophone in our band. A small flow is only 1 to 4 times its own noise at 30 m |
| Infrasound | Good without wind, but valleys are windy, and wind noise in Pa was not found in any source. It also listens to the same event as the geophone |
| Ultrasonic level | Cheapest type reaches 4.5 m and is rated to -15 C |
| Trip wire | Works once, cannot show that it still works, animals break it ([Mount Rainier](https://doi.org/10.1186/s13617-024-00146-9)) |
| Tilt sensor | The coil test already shows a geophone that no longer hangs right |

**The price of this choice:** the radar must look down on the water. Without a bridge, cable or ledge the design loses its better half.

## Electronics

| Decision | Reason |
|---|---|
| Radar in its own box on a cable | The place with the best view is the place that is destroyed first. That box costs about US$30 |
| 24 GHz LD2413, not 80 GHz | US$12 against US$59. Limit: 10 m. The 80 GHz type is the option for high bridges |
| STM32WLE5 as RAK3172-**T** | Radio and processor in one part for US$6.49, -40 C. The version without T stops at -20 C |
| ADS1220 at gain 8, 175 a second | Its noise is 0.09 um/s, 30 to 100 times below a river, and it clips at 12 mm/s. More gain would clip on the flows that matter most |
| Three 6 Ah LiFePO4 cells | 105 quiet days or 43 days with ten trucks a day at -20 C, by calculation. Two cells would give 29 days with ten trucks |
| No heater for the cells | A heater needs more than the unit. Days below freezing count as days without sun |
| No satellite receiver for time in the units | The "so long ago" method needs none, see [message.md](message.md) |

## Radio

| Decision | Reason |
|---|---|
| 865-868 MHz | On Nepal's list of shared bands; 433 MHz is not |
| SF9, 125 kHz | 226 ms for a frame, about 153 dB of path loss. SF12 gains 8 dB but takes about 7 times as long |
| Frames of 28 bytes with "began x ago" | No clock to keep right |
| Units sleep and listen 20 ms every second | 3 mAh a day instead of about 150 |
| Units 1000 m apart | Far enough that sound and shaking of one place cannot look like a moving flow, near enough for radio: 0.35 to 2.4 km by calculation, 0.3 to 1 km measured by others in mountains. **At the edge of what a winding gorge allows: test on site** |
| At most two relays | Enough for three units in a row |

## Every default in `sn_config.c`

| Setting | Value | Reason |
|---|---|---|
| `floor_nm` | 20 um/s | Above footsteps at a few metres (S47) and river noise at the bank, 3-10 um/s (S38, derived). Small flows give about 70 um/s at 30 m (S04-S06). Raised from 12 after trials on the development seeds. **Alpine alarms use 1 to 2 um/s together with infrasound (S22):** they hear weaker flows than this unit does; here the radar must catch those |
| `ratio_x10` | 4 times the background | 12 dB. A river that swells to twice its noise must not trigger |
| `busy_subframes` | 6 of 7 | Footsteps are short knocks with quiet between them |
| `sustain` | 18 of 20 s | A truck passes in 5 to 15 s, a flow lasts for minutes. Alpine alarms use 20 s (S22) |
| `strong_nm`, 5 of 6 s | 1 mm/s | More than the worst truck at 5 m (S41). Debris flows near the channel: 0.3 to 5 mm/s (S13, S14) |
| `long_s` | 180 s | Longer than a row of trucks usually passes. Used as evidence only when the radar is dead |
| `learn_s` | 60 s | Assumed |
| `min_mm`, `max_mm` | 0.3 to 10.5 m | Range of the LD2413 |
| `rise_mm` | 0.5 m | Fronts are 1 to 2 m (S81, S82); waves 0.02 m and floating wood are less |
| `rise_confirm`, `lost_confirm` | 3, 5 readings | Assumed: one wrong reading must not count |
| `baseline_um_per_s` | 2.9 m an hour | Ordinary floods rise at up to 2.8 m an hour (S78). The 2026 type rises 9 m in 30 min (S72) |
| `pos_m` | 0, 1000, 2000 m | See radio. **Must be set to the real distances along the river** |
| `v_max_mps` | 60 m/s | The 26 August 2026 flow averaged about 48 m/s to the border |
| `common_min_ms` | 3 s | An earthquake reaches units 2 km apart within a second; finding the start adds 1 to 2 s |
| `hold_ms`, `hold_big_ms`, `big_dums` | 90 s; 300 s above 3 mm/s | Shaking of a moderate quake lasts below 1 min (S57), of a great one for minutes (S56). A rise of the water still counts during this time |
| `lost_dums` | 250 um/s | A neighbour that falls silent is evidence only if it shook more than any truck at 20 m would cause (S42) |
| `latch_ms`, `alarm_hold_ms` | 10 min, 30 min | A front needs 3.5 min from first to third unit at 10 m/s. People must not be told "over" too early |
| `alive_ms` | 35 min | Three signs of life missed |
| `radar_settle_ms` | 3 s | The manual says 2.4 s to 90 % of a new distance |
| `radar_idle_ms` | 60 s | A look a minute costs 35 mAh a day, the largest part of the budget |
| `radar_idle_blind_ms` | 10 s | With a dead geophone the radar must watch alone |
| `health_ms` | 10 min | 60 s would cost ten times as much; see message.md |
| `background_max_nm` | 60 um/s | No river bank value found is above 10 um/s, so this is a bad cable |
| `watch_ms`, `watch_auto_ms`, `watch_alive_ms` | 60 min, 20 min, 30 s | An hour of watch costs 7 mAh |
| `coil_test_ms` | 6 h | Four proofs a day that the geophone moves. It is deaf for about 1 s each time |
| `batt_low_mv`, `batt_off_mv`, `batt_on_mv` | 3.20, 3.10, 3.25 V | The charger cuts at 3.0 V. How much charge is left at 3.10 V in the cold is an estimate: bench test B5 |
| `coil_ohm`, `ring_dmv` | 273 ohm, 14.6 mV | From the SM-24 data sheet, by calculation |

## Voting

| Rule | Reason |
|---|---|
| Alarm needs two units, and at least one with firm evidence | Two of three geophones alone gave 2 false alarms in 51 days at Gadria ([2015](https://doi.org/10.5194/nhess-15-1545-2015)); asking for downstream order as well gave none in 3 seasons ([2019](https://doi.org/10.1029/2018JF004683)) |
| Rises at two units are enough | Slow floods hardly shake the ground |
| Same start at all units, or movement upstream: not a flow | Earthquake; truck or helicopter. A rise of the water overrules this |
| One unit alone never raises an alarm | It gives WATCH. With both neighbours dead it says `single_alone`, and a person must decide |
| A lost neighbour can be evidence, but only after strong shaking | The flow destroys units. A broken radio does not shake |
| All radars dead: stay cautious | Row of trucks and small flows look alike to geophones. The other choice, alarm on long shaking, gave more false alarms |

## Process

- The simulator, marks and seeds came before the results. Every later change is listed in [HOST_TEST_MARKS.md](HOST_TEST_MARKS.md).
- The site line follows the format of the alarm session exactly, so that no translator is needed.
- Root README: one link, nothing else outside `sensornode/`.
