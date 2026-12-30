> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Pass marks and rules, written before any test result was seen
Written: 2026-12-24 02:11:23 UTC. Track: fastmovers. No detector score had been computed, and no failed slope had been opened, at this time.

## Unit of counting
- Input: LiCSAR unfiltered wrapped phase, coherence and unwrapped phase, 120 days of pairs ending on date T, pairs <= 60 days. Same season one year earlier is used only by the coherence-change detector.
- Eligible ground: slope >= 20 deg (100 m cells), not in radar shadow or layover, not water, less than half snow/ice or tree cover in ESA WorldCover, at least 8 usable short pairs.
- A find is a local maximum of the score above the threshold, at least 500 m from a stronger one. A footprint is found if a find lies inside it or within 1 pixel of its edge.
- Score = robust z (median, MAD) of the raw detector over eligible ground of the same frame window.

## Detectors compared
B standard: stack of unwrapped phase, local anomaly, downslope sign. D1 phase-gradient stack. D2 local fringe rate. D3 loop-closure misfit. D4 coherence kept in 12-day pairs but lost in 36-60 day pairs. D5 coherence hole relative to the surrounding ring, minus the same season a year earlier (D5s: without the year-earlier term). D6 phase offset of a block against its ring, allowing lost cycles. F: sum of positive z of the best phase detector and the best coherence detector.

## Choice (development windows only)
Development: Langtang 121D, 019D, 085A (Jul-Nov 2023, 5 km disc around the failed slope blanked), Siguniang 135D (Jul-Oct 2022), Dolomites 095D (Jun-Oct 2021).
Threshold of every detector set to 1 find per 100 km2 of eligible ground pooled over development windows without planting. Choose the detector with the highest mean recall over planted areas 0.25, 0.5, 1 and 2 km2 and line-of-sight speeds 0.5, 1, 2, 5 and 10 m/yr. Then freeze code and threshold.

## Pass marks
- P1 planting: recall >= 50 % for 1 km2 slopes at 1-5 m/yr, and at least 20 points above B at the same find rate.
- P2 other regions: frozen threshold gives <= 2 finds per 100 km2 in the median test window.
- P3 real fast movers: at least half of the testable sites found in at least one frame using only earlier data, and the total exceeds what matched slopes (same frames, same any-frame rule) would give by chance at p < 0.05.
- P4 added value: at least 2 sites found by the chosen detector and missed by B at the same find rate, and not fewer in total.
- Tsangbu Ri is opened once, after all of this, with the frozen detector. It decides nothing.

## Decoys
Uphill-signed finds for signed scores; the same planted footprints without planting (moved locations). Note fixed now: a fast slope can alias into apparent uphill motion, so uphill finds are a noise decoy only for slow signals.

## Sites fixed now
Failures: Brienz 15 Jun 2023, Achoma 18 Jun 2020, Baige 10 Oct 2018, Xinmo 24 Jun 2017, Mud Creek 20 May 2017, Chamoli 7 Feb 2021, Pizzo Cengalo 23 Aug 2017, Joffre Peak 13 May 2019, Elliot Creek 28 Nov 2020. Fast but not failed as a whole: Moosfluh (T = 15 Sep 2017). Blatten: the archive ends Aug 2024, nine months early; tried at the last summer, reported apart.
Speeds expected too slow for this test (Xinmo about 3 cm/yr) are kept and reported as such.

## Clarifications added 2026-12-24 02:18:30 UTC, before any planted recall or any failed slope was scored
- Eligible ground also needs |line-of-sight sensitivity to downslope motion| >= 0.2. Two disc radii (200 m, 400 m); the larger z counts.
- Planted speeds also include 0.1 and 0.25 m/yr and area 0.1 km2, reported but not used for the choice. Half of the plantings also move in the year-earlier season.
- Planted coherence: loss from the phase spread inside each ~100 m cell and its neighbours, plus random internal strain of 10 % of the motion (3 % and 20 % as sensitivity).
- Baseline B is computed twice: from the published unwrapped phase, and for plantings from our own unwrapping (Goldstein filter + SNAPHU) of planted and unplanted pairs.
- D6b: phase offset of any size, no steady speed assumed. Br: rate; Bt: rate over its error. B is given the better of the two.
- P1 is scored on windows that were not used for tuning.
- Source centres were measured on Sentinel-2 images before and after each failure, not on radar. Last pairs end the day before failure at the latest.

## Clarifications added 2026-12-24 02:33:11 UTC, after partial planted results, before any test site was scored
- Added D5n (coherence change scaled by how much controls of the same coherence vary) and the planned sums F = phase score / its level + D5n / its level for each phase detector. The choice among all of them is made on development plantings only.
- A site is testable if at least 25 % of its source is eligible ground in at least one frame. Found = found in at least one frame. Controls: up to 400 footprints of the same size, slope within 8 degrees, judged in the same frames by the same any-frame rule.

## Freeze 2026-12-24 03:32:28 UTC, before any test site was scored
Chosen by the rule above: F_D6 = block phase offset / its level + new coherence hole / its level, threshold 1.204. Mean planted recall 0.49 (runner-up F_D6b 0.48). Baseline: Br, published unwrapped rate, threshold 8.94. fm_lib.py sha256 dc3ff222b4fbf50ae16cd4f1d6159a8af2fe348b0935a74437ec0cd07a4a87ed.

## Defect found and corrected, 2026-12-24 04:26:56 UTC
After the first freeze, scores had been seen for Brienz, Achoma, Baige and Xinmo (new detector fired at Achoma only; baseline at Brienz only). A crash on Mud Creek then exposed a data fault: the archive labels the same grid in two ways, so in most stacks part of the pairs, and sometimes only the unwrapped phase, sat one 100 m pixel away from the rest. All products were re-aligned from the data (scripts/align.py). Every score before this line is void.
What stays fixed: detector code, normalising constants, choice rule, find rate, pass marks, site list, controls. What is redone: development plantings, thresholds, the choice, the freeze, all tests. Because four sites had been glimpsed, the second freeze is not fully blind; no setting was changed in response to them.

## Second and final freeze 2026-12-24 05:14:56 UTC (aligned data)
Chosen by the same rule: F_D6 again, threshold 1.186, mean planted recall 0.52 (runner-up F_D6b 0.49). Baseline Br, threshold 9.90. fm_lib.py sha256 15ca04dd1d9959dfae1b1c05c2b76e4d671f6d520c98ab725412c2df4179e8d5.
