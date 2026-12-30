> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Pass marks, written before the held-out runs

This file was committed before any held-out recording was opened. The git history shows the order.
Nothing in the rule may change after this commit. A failed mark stays in the results as failed.

**Frozen rule:** `valleyalarm/data/rule.json`, version v1, SHA-256 `95ac1e84c1ac97556b7abdc8ec841e895a3472378f07cede79c047787c90d6c2`.

## What was already seen

| Data | Use |
|---|---|
| Hi-CLIMB network, June 2003; NAMASTE network, July 2015; stations KKN and EVN, May to July 2026 | development: thresholds were chosen here |
| 10 landslides (2005 to 2016) and 45 earthquakes (2010 to 2016), mostly Alaska | development |
| Simulator with seeds below 100,000 | development |
| The published notes on the 26 August 2026 collapse (place, time, size) | read before the software was written |
| Hi-CLIMB July 2003, August 2003, January 2004; NAMASTE August 2015; KKN and EVN August to mid December 2026; 9 landslides and 60 earthquakes from 2016 to 2026 | **held out**: downloaded, not looked at. One-minute samples were requested earlier to learn which stations existed. |

Development results, for comparison (they are no evidence, the thresholds were chosen on them):

- False level 1: NAMASTE 3 in 8.1 station-months, Hi-CLIMB 0 in 7.9, KKN and EVN 5 in three months.
- Real landslides: 6 of 10 found within 300 s, one more after 536 s. Real earthquakes: 0 of 39 raised level 1 (45 drawn, 39 with enough data).
- Simulated collapses in real background, 100 million m3: 28 of 40 (NAMASTE), 33 of 40 (Hi-CLIMB), 9 of 23 (KKN and EVN, two stations only).
- An early version of the planting script made the real background far too quiet, so that every slide looked easy to find. Those numbers were thrown away, and a test now guards the background level.

## Definitions

- **Found:** level 1 within 300 s of the collapse, with an estimated start within 120 s of the true start. "In time" means within 180 s.
- **Station-month:** 30.44 days of usable data from one station.
- **True alarm in real data:** the estimated start is within 120 s of a collapse in this list, and the position is no farther from it than the stated 90 % radius plus 50 km:
  26 August 2026 02:52:10 UTC (28.288 N 85.527 E); 26 August 2026 06:00:35 UTC (same place); 10 October 2026 22:37:40 to 22:38:58 UTC (28.53 N 84.94 E).
  Every other level 1 counts as false, whatever caused it.
- Shares come with 95 % Wilson intervals and rates with exact 95 % Poisson intervals. A mark is judged on the plain value; the interval is reported next to it.

## A. Real recordings, held out

| No. | Question | Pass mark |
|---|---|---|
| A1 | False level 1, two eight-station networks together (Hi-CLIMB July 2003, August 2003 and January 2004; NAMASTE August 2015) | at most 0.125 per station-month, which is one a month for eight stations. Development gave 0.19, so this may fail. |
| A2 | False level 1, KKN and EVN alone, August to mid December 2026 | at most 0.5 per station-month, one a month for two stations. Development was above this. |
| A3 | Collapse of 26 August 2026, 02:52:10 UTC, from KKN and EVN | level 1 within 180 s, position error at most 100 km, not withdrawn |
| A4 | Second slide 26 August 06:00:35 UTC, and the 10 October 2026 collapse | no mark, reported either way: smaller, and only two stations |
| A5 | The 9 held-out landslides | level 1 within 300 s for at least half of those with three or more usable stations |
| A6 | The held-out earthquakes, magnitude 3.8 to 6.6 | level 1 for at most 5 % |

## B. Simulated collapses added to real held-out background

60 random windows per network, five sizes in each window, seed 1.

| No. | Question | Pass mark |
|---|---|---|
| B1 | 100 million m3, each eight-station network | at least 70 % found |
| B2 | 30 million m3, each eight-station network | at least 60 % found |
| B3 | Time to level 1 for those found, all sizes | median at most 90 s, and at least 90 % within 180 s |
| B4 | True alarms withdrawn later | at most 2 % |
| B5 | KKN and EVN alone, all sizes | no mark: two stations are known to be too few |

## C. Fully simulated (invented eight-station network, seeds from 110,000)

| No. | Question | Pass mark |
|---|---|---|
| C1 | 100 million m3 near a watched valley | at most 10 % missed |
| C2 | One station lost, clock errors of 5 s, or 5 % of the data missing (three tests) | at most 15 % missed in each |
| C3 | False level 1 on simulated days without a collapse | at most 0.1 per station-month |
| C4 | Flow at 0.6 to 2.2 times the table travel time | level 2 in at least 90 %; after level 2 the announced range holds the true arrival at 80 % of places or more |
| C5 | Two collapses at the same time | at least one alarm in 95 %. No mark for one alarm each: the trial runs already showed that a second collapse within about four minutes is mostly swallowed by the first alarm. |
| C6 | Second key by chance, at an assumed 0.1 outages per site and day | at most 1 % of false level 1 reach level 2 |
| C7 | The same after an earthquake that cuts sites one after the other | no mark. The trial runs already showed that this is the weak spot of the silence key (up to a quarter of cases). |

Simulated numbers say how the software behaves if the simulator is right. They are not evidence about real slopes.

## Commands

```bash
python scripts/real_data.py background hiclimb2003 2003 7 8 --data ARCHIVE --out results/real
python scripts/real_data.py background hiclimb2003 2004 1 --data ARCHIVE --out results/real
python scripts/real_data.py background namaste2015 2015 8 --data ARCHIVE --out results/real
python scripts/real_data.py background nepal_open 2026 8 9 10 11 12 --data ARCHIVE --out results/real
python scripts/real_data.py events slide held --data EVENTS --out results/real
python scripts/real_data.py events quake held --data EVENTS --out results/real
python scripts/real_data.py plant hiclimb2003 2003 7 8 --data ARCHIVE --out results/planted
python scripts/real_data.py plant namaste2015 2015 8 --data ARCHIVE --out results/planted
python scripts/real_data.py plant nepal_open 2026 8 9 10 11 --data ARCHIVE --out results/planted
python -c "from valleyalarm.simulate.campaign import run; run('results/simulated')"
```
