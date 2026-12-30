> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Results against the pass marks

**9 of 15 marks met, 6 failed:** A2, B1, B2, C1, C2 and C5.

The marks are in [PREREGISTRATION.md](PREREGISTRATION.md), committed in `06daefc` before any held-out recording was opened. The rule (v1, SHA-256 `95ac1e84…`) was not changed afterwards.
Research software: none of this shows that people would be safe.

## A. Real recordings, held out

| No. | Mark | Result | |
|---|---|---|---|
| A1 | At most 0.125 false level 1 per station-month, two eight-station networks | 2 in 31.99 station-months = **0.063** (95 % interval 0.008 to 0.226). Hi-CLIMB 1 in 24.43, NAMASTE 1 in 7.56 | **met**, but the interval reaches beyond the mark |
| A2 | At most 0.5 per station-month, KKN and EVN alone | 8 in 7.21 station-months = **1.11** (0.48 to 2.19) | **failed** |
| A3 | 26 August 2026, 02:52:10 UTC: level 1 within 180 s, at most 100 km off, not withdrawn | level 1 at 02:53:00, **50 s**; **81 km** off; stated 90 % circle 360 km; not withdrawn; size class XL, "roughly 90 to 559 million m3" (published: about 100) | **met** |
| A4 | no mark | Slide of 26 August 06:00:35: missed, too weak even for a watch. Collapse of 10 October: not testable, EVN has no data that day | |
| A5 | Level 1 within 300 s for at least half of the landslides with three or more stations | **5 of 8** (interval 31 to 86 %), after 31 to 87 s, 6 to 69 km off | **met** |
| A6 | Level 1 for at most 5 % of the earthquakes | **0 of 60** (interval 0 to 6 %) | **met** |

![Level 1 on real recordings](results/real/false_alarms.png)

What set off the false alarms (looked up in the USGS catalogue after the run; a match in time, not a proof): seven of the eight on KKN and EVN came with the first waves of earthquakes of magnitude 5.5 to 7.8, 5,200 to 7,700 km away.
Two stations cannot tell that such waves come steeply from below. The other three have no convincing cause. Tables: `results/real/*_explained.csv`.

Landslides found: Lamplugh 2016, Yakutat 2023, Taiwan 2025, Tracy Arm 2025, Yukon 2026. Missed: Karrat 2017 (three stations, the third at 298 km), Elliot Creek 2020 (three stations, none closer than 111 km), Iliamna 2019 (eight stations, the nearest at 26 km: position step rejected it).
Dickson Fjord 2023 had one station and does not count. The watched region was centred up to 45 km (north-south) and 0.8 degrees of longitude away from each event, so the centre gives no hint; still, for known events we know when to look.

## B. Simulated collapses added to real held-out background

60 random windows per network, five sizes in each. Interval: 95 %.

| Volume, million m3 | Hi-CLIMB, 8 stations | NAMASTE, 8 stations | KKN and EVN, 2 stations |
|---|---|---|---|
| 3 | 9 of 60 | 3 of 60 | 0 of 60 |
| 10 | 37 of 60 | 20 of 60 | 5 of 60 |
| 30 | 48 of 60 | 29 of 60 | 6 of 60 |
| 100 | 52 of 60 | 40 of 60 | 19 of 60 |
| 300 | 52 of 60 | 47 of 60 | 26 of 60 |

| No. | Mark | Result | |
|---|---|---|---|
| B1 | 100 million m3: at least 70 % found in each eight-station network | Hi-CLIMB 87 % (76 to 93), NAMASTE **67 %** (54 to 77) | Hi-CLIMB **met**, NAMASTE **failed** |
| B2 | 30 million m3: at least 60 % | Hi-CLIMB 80 % (68 to 88), NAMASTE **48 %** (36 to 61) | Hi-CLIMB **met**, NAMASTE **failed** |
| B3 | Median delay at most 90 s, at least 90 % within 180 s | median 53 s, 337 of 337 within 180 s | **met** |
| B4 | At most 2 % of true alarms withdrawn | 0 of 337 | **met** |
| B5 | no mark | two stations: see table. In 15 of the 60 windows one of the two was not working | |

The median position error is 12 km (Hi-CLIMB), 24 km (NAMASTE) and 69 km (two stations). The stated 90 % circle held the true place in 191 of 198, 116 of 139 and 56 of 56 cases, so it is too small for NAMASTE.
Most missed collapses of 100 million m3 and more were loud enough. The position step turned them down: placed outside the region, or taken for slowly passing waves.

![Time to level 1](results/planted/delay_hiclimb2003.png)

