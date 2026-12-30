> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Track s1slc: did Sentinel-1 see the Langtang Lirung slope move before 26 Aug 2026?

Corrected 23 Dec 2026 after a hostile review (`notes/codex_04_s1.md`). Dated log: `data/s1slc/LOG.md`. Hashes: `data/s1slc/hashes.txt`. Code: `code/s1slc/`.
Test on other failures: `notes/s1coh.md`.

## Short answer
1. **A blind scan would not have warned.** The registered phase and coherence scan raised no alarm at the source in 14 pairs of 2026, before or after correction.
2. **The rock lost coherence sharply in the last pair of both tracks.** This is the clearest sign, measured on one failure only.
3. **The rock probably moved by decimetres in those pairs** (+0.64 m away from the satellite, 12 to 24 Aug; NISAR 0.54 m). The Sentinel-1 number comes from an exploratory
   method chosen after the registered result was seen, so it supports NISAR and is not a detection of its own.
4. **The last image was public 46 h before the collapse** (Copernicus) and 36 h before it at ASF.

## Corrections after the review (Part 1 summary)
I checked every code point; all were right. No sign or arithmetic error was found.
| Fault | What changed |
|---|---|
| Usual coherence was the median of three whole summers. I had registered the same weeks. | Recomputed with the same weeks. |
| Similar cells were the 200 nearest, limits not enforced, invalid cells counted as zero. | Limits enforced (all cells still had 200), invalid cells left out. |
| Result of both | Source rock T19 -0.49 -> **-0.54**, T121 -0.31 -> **-0.34**. Still lowest of all in the last pairs, still no alarm. |
| "0.2 % of 601 areas move as much" | **Withdrawn.** Only 5 of the 601 also match in height and slope. |
| +-0.17 m and "15 % low" came from other estimators | **Measured for the summed method**, see below. |
| "Strong evidence" | Now: consistent with NISAR, exploratory. |

The frozen scripts are kept; the corrected run is `30_review_fixes.py`. The threshold tuning used the same faulty usual value and was not redone.

## Geometry at the source
| Track | incidence | shadow | seen | range change per metre downslope |
|---|---|---|---|---|
| 19 descending | 34 deg | 22 % | 78 % | +0.93 (away) |
| 121 descending | 46 deg | 50 % | 50 % | +0.95 (away) |
| 85 ascending | 40 deg | layover 99 % | 1 % | not used |

## Rules and what I knew
- Offsets frozen 18:55:47, phase and coherence 19:50:56 (**FROZEN phase and coherence**: Cmin 0.35, k 8, floor 0.40 cm per 12 days, k2 4), source opened 19:54. The
  hashes are local, without an outside time stamp. Tuned on 40 pairs of 2018, 2024 and 2025 with 5 km masked, to 1 off-glacier alarm per 100 km2 per summer.
- ICIMOD's 40 cm was known from the start. NISAR's +54 cm reached me about 19:01: after the offset rule, before the phase and coherence numbers.

## Coherence of the source rock
| | T19, 12 to 24 Aug | T121, 7 to 19 Aug |
|---|---|---|
| Raw value, previous pair -> last pair | 0.69 -> 0.36 | 0.71 -> 0.38 |
| Raw: similar outlines that lost as much | 6 of 289 (2 %) | 0 of 354 |
| Adjusted for season and similar cells | -0.54 | -0.34 |
| Adjusted: outlines as low | 0 of 288 | 0 of 354 |
| Share of the source flagged | 41 % | 22 % |

- Ground that changed completely reads 0.31 to 0.32, so the last pairs are close to total loss.
- **The source is an unusual place in other years too.** Adjusted, it is lowest of all in 4 of 40 comparison pairs (6 of 40 in the registered version); raw, in none.
- In 2026 it was also lowest in four earlier pairs (T19 25 Jun to 7 Jul and 31 Jul to 12 Aug; T121 13 to 25 Jun and 2 to 14 Jul). June values may be snow.
- **Sah** (10.31223/x5kz3g) found nothing unusual in a 500 m disc over the same dates. Our disc shows why: 42 % of it is glacier, which always reads 0.35 to 0.44. The disc
  falls from 0.56 to 0.38, no lower than in June (0.35 to 0.36). The loss is on the rock.

