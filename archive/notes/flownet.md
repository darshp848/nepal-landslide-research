> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# flownet: alarm the valley instead of predicting the mountain
Planning study, 24 December 2026. Exact sites are for local authorities. No named slope is said to be about to fail.

## Read this first (added 24 December, after later tests)
- **Do not quote the 91 % and 89 % for two seismic stations.** They assume every collapse in range is recognised in 3 minutes. Our own later tests did not support that: multi-station software caught 6 of 17 new large collapses (`netalarm.md`), one- and two-station rules 5 to 9 of 32 (`recheck.md`).
- An independent simulation (Sah, preprint 10.22541/essoar.15013667/v1, not reviewed) names the right valley with 5 minutes to spare in 59 % of cases with one sensor in each of 14 valley heads. Not the same measure.
- **"Half become long flows" has no support** (`farflow.md`, 24 December): it counted dams and short debris flows too. Nothing solid replaces it for the Himalaya; read every figure that depends on it as a scenario.
- What stands: valley sensors are needed; places within about 10 km of the source are very hard to help; sensors in the river channel have the better false-alarm record. At Illgraben, Switzerland, 1 of 20 alarms in 2007 was false (10.1007/s11069-008-9303-x).

## Answer
1. **What you install matters more than where.** In the model, two seismic stations inside the valley with a 3-minute automatic alarm give people reached within an hour 91% (Trishuli) and 89% (Budhi Gandaki) of the minutes that a perfect alarm would give. Ten well-placed stream posts give 70% and 66%. Two stations at random river sites still give 85%. This check was added, not pre-set, and rests on an assumed detection range. At half that range, chosen sites give 82% and random ones 70-74%.
2. **The clever siting method is not clearly better overall.** For all people, greedy selection beat the best simple rule (even spacing) by 28% with 5 stream posts and 14% with 10 in Trishuli, but only by 5% and 4% in Budhi Gandaki. My mark was 10% at both sizes, in both valleys.
3. **It does pay for people close to the mountain**: 61-95% more people-minutes than the best simple rule. That score was added after a trial run.
4. **Some cannot be saved by any alarm.** Even with an alarm 1 minute after the collapse, 9% (Trishuli) and 18% (Budhi Gandaki) of the people reached within an hour could not walk out in time. Over all people it is 1% and 2%.

Map *(original reference outside this export)*

## Method
**Collapses.** 3,000 simulated collapses per valley to choose sites and 3,000 others to score them. They start anywhere steeper than 35 degrees above 4,000 m. Volumes are 1-200 million m3 from a power law with exponent 0.4-0.9 [1, 2]. Half become long flows, as in published Asian cases [3]; the rest stop at Scheidegger's reach [4].

**Travel time.** Rickenmann's published speed and discharge laws [5], with three numbers fitted to Chamoli 2021 [6], Seti 2012 (press and NGO times) and South Lhonak 2023 [7]. The fitted speed factor is 0.93 (1 = published law). Melamchi 2021 was not used: I found no timed arrivals.

**Detection.** Stream posts (geophone and radar level) alarm 1 minute after the front comes within 1 km, and work 95% of the time. Published systems caught every event in small tests [8, 9]. Regional seismic: detectable to 100 km for the 27 million m3 Chamoli collapse [10]; I assumed the range shrinks with the square root of volume. A 3-minute delay matches a system in Alaska [11].

**Score.** People in the modelled flood times useful minutes (arrival minus alarm minus 2 minutes of delivery, capped at 60). This score guarantees greedy selection at least 63% of the best possible [12]. Here it reached at least 96%.

**People.** Mapped buildings times 4.18 people. See the fault noted below.

## Pre-set tests
I had read the 2026 arrival times in the packet before writing the marks. The 2026 tests are therefore "not fitted", not "blind".

| Test | Mark | Result | |
|---|---|---|---|
| T0 Greedy vs brute force, 3 sensors | at least 95% | 98.9% and 100% | pass |
| T1 Fit events, each left out in turn | error at most 35%, 80% inside range | 14%, 5 of 6 | pass |
| T2 26 August arrivals | 5 of 6 inside, bias within 30% | 6 of 6, 24% slow | pass |
| T3 11 October, Salleri | median 7-17 min | 27 min (16-43) | **fail** |
| T4 Greedy clearly better, Trishuli | 10% at 5 and 10 posts | +28% (25-32), +14% (13-16) | pass |
| T4 same, Budhi Gandaki | same | +5% (4-6), +4% (3-5) | **fail** |
| T5 Same verdict in both valleys | yes | no | **fail** |
| T7 Lose the most useful of 10 posts | keep 80% | 95% and 98% | pass |
| T7 Sites chosen with speed x0.67 or x1.5 wrong | keep 90% | over 99% | pass |

If the existing distant stations already work, greedy beats even spacing by only 13% and 6% (Trishuli) and 3% and 2%.

**Fault found and fixed.** WorldPop shows no people in Samagaun, Jagat, Machha Khola, Soti Khola or Langtang, where buildings are mapped. I replaced it and reran everything. On WorldPop, Trishuli also failed T4 (+15%, +9%), so that pass depends on the population map.

