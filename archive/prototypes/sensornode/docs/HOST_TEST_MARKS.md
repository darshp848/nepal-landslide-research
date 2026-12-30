> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Host tests: scenarios and pass marks

Written before the first scenario was run. Seeds 1 to 50 are for development. The judged runs use seeds from 1001 up (after later changes: from 2001 up, then from 3001 up), which are not looked at while tuning.
Any later change to a mark or a scenario is listed at the end, with the reason.

**What these tests can show:** that the firmware does what the design says when it meets signals of the published size.
**What they cannot show:** how often a real river, road or animal will fool it. All signals here are synthetic. A run with 0 failures in 200 still allows a true
rate of up to 1.5 % per event (95 % limit).

Units stand 1000 m apart, 30 m from the channel, unless the row says otherwise.

Letters such as S42 are rows in `SIGNALS.csv`, where the source, quote and check status are.

## Flows that must raise an alarm

"In time" means that the gateway has the ALARM message no later than 15 s after the front passes the second working unit, unless the row says otherwise.

| Test | Signal | Runs | Pass mark |
|---|---|---|---|
| flow_small | 1 s RMS about 100 um/s at 15 m (S04-S06), 3-8 m/s, 1-2 m high (S81, S82) | 200 | 95 % in time |
| flow_medium | 500 um/s at 15 m (S13, S14), 5-15 m/s, 1.5-4 m | 200 | 98 % in time |
| flow_huge | 3 mm/s at 15 m (between S07 and S14, assumed for a valley-filling flow), 30-50 m/s, 10-30 m; each unit is destroyed 5 s after the front reaches it | 200 | 95 % before the front reaches the third unit |
| flood_slow | 9 m in 30 min (S72), 3-6 m/s, weak shaking | 100 | 95 % within 5 min of the start of the rise at the second unit |
| flow_after_quake | an earthquake, then flow_medium 2 to 6 min later | 200 | 95 % in time |

## Direction and speed

| Test | Signal | Runs | Pass mark |
|---|---|---|---|
| speed | flow_small, flow_medium and flow_huge signals mixed, 3 to 48 m/s, the ground at each unit 0.7 to 1.4 times as lively as average | 200 | In 90 % of the runs, the last STATE message at the gateway gives the right direction and a speed within 25 % of the true mean speed between the units |

## Things that must not raise an alarm

| Test | Signal | Runs | Pass mark |
|---|---|---|---|
| truck | one loud truck (S41-S44), road 20-100 m from the units, 4-14 m/s | 200 | 0 alarms |
| convoy | 5 to 20 trucks | 200 | 0 alarms |
| rain | 1 h of drops on the ground, river noise up to 4 times louder (S35), river up to 2.8 m/h (S78) | 100 | 0 alarms |
| animal | herd walking by, steps to 60 um/s (S47, S51 with a margin), one animal standing under a radar | 200 | 0 alarms |
| quake | M5 type: peak 0.5-10 mm/s (S54, S55), S minus P 3-15 s, below 1 min (S57) | 200 | 0 alarms |
| quake_big | M7.8 type: peak 100-400 mm/s (S56), shaking for minutes | 200 | 0 alarms |
| upstream | a source as strong as flow_medium that moves up the valley at 3-15 m/s, without a change in water level | 200 | 0 alarms |
| quiet | 24 h of river noise | 12 | 0 alarms, at most 1 WATCH a day |

## Broken parts

| Test | Fault | Runs | Pass mark |
|---|---|---|---|
| dead_sensor | each of: coil open, coil shorted, mass jammed, noisy cable, converter frozen, converter silent, radar silent, radar frozen, radar without echo | 9 x 4 | Reported to the gateway within 10 min (coil faults: 6.5 h, noisy cable: 60 min, frozen radar: 3 h). 0 alarms |
| dead_sensor_flow | one of these faults in one unit, then flow_medium | 9 x 25 | 95 % in time |
| dead_unit_flow | one unit dead from the start, flow_medium | 200 | 95 % in time |
| two_dead_flow | two units dead, flow_medium | 100 | 0 alarms, and 95 % give WATCH with reason `single_alone` |
| dead_link_flow | 30 % of all frames lost, flow_medium | 200 | 95 % in time |
| relay_flow | unit 1 can reach only unit 2, unit 2 is the only one that reaches the gateway | 100 | 95 % in time |
| battery_empty | the battery of one unit runs down | 50 | The gateway has the "switching off, battery empty" message before the unit goes silent, and calls the silence `battery`, in 98 % |
| swept_away | units destroyed in flow_huge | 200 | The gateway calls the silence `after_shaking` in 95 % |
| watch_mode | gateway asks for frequent signs of life, then a unit dies without warning | 50 | Silence reported within 2 min in 95 % |
| drill | drill and self test commands | 20 | All three units answer, marked as test; the alarm output never switches |
| forged | changed, replayed and wrong-key frames | 20 | None accepted |

