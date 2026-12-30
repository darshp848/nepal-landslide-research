> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Host test results

The marks were written first: `HOST_TEST_MARKS.md`. Run on 2026-12-24 on a PC, all signals synthetic.

**These tests show that the firmware does what the design says when it meets signals of the published size. They do not show that the sensors work in a real valley.**

- `make test`: the one command. 286 unit checks, a quick pass through every scenario, a run with memory checks, two independent readers of the messages, static analysis, and the unit tests again on an emulated Cortex-M4. All passed.
- `make judge`: the full runs below, on seeds that were not used before (3001 and up), once, with firmware commit `f7bb0f2`. Two earlier judged runs with older firmware also passed; why the firmware changed after them is told in `HOST_TEST_MARKS.md`.

The three numbers under "how fast" are the median, the value that 95 % stay below, and the largest. "After front" counts from the moment the front passes the second unit; minus means earlier.

| Test | Good runs | Pass mark | How fast, or side effect | Result | Good runs in the first and second judged run (older firmware) |
|---|---|---|---|---|---|
| flow_small | 200 of 200 | 95 % in time | -14.2 s after front / 2.7 / 6.9 | PASS | 200, 200 |
| flow_medium | 200 of 200 | 98 % in time | -36.0 s after front / -14.8 / -7.2 | PASS | 200, 200 |
| flow_huge | 200 of 200 | 95 % before the third unit | -3.8 s after front / 6.1 / 13.5 | PASS | 200, 200 |
| flood_slow | 100 of 100 | 95 % within 5 min | 126.4 s after start / 130.8 / 133.3 | PASS | 100, 100 |
| flow_after_quake | 200 of 200 | 95 % in time | -36.7 s after front / -15.2 / -10.5 | PASS | 200, 200 |
| speed | 200 of 200 | 90 % right within 25 % | 0.9 % error / 5.8 / 14.8 | PASS | 200, 200 |
| truck | 200 of 200 | 0 alarms | WATCH in 176 of 200 | PASS | 200, 200 |
| convoy | 200 of 200 | 0 alarms | WATCH in 200 of 200 | PASS | 200, 200 |
| rain | 100 of 100 | 0 alarms | WATCH in 0 of 100 | PASS | 100, 100 |
| animal | 200 of 200 | 0 alarms | WATCH in 200 of 200 | PASS | 200, 200 |
| quake | 200 of 200 | 0 alarms | WATCH in 184 of 200 | PASS | 200, 200 |
| quake_big | 200 of 200 | 0 alarms | WATCH in 200 of 200 | PASS | 200, 200 |
| upstream | 200 of 200 | 0 alarms | WATCH in 200 of 200 | PASS | 200, 200 |
| quiet | 12 of 12 | 0 alarms in 24 h | WATCH in 0 of 12 | PASS | 12, 12 |
| dead_sensor | 36 of 36 | reported in time, 0 alarms | 30.3 min to report / 356.1 / 357.9 | PASS | 36, 36 |
| dead_sensor_flow | 225 of 225 | 95 % in time | -15.7 s after front / 9.4 / 14.9 | PASS | 224, 225 |
| dead_unit_flow | 200 of 200 | 95 % in time | -37.3 s after front / -15.2 / -9.8 | PASS | 200, 200 |
| two_dead_flow | 100 of 100 | 0 alarms, 95 % WATCH | WATCH in 100 of 100 | PASS | 100, 100 |
| dead_link_flow | 200 of 200 | 95 % in time | -34.4 s after front / -13.2 / -8.2 | PASS | 200, 200 |
| relay_flow | 100 of 100 | 95 % in time | -38.3 s after front / -14.6 / -11.6 | PASS | 100, 100 |
| battery_empty | 50 of 50 | 98 % recognised | - | PASS | 50, 50 |
| swept_away | 200 of 200 | 95 % recognised | 30.1 s to notice / 99.8 / 100.4 | PASS | 200, 200 |
| watch_mode | 50 of 50 | 95 % within 2 min | 86.9 s to notice / 99.3 / 99.7 | PASS | 50, 50 |
| drill | 20 of 20 | all answer, no siren | - | PASS | 20, 20 |
| forged | 20 of 20 | none accepted | - | PASS | 20, 20 |

