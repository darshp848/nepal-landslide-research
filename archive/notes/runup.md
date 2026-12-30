> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# runup: can earthquake sensors warn in the last hours, and how often would they cry wolf?

24 Dec 2026. Research notes, not a hazard assessment.

## Answer
**The frozen rule fails its test, so the idea as specified is dropped.** It caught **1 of 4** collapses at least 1 h ahead (Tracy Arm, 3.7 h; exact 95 % interval 0.6-81 %). The pass mark needed 2; fewer than 2 means drop.

**False alarms, now counted:** 125 alerts in 11.45 station-years without a collapse, **10.9 a year per station** (95 % interval 9.1-13.0). Stations ranged from 1.6 to 19.5 a year; two of four broke the limit of 12.

**Langtang was missed.** At the open station 59 km away, no similar-event setting we tried raised a valid alert, even with hindsight.

## Has anyone published this count?
We found none (web, Consensus and Scite searches; many full texts not readable, so not proof). Closest:
- Barry Arm, Alaska: 32,877 small events in three years, also present in a year without slope movement [1]. Events, not alarms.
- Mount Rainier: over 150,000 repeating icequakes in a decade, mostly in swarms of a week to a month after snowfall [2].
- Published run-ups at Tracy Arm [3], Nuugaatsiaq [4], Blatten [5] and Langtang [6] were all studied after the collapse.

## Data check
Open vertical seismometers within 150 km. "Usable" means data in the final 3 days plus control years.

| Case | Listed | Tested | Usable, 1+ control year | Usable, 3+ |
|---|---|---|---|---|
| Langtang 2026 | 49 | 48 | 11 | 6 |
| Nuugaatsiaq 2017 | 1 | 1 | 1 | 1 |
| Blatten 2025 | 521 | 14 | 8 | 5 |
| Tracy Arm 2025 | 5 | 5 | 2 | 2 |
| Piz Cengalo 2017 | 91 | 14 | 11 | 9 |
| Chamar 2026 | 55 | 20 | 4 | 4 |
| Askja 2014 | 123 | 14 | 10 | 0 |
| Chamoli 2021 | 0 | 0 | 0 | 0 |

These come from short probes, not full records. Citizen stations (Raspberry Shake) are included; their server was too slow for whole years. Full table: `data_availability.csv`.

## Method
- **Detector:** one vertical channel, 2-8 Hz, past data only. Each small event is compared with those of the previous 4 h. An alert sounds when similar events (correlation 0.7 or more) rise for three hours running, reach at least 3 in the last hour, and exceed anything in the previous 3 days. An alert lasts 24 h. Success means it was issued 1-24 h before collapse.
- **Comparators:** the same logic on plain event counts, and on shaking level.
- **Tuning:** four other station-years (Alaska twice, Everest, Switzerland) with planted run-ups. Pass mark, cases and choice rule were written at 02:38:50 UTC. The rule was frozen at 03:41:47 UTC, before any scored record was analysed (SHA-256 in `FREEZE.txt`).
- **Controls:** three 365-day blocks per station, ending 1, 2 and 3 years before each collapse, replayed in time order.

## Results (measured here)

| Case, station | Alert 1 h+ ahead | False alerts/yr (95 %) | Same season*, /yr | Success by chance |
|---|---|---|---|---|
| Langtang, KKN, 59 km | no | 1.6 (0.4-4.0) | 1.8 | 0.8 % |
| Nuugaatsiaq, NUUG, 32 km | no | 13.7 (9.8-18.7) | 10.1 | 3.7 % |
| Blatten, LAUCH, 5 km | no | 7.7 (4.9-11.5) | 10.9 | 2.6 % |
| Tracy Arm, R32K, 95 km | **yes, 3.7 h** | 19.5 (14.8-25.2) | 0 | 4.8 % |
| *Not counted:* Tracy Arm, S32K, 96 km | yes, 11.6 h | 2.0 (0.7-4.4) | 2.7 | 0.7 % |
| *Not counted:* Piz Cengalo, VDL, 24 km | no | 18.9 (14.2-24.5) | - | 4.7 % |
| *Not counted:* Chamar, KKN, 88 km | no | as KKN | - | 0.8 % |

*Within 45 days of the collapse date.

