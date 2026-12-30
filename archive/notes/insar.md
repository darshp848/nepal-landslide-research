> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# InSAR 2014–2025: would open interferograms have put this slope on a watch-list?

> **Grid correction (24 December 2026, `failvscreep.md`).** Two of the three radar stacks used here held image pairs one pixel off. Corrected: creep of the slope that failed 1.3 cm a year (unchanged), 27 flagged places (25 the same), **rank 57 of 5,661, not 83 of 5,662**. The slope that failed is still not flagged.

## Answer

**No.** A detection rule fixed in writing before the slope was opened flagged 27 places in a 40 × 40 km window. The slope that failed on 26 August 2026 was not one of them.

**But the slope was not still.** Averaged over its measurable part, it crept downslope at **1.3 ± 0.3 cm/yr** relative to its neighbours from 2015 to 2024, and both usable tracks agree. This was found only after looking at the slope. On the pixel-by-pixel map used for ranking, its mean is 0.94 cm/yr. That ranks 83rd among 5,662 same-shape footprints (98.6th percentile), so about one steep footprint in 70 looks at least as fast. No speed-up is visible up to 2024.

**The archive also stops too early.** The usable frames end in July 2024 and February 2025. These products contain nothing from the last 18 months, so they cannot test the reported 2026 motion.

## Which frames see the slope (measured here)

| Frame | Scar in shadow | Scar in layover | Sensitivity to downslope motion | Mean coherence, scar / steep controls | Last pair |
|---|---|---|---|---|---|
| 121D_06267 | 42 % | 0 % | −0.97 | 0.12 / 0.28 | Feb 2025 |
| 019D_06217 | 23 % | 0 % | −0.95 | 0.14 / 0.25 | Jul 2024 |
| 085A_06253 | 0 % | 99 % | −0.06 | not usable | Jan 2025 |

- The two descending tracks look almost along the sliding direction, so sensitivity is ideal. But incidence is grazing (median 86° and 74° from the surface normal), so coherence is poor.
- The other four candidate frames hold no data on the slope. The nearest data of 121D_06067, which runs to December 2025, are 5.7 km away.
- Only 44 % of the scar (30 of 68 pixels) could be measured at all, and 38 % (26) on the all-pairs map in Figure 2a. Of 5,704 control footprints, 99 % were at least a quarter measurable, and only 1.6 % were covered less well than the scar.

## Method

1. Read a 41 × 40 km window of all 4,902 available pairs in three frames by range request (no failures).
2. Used pixels with coherence ≥ 0.25. Removed a ramp and a height trend from each pair, fitted off glaciers. Median noise fell from 1.6 to 0.8 rad (descending).
3. Checked loop closure: 8 % of descending loop tests were broken, and pixels in mostly broken loops were dropped.
4. Inverted pairs up to 96 days (1,271, 977 and 1,089 per frame), tying network gaps with weak linear motion. Subtracted the local height trend of off-glacier neighbours.
5. Combined frames into one downslope rate, leaving out layover, shadow and low sensitivity.
6. Took uncertainty from resampling acquisitions, plus the scatter of control slopes.

**Rule** (`blind_rule.txt`, 01:12:08 UTC on 24 Dec 2026): slope ≥ 20°, at least 4 touching pixels, and either ≥ 2 cm/yr at ≥ 4σ (all pairs) or ≥ 3 cm/yr at ≥ 3σ (pairs ≤ 24 days). It was tuned with a 5 km disc around the slope blanked. Only the scar's outline and viewing geometry were known beforehand.

## Results

**Flagged places.** 27 clusters in 1,603 km², or **1.7 per 100 km²**. Three are mostly on RGI 7.0 glaciers, and they rank 1 to 3. The same rule with the sign reversed (apparent uphill motion, so false by construction) gives 7 clusters. Roughly a quarter of the 27 may therefore be noise. None was checked against imagery.

**Loosening the rule (post hoc).** Lowering all four thresholds together, the scar is first flagged at three quarters of their set values, through the short-pair branch (≥ 2.25 cm/yr at ≥ 2.25σ). That gives 51 clusters (3.2 per 100 km²) against 22 reversed ones, so roughly two in five may be noise. It was a near miss (`table8`).

**Rate of the failed slope (post hoc).**

| Track | Downslope rate | 95 % interval, network resampling | Control scatter (1 SD) |
|---|---|---|---|
| 121D | 1.6 cm/yr | 0.7 to 2.5 | 0.23 |
| 019D | 1.1 cm/yr | 0.6 to 1.8 | 0.21 |

- Pairs up to 24 days give a higher rate, 2.3 cm/yr (99.6th percentile). Loop closure shows no short-pair bias at the scar (0.02 to 0.04 cm/yr, controls ± 0.1), so that known artefact does not explain it.
- The result holds for stricter coherence and other neighbourhood sizes (1.4 to 2.8 cm/yr, 97th to 99th percentile).
- Against controls with similarly poor coverage it is less unusual (93rd percentile).

