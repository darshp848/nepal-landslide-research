> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Status of slopecam, 24 December 2026

## Pass marks
Settings were frozen before judging; the judging scenes got their seeds from the hash of the freeze commit. Tables: `results/`.

| Mark | Version 1 | **Version 2, last freeze (counts)** |
|---|---|---|
| **M1** 5 cm found within 24 h, 9 of 10 | 2 km 15 of 15, 3 km 16 of 16: pass | 2 km 16 of 16, 3 km 18 of 18: **pass** |
| The same with blind days counted as misses | 16 of 20, 16 of 20 | 17 of 20, 18 of 20 |
| **M2** at most 1 false "moved" in each 30 days | 2 km 0, 0, 0, 0; 3 km 0, 1, 0, 0: pass | 2 km 0, 0, 0, 0: **pass**. 3 km 0, 2, 1, 2: **FAIL** |
| **M3** "cannot see" when more than half hidden, 95 % | 1281 of 1281: pass | 1207 of 1207: **pass** |
| Clear pictures wrongly called blind (no mark) | 17 of 1110 | 28 of 1103 |
| **M4** stop if still scatter is above 5 cm at 2 km | 0.6 cm, worst zone 0.8: no stop | 0.7 cm, worst zone 0.9: **no stop** (3 km: 1.4, worst 1.7) |
| Power under 0.5 W on average (aim) | | estimate 0.03 W, bad case 0.08 W, without camera standby and with guessed modem: **likely, not measured** |

Version 1 had an easier made-up air and failed on real pictures; its passes mean little. To repeat it, check out the commit in `results/freeze_commit.txt` and run `scripts/judge.sh`; for version 2, the last commit in `results/freeze2_commit.txt` and `scripts/judge2.sh`.

**About the false alarms at 3 km:** 5 episodes in 4 runs, 13 of 520 pictures with a verdict. In the hard cases, too, still slopes were called MOVED on a few days, most of them in the first week, when only a few pictures are known. The likely cure is to wait for more pictures before the first verdict. It was not applied, because it came after the last freeze.

**A verdict (STILL or MOVED) came in only 35 to 47 % of the hours.** The rest was cloud, or the first days of learning.

| Uneven bending of light at 3 km, compared with the judged amount | Middle scatter | 5 cm shifts found | False episodes in 20 days |
|---|---|---|---|
| half | 1.3 cm | 4 of 4 | 2 |
| double | 2.4 cm | 3 of 4 | 4 |
| four times | 4.3 cm | 2 of 4 | 3 |

One scene each, not a pass mark.

**Hard cases, version 2, one new scene each at 3 km** (`results/version2_hard_cases.txt`); all came out as written down beforehand:

| Case | Result |
|---|---|
| Creep 1 cm a day | MOVED on most clear days from 7 cm in total; 14.7 cm measured, 14.5 true |
| Creep 5 cm a day | MOVED on every clear day; 73.7 cm measured, 72.5 true |
| Jump of 75 cm | MOVED; 72 cm measured |
| 20 cm during 12 blind days | MOVED on the first clear day; 20 cm measured |
| Camera knocked by 130 px | works on |
| Snow on the first two days | first verdict on day 4, with false MOVED on days 4, 5 and 7 |

## Real pictures
Suldenferner, Italy (CC BY 4.0). One picture at a time, 215 microradians a pixel, about 7 times coarser than our camera. Results are therefore in pixels: 0.54 px is what 5 cm at 3 km would be for our camera. "Still rock" was outlined by eye; nobody surveyed it. The same slope and camera all four years, so this is one place, not four.

| Series | Role | Still rock falsely MOVED | Planted shifts found, where the zone could be measured |
|---|---|---|---|
| 2015, hourly, second part | judged version 1 | **7 false episodes in 16 days**, after snow | 22 of 30 |
| 2015, hourly, 24 days | then used to repair it | 1 episode | 50 of 50 |
| 2016, daily, 4 months | judged freeze 1 of version 2 | 2 pictures, but **most zones blind all summer** | 11 of 17 |
| 2016 again | after the repair | 7 pictures | 86 of 87 |
| 2017, daily, 3 months | judged freeze 2 | 10 pictures, **one zone 13 px off** | 21 of 31 |
| 2017 again | after the repair | 8 pictures, one zone | 21 of 31 |
| **2018, daily, 10 weeks** | **judged the last freeze** | **4 pictures, one zone** | **17 of 21** (see below) |