![Time to level 1](results/planted/delay_namaste2015.png)

## C. Fully simulated

Collapses, background, stations and valley sensors are all simulated or invented. These numbers test the software, not nature.

| No. | Mark | Result | |
|---|---|---|---|
| C1 | At most 10 % of 100 million m3 collapses missed | **20 %** missed, 80 of 100 found (interval 13 to 29 % missed) | **failed** |
| C2 | At most 15 % missed with one station lost, with 5 s clock errors, with 5 % of data missing | **21 %**, **17 %**, **38 %** (n = 100 each; the runs without a fault gave 12, 20 and 15 %) | **failed**, all three |
| C3 | At most 0.1 false level 1 per station-month | 0 in 15.58 station-months (interval 0 to 0.24) | **met**, but too short to prove 0.1 |
| C4 | Flow at 0.6 to 2.2 times the table time: level 2 in at least 90 %; then at least 80 % of places inside the announced range | 240 of 240; 100 % of places | **met** |
| C5 | Two collapses at the same time: at least one alarm in 95 % | **79 of 100** | **failed** |
| C6 | 0.1 outages per site and day: at most 1 % of false level 1 reach level 2 by silence | 24 of 4,000 = 0.6 % (0.4 to 0.9) | **met** |
| C7 | no mark | Earthquake that also cuts 20 % of the sites: 6 to 28 % reach level 2, depending on how fast they fall silent. With 50 %: 6 to 56 % | weak spot |

C4 uses four simulated collapses that had already raised level 1, with ten different flows each at every speed. It says nothing about collapses that were missed.
At level 1, before any sensor has timed the flow, the announced range holds only if the flow is as fast as in the table: 100 % of places at factor 1.0, 46 % at 0.8, 23 % at 1.3, none at 1.7.

| Volume, million m3 | Found | Median delay, s | Median position error, km |
|---|---|---|---|
| 3 | 20 of 100 | 66 | 10 |
| 10 | 44 of 100 | 60 | 10 |
| 30 | 59 of 100 | 60 | 15 |
| 100 | 80 of 100 | 60 | 17 |
| 300 | 87 of 100 | 60 | 18 |

![Missed by size](results/simulated/miss_by_size.png)

![What breaks it](results/simulated/stress.png)

**Distance** (100 million m3, anywhere within 260 km of the centre):

| Third station at, km | Found | Median delay, s | Median position error, km |
|---|---|---|---|
| 0 to 50 | 5 of 5 | 56 | 7 |
| 50 to 100 | 58 of 70 | 60 | 15 |
| 100 to 150 | 85 of 109 | 76 | 40 |
| 150 to 200 | 73 of 124 | 90 | 78 |
| 200 to 250 | 42 of 77 | 103 | 102 |
| over 250 | 5 of 15 | 120 | 127 |

Far from the network the 90 % circle is much too small: beyond 150 km it held the true place in 47 of 120 cases.

**Two events at once** (100 million m3, n = 100 each):

| Seconds apart | Second collapse: any alarm | One alarm each | Nearby earthquake of magnitude 4.5 instead: collapse found | ... and then wrongly withdrawn |
|---|---|---|---|---|
| 0 | 79 | 0 | 3 | 0 |
| 30 | 75 | 0 | 17 | 8 |
| 60 | 83 | 0 | 71 | **43** |
| 120 | 85 | 0 | 80 | **51** |
| 300 | 90 | 61 | 80 | 0 |
| 600 | 92 | 64 | 80 | 0 |

The withdrawals by a following earthquake were not foreseen. They were found after the freeze, so they stand as they are.

![Flow speed](results/simulated/flow_speed.png)

![Second key by chance](results/simulated/silence_by_chance.png)

## Mistakes made on the way, and what changed

- The first planting script made the real background far too quiet, and nearly every slide was "found". Found and thrown away before the freeze; `test_planting_adds_the_event_and_leaves_the_background_alone` now guards it.
- A true alarm (Bingham Canyon 2013) was first withdrawn when a second, larger pulse arrived. Fixed on development data before the freeze.
- Two slides 30 s apart were first counted as "both found" although only one alarm was raised. The count was corrected before the freeze.
- After the held-out runs only wording was changed: a level 2 raised by a silent site no longer says that a flow was confirmed. No decision depends on it.
- The preregistration says 45 development earthquakes; 45 were drawn, but data exist for 39.

## Repeat it

The commands are at the end of [PREREGISTRATION.md](PREREGISTRATION.md). Archives are downloaded with `scripts/fetch_archive.py` and `scripts/fetch_events.py`; the causes of false alarms come from `scripts/explain_alarms.py`.
