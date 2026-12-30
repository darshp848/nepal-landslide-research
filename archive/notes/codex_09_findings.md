> **Historical project record.** AI-generated analysis or review, December 2026. The [project guide](../README.md) records later changes and limitations.

## 1. Wrong or overstated claims, worst first

Line numbers refer to `notes/findings_current.md`. Supporting files are under `notes/` unless otherwise indicated.

- **7, 43 — “would have saved”, “at the catch rate we measured”.** The model assigns a five-minute detection rate to a one-minute alarm. Only **3 of 17** were detected within 60 seconds. `netalarm.md:7–20`, `recheck.md:10`. Replace with “The model estimates 3% fewer deaths assuming one-minute delivery and the detection probability measured over five minutes. That combination was never demonstrated.”
- **67 — “24, with 222 false alarms a year”.** Mixes two operating conditions. `notquake.md:9,54` and `notquake/case_scores.csv:26` (Karrat). “24 of 32 after excluding premature alarms, with 561 false alarms annually. Checking the earthquake list leaves 23 valid catches and 222 false alarms.”
- **20 — “60.6 ± 11.8 cm of motion on the scar”.** `nisar.md:29–45`, `corrections.md:214`. “After the collapse we measured an apparent 61 cm change in distance to the satellite on a rock patch covering 11% of the scar.” Retain the image-error warning.
- **27 — “creep under about 0.5 m a year”.** `oldphotos.md:16–19`. “Detection limits were 0.43 and 0.49 m/year in two periods. The other two were inconclusive, with limits of 1.03 and 5.1 m/year.”
- **23 — “none followed by a known failure”.** `nisar.md:57–66`. “None of 5,574 alerts with 30 days of follow-up preceded a known failure. Another 828 lacked sufficient follow-up.”
- **22 — “90 to 93 % of other places nearby”, “rule frozen first”.** `slopewatch_real.md:14–17`. “An exploratory check passed 90–93% of random locations across all terrain. Using the surveyed scar outline, all five pairs were refused.”
- **28 — “0 of 6”.** `s1coh.md:8`. Add “None of the six had enough initial radar similarity for this rule ever to trigger.”
- **39 — “takes 17 to 28 minutes”.** `notquake.md:54`. “Median delay 17 minutes, with 90% listed within 28 minutes.”
- **50 — “0.5 to 1.7%”.** `recheck.md:17,52`. Identify these as assumed viewing angles. Manufacturer specifications give 0.3–0.8%.

**Valley-head revision lines:** 42, 55–59, 61.

## 2. Independent table recounts

All from `data/cloud/`. Percentages rounded.

| Study and table | Recomputed | Match |
|---|---:|---|
| netalarm, `netalarm_cases.csv` | 6/17 = 35.3% within five minutes | Yes |
| netalarm, `netalarm_quiet.csv`, `false_level1.csv` | 35 alarms/12,206.52 live hours = 25.13/year, 7.90 after filtering | Yes |
| failvscreep, `cases.csv`, `results.csv` | 59/66 unseen, 1/7 versus 0/198 flagged | Yes |
| heights, `cases.csv` | 3/39, median gap 1.19 years | Yes |
| recheck, `heat_mine_cases.csv` | 53 cases, mean 0.51013 | Yes |
| nepalpast2, `nepalpast2_saint_elias.csv` | 33/59 = 55.9% | Yes |
| runup, `control_rates.csv` | 125/11.45 = 10.92/year | Yes |
| notquake, `case_scores.csv` | 23/32 valid filtered catches | **No** |

## 3. Internal contradictions

- **7 versus 24:** “only for fast movement” conflicts with measuring 1.3 cm/year. Distinguish rapid checks from retrospective averaging.
- **53 versus 59:** “normally refuse” becomes “forbids”. Use the former throughout (`claims.md:97`).
- **41 versus 66:** Apparently incompatible tremor false-alarm rates. Name the two different detectors.

## 4. Fragile successes

- **21:** One hit in two failures, with the method designed on Langtang (`nisar.md:83–90`).
- **27:** Three of nine, but Elliot Creek falls below measurement sensitivity. Both remaining movers were already known (`oldphotos.md:33–38`).
- **42:** Nine confirmed events, retrospectively classified false alarms, unknown misses (`nearsource.md:13–15`).
- **30:** Four independent test regions, different comparison methods for planted and real motion (`mlscan.md:32–37,91`).

## 5. First specialist objections

A glaciologist would challenge retrospective patch selection, shared radar-image errors and ice movement masquerading as rock deformation. A seismologist would challenge selection bias toward seismically documented collapses, correlated events and assumed live transmission delays (`netalarm.md:74–78`).

## 6. Missing glossary entries

Creep, boosted trees, matched slopes, median, threshold, radar image pair, tilted orbit, crevasse, and the meaning of ±.

**Unchecked:** Original papers, raw imagery, waveforms, simulation code, every underlying table, and independent reproduction of uncertainty intervals. No files changed or external contacts made.