**Motion per summer (1 June to 30 November).**

| Year | Rate (cm/yr) | Control median ± SD | Motion (cm) |
|---|---|---|---|
| 2015 | 3.6 | 0.6 ± 1.3 | 1.8 ± 0.6 |
| 2016 | 3.4 | -0.1 ± 1.5 | 1.7 ± 0.7 |
| 2017 | 2.1 | 0.5 ± 0.9 | 1.1 ± 0.5 |
| 2018 | 1.6 | 0.3 ± 0.8 | 0.8 ± 0.4 |
| 2019 | 2.7 | 0.7 ± 1.0 | 1.3 ± 0.5 |
| 2020 | 3.2 | 0.4 ± 0.9 | 1.6 ± 0.5 |
| 2021 | 2.6 | 0.5 ± 0.9 | 1.3 ± 0.4 |
| 2022 | 2.5 | 0.6 ± 1.3 | 1.3 ± 0.6 |
| 2023 | 3.5 | 0.2 ± 0.9 | 1.7 ± 0.5 |
| 2024 | 4.2 | 0.3 ± 1.4 | 2.1 ± 0.7 |

All ten summers are downslope, but only 2023 passes the 3σ test fixed beforehand. The trend is 0.12 ± 0.13 cm/yr per year, so there is no measurable acceleration. Summer 2014 has no usable data.

**April 2015 earthquake: cannot be answered.** The archive lists 56, 46 and 42 pairs that end before 25 April 2015 (121D, 019D, 085A). All 144 were checked. **None** is usable on a quarter of the scar; the best covers 19 %. Whether motion began around the earthquake stays open.

**Detection limit.** Steady motion was added to real noise at 400 controls (last column: 300 separate low-coverage footprints):

| Added rate | Flagged, scar-size slope | Flagged, 0.1 km² slope | Flagged, coverage as poor as the scar |
|---|---|---|---|
| 2 cm/yr | 55 % | 16 % | 20 % |
| 3 cm/yr | 92 % | 60 % | 57 % |
| 4 cm/yr | 98 % | 80 % | 75 % |
| 5 cm/yr | 100 % | 89 % | 89 % |

The working limit is therefore about **3 cm/yr** for a slope this size and 4 to 5 cm/yr for small or poorly seen ones. There is also an upper limit: motion beyond 1.4 cm line-of-sight per pair, relative to neighbours, is ambiguous. That is about 42 cm/yr for 12-day pairs and 5 cm/yr for 96-day pairs. The test does not include this, nor coherence lost through motion.

**Coverage of slopes steeper than 30° above 4000 m (545 km²).**

| | Measurable at all | Limit ≤ 3 cm/yr | Limit ≤ 5 cm/yr |
|---|---|---|---|
| All | **78 %** | 41 % | 64 % |
| Off glacier | 86 % | 48 % | 74 % |
| On glacier | 43 % | 11 % | 22 % |

The best single frame (019D) measures 47 %.

## Measured, reported, inferred

- **Measured here:** everything above, for 2015 to early 2025.
- **Reported by others, not tested:** up to 40 cm line-of-sight between 7 July and 24 August 2026 (ICIMOD); more motion in July 2026 than in 2018 (Jacquemart). Our 2018 value, 1.6 ± 0.8 cm/yr, is the lowest summer.
- **Inferred:** the slow signal is probably real creep of the rock face, because two tracks, ten summers and loop closure agree. A local atmospheric or snow effect shared by both tracks cannot be ruled out.

## Limits

- The two descending tracks share nearly the same view, so their agreement is not fully independent.
- Winter breaks the network (a median of 15 to 19 separate pieces per pixel). Motion across the breaks is assumed, not observed.
- Control footprints overlap, so percentiles describe rank and are not p-values.
- Controls have ≤ 20 % glacier; the scar has 34 %.

## Next step

Process full-resolution Sentinel-1 from tracks 121D and 019D for July 2024 to August 2026, with this rule unchanged, to see whether and when the slope crossed about 3 cm/yr. Also check flagged cluster 4 in imagery: 2 km north-west of the scar, about 3,690 m, 7 to 8 cm/yr.

## Files

Figures: `fig1_window_map.png`, `fig2_slope.png`, `fig3_limits.png`. Tables: `table1` to `table8` (CSV). Code and the full run record: `insar_all.zip`.

*Contains modified Copernicus Sentinel data 2014–2025, processed by COMET LiCSAR. Copernicus DEM GLO-30. Glacier outlines: RGI 7.0 Consortium (2023), doi:10.5067/f6jmovy5navz, from the open University of Bremen copy.*