- **The glacier moves, the rock does not.** 2016: the rubble-covered ice went down by 4 to 7.5 px in four months, still rock changed by less than 0.5 px.
- **The camera was really turned** by 474 px on 30 June 2018. The program found its zones again after two days, to about 0.2 px. My planted shifts did not follow the turn, so only those before it count; the raw score, 20 of 44, is in `results/real_daily_2018_judging.txt`.
- **"Cannot see":** 22 of 22 real pictures that I had judged by eye as clearly more than half hidden were called blind.
- **A real landslide**, Grabengufer in Switzerland (CC BY 4.0), 18 weekly steps: about 1.2 to 1.5 px a week downhill in nearly every week, still rock 0.04 px or less. In two bad-weather weeks this simple script, which has no blindness check, gave nonsense.

## Run here
- All results above, 18 automatic tests, and one skeptical review by a second program session. It found 12 faults by experiment; the worst are repaired and have tests: steady creep faded into STILL, jumps beyond the search range were lost, movement during long cloud was forgotten, a big knock blinded it for good, a wrong clock silenced it for years.
- Phone test on **made-up** photos: typical error of one photo 0.3 mm at 5 m, 0.5 mm at 10 m, 1.1 mm at 15 m.
- Methods compared on tuning scenes (`results/tuning_methods.md`): plain correlation, PyTrx's optical flow, intensity correlation, orientation correlation (ImGRAFT). "Ensemble correlation" from fluid mechanics (Meinhart and others 2000, doi 10.1115/1.483256) was tried for the measurement and was **not** better, because a moving block seldom fills a zone; it is still used to find the camera's turning. Plain correlation pulls towards whole pixels by up to 0.09 px.

## Calculated
- 5 cm is 0.81 px at 2 km and 0.54 px at 3 km (1.55 um pixels, 50 mm lens).
- Air: a change of 0.01 C per metre in the temperature profile bends the view by about 3 cm at 3 km. Most of it hits still rock and slope alike and cancels.

## Power, estimated
- measured here, one core: reading 8 pictures of 12 Mpx 0.39 s, measuring 421 patches against 4 references 0.62 s
- one reference on the card: 1.9 MB
- likely: board 12 times slower (guess): 12 s of computing, awake 92 s an hour, 171 J an hour; average in daylight 0.055 W, over 24 h with 11 bursts 0.029 W
- bad case: board 40 times slower (guess): 40 s of computing, awake 230 s an hour, 582 J an hour; average in daylight 0.169 W, over 24 h with 11 bursts 0.082 W
- Not included: reading references from the card, start of Python, heating, a camera that stays on. Boot time, modem and the speed of the board are guesses.

## Reported by others
- Board power: about 0.6 W idle, 1.1 W with one busy core, about 0.7 W more for a running camera ([CNX Software, 9 December 2021](https://www.cnx-software.com/2021/12/09/raspberry-pi-zero-2-w-power-consumption/), partly from reader comments). Clock board asleep: about 0.5 mA (shop page of the Witty Pi 4 Mini).
- Cloud: 31 % of monsoon satellite looks were clear, longest blind stretch typically 25 days (`docs/notes/fable_hardware.md`).

## Guessed
- **How unevenly air bends the light across the picture.** The marks at 3 km depend on it: the table above shows the false alarms growing with it. Only a camera at a real site can settle it.
- The made-up weather (blind spells there are mostly under 4 days, except in the "gap" case), snow, camera turning, and that a small board is 12 to 40 times slower than this machine.
- That 5 trials in the same scene count as separate trials. They share rock and weather, so 4 scenes a distance are the more honest number.

## Only designed or missing
- **No hardware.** No camera, housing, solar panel, modem or licence was tested. Nothing ran on a small board.
- Taking the pictures and sending the message are left to two commands outside this folder.
- Rain drops, dirt or ice on the lens, lens distortion, plants, and shadows cast by other mountains are not in the made-up pictures.
- Zones must be outlined by a person who knows which rock is still. If the "still" rock moves too, the program is wrong.
- After days in which a zone could not be recognised, it goes on from the last known position and sets the fault bit "restarted": movement in between is then unknown.
- Creep: MOVED is shown for 3 days for each 5 cm crept, then starts again; the total since the start is always in the message.

## Next
1. The phone test. 2. A camera and a hand-moved board on a quarry wall 2 to 3 km away for 30 days, as in `docs/notes/fable_hardware.md`. 3. Only then a site.

## For the other builds
- Radio: frame of `sensornode/docs/message.md` with the new **type 6**; older readers drop it. By reading its source, the sensor unit's decoder refuses unknown types; not run against it. Bytes 9 to 23: state (2 bits) and zone (6 bits), clear %, pictures, right mm (16 bits), down mm (16 bits), error mm, total cm, battery mV (16 bits), zones moved, faults, zones not recognised, age in 10 min.
- Fault bits: 1 no pictures, 2 memory lost, 4 program, 8 clock, 16 restarted, 32 key not found.
- **No site line is written**, on purpose: `valleyalarm` reads metres as water level, and a slope camera must never raise the live alarm. The gateway should pass type 6 to a person.