## Measured without a pass mark

- `misses`: share of flows that raise an alarm against flow strength, from 5 to 500 um/s at 15 m.
- `convoy_blind`: the convoy test with all three radars broken. The design accepts some false alarms here instead of going deaf.

## Changes before the first run

The rows `speed`, `upstream`, `battery_empty`, `swept_away` and `watch_mode`, and the spacing of 1000 m (was 700 m), were added on 2026-12-24 before any scenario had been run.
They follow a request from the project's coordinating session, which suggested "direction right and speed within 25 % in at least 90 of 100 simulated flows,
with fewer than 2 false triggers in 100 nuisance cases". The marks here for nuisance cases are stricter: 0 alarms in each row.

## Changes after the first run

No pass mark was changed. These are the changes to the firmware and to the simulator, in order.

### Found on the development seeds

| What went wrong | Cause | Change |
|---|---|---|
| False alarms: `truck` 2 of 50, `convoy` 7 of 50 | Long wake-up frames jammed the channel, so a working neighbour looked lost, which counted as evidence | Wake-up frames at most once a minute. A lost neighbour is evidence only after strong shaking (250 um/s) and six missed votes |
| `animal` raised 13 alarms in 50 | **The scenario was wrong:** it put a separate herd at all three units, 1 km apart, at the same moment. The mark says "a herd walking by" | One herd that walks past. The harsher version stays as `herds_everywhere`, measured without a mark |
| Triggers from footsteps | The lowest trigger level was 12 um/s | 20 um/s, after comparing both on the development seeds |
| `drill`: only one unit's answer arrived | All units answered at the same moment | Longer random waits, short frames |

### First judged run, seeds 1001 and up, commit 31bcb60

Every judged row passed (`dead_sensor_flow` 224 of 225, all others without a miss). The firmware was then changed for reasons that these tests had not shown:

| Reason | Change |
|---|---|
| The LD2413 manual says a new distance takes 2.4 s to settle. The firmware believed the first readings | It waits 3 s. The simulator now copies the slow settling |
| The last sign of life of a watch announced the long interval once. If that frame was lost, the unit looked dead | It is announced in the last few frames |
| The ADS1220 really makes 173.1 samples a second, within 2 %, not 175. The start time of shaking was counted in samples, so it could be 3 to 9 s wrong after five minutes | The start time is taken from the crystal clock. In the simulator every unit now has its own converter rate, crystal error and switch-on time |
| With separate clocks `drill` failed. The random radio delays of neighbours were almost equal, and the same in every simulated run | A better random generator, mixed with each unit's own clock, and a longer random wait. The self-test result is sent twice |

### Second judged run, seeds 2001 and up, commit 0e449e2

Every judged row passed again. Then the circuit was worked out in detail, and more faults came to light **that the simulator had hidden, because it was kinder than the real parts**.
Each was first put into the simulator, to see the test fail, and then corrected:

| Fault | With the fault in the simulator | Change |
|---|---|---|
| The charger BQ25185 cuts the battery off at 3.0 V. The firmware said goodbye at 2.70 V, so never | `battery_empty` 0 of 50 | Goodbye at 3.10 V, low battery notice at 3.20 V |
| The coil test current left through the measuring input. The 1 kohm protection resistor there would count as coil resistance, so every good geophone would be reported as "cable open" | `dead_sensor` 0 of 7 | The current leaves through its own pin, AIN2 |
| The 3.3 V regulator planned for the radar box gives 600 mA, the radar draws up to 740 mA in bursts | not simulated: `hardware/calc/radar_supply.py` | Converter and 2200 uF inside the radar box |

A fourth one was found after the last run and needs no change to the firmware: the RS-485 driver in the main box was on a supply that reaches 4.5 V in the sun. It now has its own switch.

So the results that count are from **seeds 3001 and up**, run once on the final firmware. They are in `HOST_TEST_RESULTS.md`.