A WATCH is only a note to the operator. It switches nothing.

## How sure is a zero?

| Runs without a failure | True rate could still be, at 95 % |
|---|---|
| 200 (most rows) | 1.5 % per event |
| 100 | 3.0 % |
| 20 (`drill`, `forged`) | 14 % |
| 1300 (all nuisance rows together) | 0.23 %, for this mixture of events only |

`quiet` is 12 days of river noise. It says nothing about a false alarm rate per year. That needs months in the field.

## Bad news: the geophones alone are weak

`make misses`: 40 flows in each cell, front speed 5-15 m/s. In brackets: within 15 s of the front at the second unit.

| Flow shaking at 15 m, um/s | All sensors good | All radars dead | All geophones dead |
|---|---|---|---|
| 5 | 100 % (100) | **0 % (0)** | 100 % (100) |
| 10 | 100 % (97) | **0 % (0)** | 100 % (100) |
| 15 | 100 % (100) | **0 % (0)** | 100 % (100) |
| 20 | 100 % (100) | **0 % (0)** | 100 % (100) |
| 30 | 100 % (100) | **0 % (0)** | 100 % (97) |
| 50 | 100 % (95) | **0 % (0)** | 100 % (97) |
| 100 | 100 % (100) | **7 % (5)** | 100 % (100) |
| 200 | 100 % (100) | **22 % (12)** | 100 % (100) |
| 500 | 100 % (100) | **50 % (37)** | 100 % (97) |

These flows are 1.5 to 4 m deep, so the radars catch all of them. With flows of 300 um/s and different depths:

| Depth of the front, m | 0.2 | 0.3 | 0.4 | 0.5 | 0.6 | 0.8 | 1.0 | 1.5 | 3.0 |
|---|---|---|---|---|---|---|---|---|---|
| Alarm | 0 % | 0 % | 0 % | 2 % | 100 % | 100 % | 100 % | 100 % | 100 % |

What this means:

- **The level radars raise the alarm.** The geophones wake them, give the start time and the direction, and make the alarm earlier.
- When every radar is dead, most flows give only a WATCH. This was a choice: a slow row of trucks looks almost the same to three geophones.
- A front lower than about 0.6 m is not detected as a flow.
- A site where no radar can look down on the water is not a good site for this design.

## Measured without a pass mark

| Test | Result | First and second judged run |
|---|---|---|
| Speed from the first alarm message only | 198 of 200 within 25 %; error 5.1 % / 14.6 / 29.7 | 200, 200 of 200 |
| Speed from the geophones only | 99 of 100 within 25 %; error 3.2 % / 11.4 / 25.1 | 100, 100 of 100 |
| **Separate herds at all three units at once**, and animals under the radars | **28 false alarms in 200** | 37, 39 |
| **Row of 5-20 trucks while all radars are broken** | **32 false alarms in 200** | 35, 22 |

The last two are real weaknesses. Site choice can reduce them: fence the unit, keep off the road.

The speed error is small because the simulated valley is simple: straight, the same speed everywhere, a clear front. In a real valley the speed changes between units. Expect worse.

## What the simulator leaves out

- Real recordings. No debris flow record near a channel in Nepal was found that could be replayed.
- Flows that shake less as they grow. This was seen at Jiangjia in China ([10.1029/2025JF008869](https://doi.org/10.1029/2025JF008869), read only as a quoted passage).
- Snow and ice on the radar, spray, foam, a tree lodged under a bridge.
- Radio shadows that change with the weather. Links are good, bad or 30 % lossy.
- Two radio frames at once always destroy each other here. Real LoRa often saves the stronger one.