## Movement
**Phase (registered):** never flagged the source in 2026. The test is weak: its thresholds (1.6 to 9.4 cm per 12 days) lie above the 1.39 cm where C band loses cycles.

**Offsets on rock (registered), T19**, detection limit in brackets: 25 Jun to 7 Jul -0.01 (0.12), 7 to 19 Jul +0.06 (0.08), 19 to 31 Jul 0.00 (0.04), 31 Jul to 12 Aug
**+0.11** (0.07), 12 to 24 Aug **+0.17** m (0.10, on 8 points, the minimum). The last two meet the alarm rule, but **August 2018 gives +0.14 (0.10) and August 2025 +0.10 (0.16)**
without a collapse. The test was handed the outline; the blind scan of offsets did not find the rock. T121: no result (7 points).

**Ice in the scar:** +0.8 to +2.5 m per 12 days all summer, +2.4 m in August 2018, +1.7 m in August 2025. Normal, no warning.

**Summed method (exploratory):** correlation surfaces of all rock points added, one peak picked.
| Pair | range change |
|---|---|
| Aug 2018, Aug 2025 | +0.04, +0.02 m |
| 7 to 19 Jul, 19 to 31 Jul, 31 Jul to 12 Aug 2026 | +0.07, +0.01, +0.13 m |
| **12 to 24 Aug 2026** | **+0.64 m** |
| T121, 7 to 19 Aug 2026 | +0.80 m (halves +0.6 to +1.0) |

*Error, now measured for this method* (`31_summed_error.py`), on about 93 copies of the source outline over similar, unmoved terrain:
- In the same 12-day pairs their scatter is 0.02 to 0.03 m, but they match better than the source (peak 0.4 against 0.2).
- In pairs of 48 and 67 days, 57 copies (T19) and 9 (T121) match as weakly as the source. There 95 % lie within **0.29 m** (T19) and 0.25 m (T121) of zero, and none reaches 0.60 m.
- Known shifts come back about 10 % low: +0.30 as +0.27 to +0.28 m, +0.60 as +0.54 to +0.55 m.
- So: +0.64 m with a 95 % limit of about 0.3 m. Not covered: ice under the edges of the chips, and the choice among several variants.

## Against others
- **NISAR** (+54 cm, 26 Jul to 19 Aug): on its patch S1 gives +0.61 m (T19) and +0.64 m (T121). Along the slope 0.59 against 0.69 and 0.67 m. Same sign and size, other images
  and wavelength. The three share only 12 to 19 Aug, and I knew the NISAR number before I tried the summed method.
- **ICIMOD** (reported: up to 40 cm, 7 Jul to 24 Aug): our sum is +0.85 m, about twice as large; the registered medians add to +0.33 m. We confirm decimetres, not their number.
- **Sah, phase** (reported: +7 +- 9 mm): our phase also sums to about +2 cm. Lost cycles explain that null.
- **Jacquemart** (reported in an interview: far more motion in July 2026 than in July 2018): **not confirmed for rock.** July 2018 -0.08 m, July 2026 +0.06 and 0.00 m, all
  below the detection limit. The ice moved 1.4 m per 12 days in 2018, 1.9 and 1.2 m in 2026.
- **Failure date:** not constrained.

## Could it have been seen in time?
| Image | Copernicus catalogue | ASF catalogue | before the collapse (26 Aug 02:52 UTC) |
|---|---|---|---|
| T121, 19 Aug | 19 Aug 02:33 UTC | 19 Aug 14:30 UTC | 7.0 and 6.5 days |
| T19, 24 Aug | 24 Aug 04:25 UTC | 24 Aug 15:23 UTC | 46 h and 36 h |

The T121 loss could have been on a screen six days ahead, and both tracks together a day and a half ahead, if someone had been watching this slope with a tested rule.

## Limits
One failure. RGI 7 ice outlines are old, GLO-30 predates the event. A burst and a steady rise look alike over 12 days.

## Files
`data/s1slc/displacement.csv`, `coherence_corrected.csv`, `summed_error.csv`, `scan.csv`, `clusters.csv`, `other_summers.csv`. Figures `figures/s1slc_*.png`. Cross-field
search: `notes/crossfield_s1slc.md`. 120 HyP3 credits.