![Curves](../cloud/flownet/flownet_curves.png)

## Gain against number of stream posts
People-minutes as a share of a perfect alarm (70,000 per collapse in Trishuli, 44,000 in Budhi Gandaki).

| Posts | 1 | 3 | 5 | 10 | 20 |
|---|---|---|---|---|---|
| All people, Trishuli / Budhi Gandaki | 78 / 70% | 88 / 90% | 93 / 95% | 96 / 97% | 98 / 98% |
| Reached within 60 min | 26 / 24% | 48 / 43% | 56 / 52% | 70 / 66% | 79 / 74% |

The first posts fall near Syabrubesi, the border port and Rukar on the upper Kyirong river; in Budhi Gandaki near Nyak Phedi and below Arughat (`flownet_sites.csv`, 1 km reaches). Some best sites are in China. Using Nepal only costs about 2% or less, and 3-8% for near people.

## What it would have meant in 2026
Reported arrival times, 2 minutes of delivery included. Two events prove nothing.

| Useful minutes | Alarm at | Border | Timure | Syabrubesi | Betrawati |
|---|---|---|---|---|---|
| Actual SMS, 26 Aug | 38.5 | 0 | 0 | 0 | 10 |
| 5 chosen posts | 5.4 | 0.3 | 5 | 11 | 41 |
| 5 posts, border first | 8.5 | 0 | 2 | 8 | 38 |
| Distant seismic, 3 min | 3.3 | 2 | 7 | 13 | 43 |

On 11 October five chosen posts would have alarmed at 7 minutes, leaving about 3 at Salleri. The best simple rule did the same.

## Who can get out
![People](../cloud/flownet/flownet_people.png)

With 3 minutes to react, then walking on the DEM, the share of people reached within an hour who get out is 31% and 22% with August's 38-minute alarm, 72% and 62% with ten chosen posts, and 86% and 75% with two valley seismic stations.

- The walk is short: a median of 2-3 minutes from below 30 m to above it in the riverside towns, 4-6 for the slowest tenth.
- With 10 minutes to react instead of 3, even a perfect alarm saves only 82% and 71%.
- Samagaun is hardest: the flow arrives in 2-47 minutes, and a perfect alarm lets only two thirds out.
- **Mobile network blocked:** sirens alone, 1 km reach each, deliver 40% and 36% of people-minutes with 10 sirens, 56% and 52% with 20.

## False alarms
Zero false alarms in three seasons [8] still allows about 1 a year per site, so up to 10 a year for 10 posts. Requiring two posts to agree keeps 88-93% of the overall score but only 39-43% for near people. Also, about 45% of simulated collapses flood nobody, so a seismic alarm alone would cause needless evacuations.

My inference: use seismic stations for a first alert near the mountain, and stream posts to confirm or cancel it downstream.

## Limits
- The seismic result assumes one station can tell a collapse from an earthquake within 3 minutes. That is unproven here, and two stations locate events poorly.
- The assumed range misses the October collapse from Kakani (88 km), though it was reportedly recorded seismically, so it may be too cautious for distant stations.
- Flow was too slow in the model for October. Near the source, real warning times are probably shorter than given here.
- Flood height is rough. The modelled rise at Galchhi was 14 m (3-45) against 8.5-9 m reported. Halving it leaves the verdicts unchanged.
- Only residents are counted, not workers, trekkers or traffic. The hydropower list (`flownet_hydropower.csv`) is incomplete. Roads were used only to test site access.
- Landslide dams, lake bursts, power supply and cross-border data sharing are not modelled.
- A few large collapses (5%) hold about 70% of the people at risk, so differences of a few percent are noise.

**Is it new?** Not the method: greedy siting is used for tsunami sensors [13], and flood sensor siting exists [14]. A short search found no such study for collapses in these valleys.

## Next step
Run a 3-minute detector on archived records from the open Nepali stations: the two 2026 collapses, plus a year with none. That would measure range and false alarms, the two numbers this result rests on.

## Sources
1 Fei 2023, 10.1016/j.enggeo.2023.107239. 2 Corominas 2018, 10.1007/s10346-017-0910-z. 3 Zhong 2024, 10.1007/s10346-024-02421-7. 4 Scheidegger 1973, 10.1007/BF01301796. 5 Rickenmann 1999, 10.1023/A:1008064220727. 6 Shugar 2021, 10.1126/science.abh4455. 7 Sattar 2025, 10.1126/science.ads2659. 8 Coviello 2019, 10.1029/2018JF004683. 9 Chmiel 2021, 10.1029/2020GL090874. 10 Cook 2021, 10.1126/science.abj1227. 11 Karasözen and West 2024, 10.1785/0320230044. 12 Nemhauser 1978, 10.1007/BF01588971. 13 arXiv 2604.08812 (preprint). 14 Grimaldi 2024, 10.1016/j.hydroa.2024.100182. Several read as abstracts or excerpts only.

Data: Copernicus DEM (DLR, Airbus, EU, ESA); WorldPop 2020; Overture Maps and OpenStreetMap contributors; GeoNames; EarthScope and GEOFON station lists. 2026 timings: event track.