- **Comparators:** plain counts and shaking level caught 0 of 4, at 7.9 and 6.9 false alerts a year.
- **Placebo:** 1,000 random times per station. Catching at least one of the four by luck has a chance of about 11 %, so 1 of 4 is weak evidence by itself. Tracy Arm's rank is stronger: 9 of 1,000 random times scored as high at R32K (p = 0.01), none at S32K (p = 0.001). The other three cases scored zero, like most random times.
- **Planted run-ups at the scored stations:** caught 6 % when event peaks were 3 times background, 43 % at 5 times, 78 % at 10 times, 89 % at 20 times.

![Last 24 hours](../cloud/runup/runup_all/fig1_last_24_hours.png)

Figure 1. Orange: what the detector saw. Blue: matches to one late event, chosen with hindsight.

## Why three were missed (after looking)
- **Nuugaatsiaq:** the run-up is in the data, but a hindsight template finds only 7 matches before the final hour, then 27 in it. The events were also faint.
- **Blatten:** matches rise unevenly over about 12 h, never climbing three hours running at the frozen similarity.
- **Langtang:** all small events rose from about 8 to 38 an hour in the last day, but few resembled each other on this one channel. Published work reports about 92 matches in the last 9 h at the same station (event notes, citing [6]). We did not reproduce that with single-event templates; it used a stacked template from clustering.

## What set off the false alerts

| Cause (rule-based label) | Of 125 |
|---|---|
| Daytime only, probably human | 58 |
| Round-the-clock repeater lasting days (ice or a machine) | 43 |
| Short burst, unknown | 20 |
| Earthquakes, near or far | 4 |

R32K stands at the Eaglecrest ski area: 44 of its 58 alerts were daytime-only, between November and May. Ski-area machinery is our inference. Without those 44 it would give about 4.7 a year. LAUCH is also at a ski area. At NUUG, 29 of 40 fell in August-November; some could be real unrest on that slope, which we did not test. We did not check weather, rivers or blasting logs.

![False alerts](../cloud/runup/runup_all/fig2_false_alerts.png)

Figure 2. Rates, months and causes.

## Is the failure just one bad setting? (after looking)
We replayed 510 settings in each of three frequency bands (1,530 in all).
- **Three of 1,152** similar-event settings reach the pass numbers. They are near-twins that add Blatten 1.7 h ahead and keep Tracy Arm, at up to 11.7 false alerts a year.
- This is **not a pass**: they were found by searching the answers, and tuning had ranked them 33rd to 65th.
- They also miss Piz Cengalo and Chamar.
- No similar-event setting caught Langtang. Nuugaatsiaq was caught only at about 278 false alerts a year or more.

![Sensitivity and trade-off](../cloud/runup/runup_all/fig3_sensitivity_tradeoff.png)

Figure 3. Planted-signal sensitivity, and cases caught against false alerts for every setting.

## Limits
- Four cases, all chosen because they collapsed and three or more with a published run-up. The real catch rate is probably lower.
- One station and one channel per case. Several stations, or three channels, might do better; untested.
- We knew the published run-ups before designing the rule.
- "At most 12 a year per station" was read as every scored station; the drop decision does not depend on this.
- KKN's three control years are 91, 92 and 75 % complete.
- Two Iliamna ice avalanches at a tuning station raised no alert; their published run-ups are about 20-60 min.
- Changes before the freeze: LAUCH and VDL were refetched from a cleaner channel, one tuning station was replaced, and code was sped up. None used scored results.

## Next step
Drop this as an alarm from existing distant stations. Two things are worth keeping:
1. **Station siting.** The same collapse gave 19.5 false alerts a year at a ski area and 2.0 at a quieter station the same distance away.
2. **One fair retest.** Freeze the hindsight setting (`6, 0.6, 8, 3, 7, 1.5` in `sweep_after_looking.csv`) now, and score it only on new collapses or ones not used here.

The question of one closer sensor was reserved for a pass, so we did not model it. The planted test suggests that signal strength is the main barrier.

## References
1. Davy et al., 10.1785/0220250205. 2. Allstadt & Malone 2014, 10.1002/2014jf003086. 3. Shugar et al. 2026, 10.1126/science.aec3187. 4. Poli 2017, 10.1002/2017gl075039. 5. Esfahani et al. 2026, 10.1029/2025gl121175. 6. Esfahani et al. 2026, 10.1785/0320260063.

Seismic data: networks NK, DK, CH, AK, TA and IO through EarthScope and ETH Zurich. Earthquake list: USGS.
