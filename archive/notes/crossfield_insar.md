> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Cross-field methods for the InSAR track

## Bottlenecks, stated generally

- **A. Weak but wide.** A small group of neighbouring units shares a shift too small to prove in any one unit. Thousands of other groups are searched, and the noise is smooth and of unknown structure.
- **B. Trend change in broken records.** Thousands of noisy series have irregular gaps, are observed only as differences, and share seasonal disturbances.
- **C. The worst cases go missing.** The larger the change, the less likely a unit is to be observed.

## Ranked shortlist

None was read cover to cover. For each I read the method and a published test of how it fails. The CSV has every requested field.

| Rank | Method | Paper (not read in full) | Helps | Person-hours | What it does, and what could break it |
|---|---|---|---|---|---|
| 1 | Sign-flipped maps (neuroimaging) | [Winkler 2014](https://doi.org/10.1016/j.neuroimage.2014.01.060) | A | 3 | Flipping whole maps shows how big chance clusters get. It needs symmetric errors that do not recur in one place; [Eklund 2016](https://doi.org/10.1073/pnas.1602413113) found error rates of about 1 to 40 % at a nominal 5 %. GPL-3. |
| 2 | Decoy competition (proteomics) | [Luo 2023](https://doi.org/10.1111/biom.13830) | A | 2 | Reversed-sign clusters act as decoys and bound the share of false finds. It needs false finds to fall either way equally; [Gupta 2011](https://doi.org/10.1007/s13361-011-0139-3) shows how that fails. MIT. |
| 3 | Joint changepoint with gaps (statistics) | [Follain 2022](https://doi.org/10.1111/rssb.12540) | B | 6 | Pools gappy series that shift together. It assumes gaps unrelated to values; [Liu 2026](https://doi.org/10.48550/arXiv.2609.06550) (preprint) shows weakness under heavy tails. GPL-3. |
| 4 | Shared-pattern removal (exoplanets) | [Tamuz 2005](https://doi.org/10.1111/j.1365-2966.2004.08585.x) | B | 5 | Subtracts patterns common to many series. It can erase widespread creep; [Kovács 2015](https://doi.org/10.1051/0004-6361/201527124) shows recovery falling with too many references. MIT. |
| 5 | Informative visits (biostatistics) | [Garrett 2024](https://doi.org/10.48550/arXiv.2410.00662) (preprint) | C | 4 | Diagnoses trends biased by who gets observed. It does not cover values hidden for being large. Related package GPL-3. |

**Already used on landslides or radar?** I found no use of 1, 2, 3 or 5 on motion maps, in a search that was not exhaustive. Permutation tests exist for radar change detection. Method 4 has close relatives (principal and independent components) in wide use.

## Fields with nothing useful

- **Machine health monitoring:** the methods found learn from many run-to-failure histories. We have one failure.
- **Econometrics:** panel methods need a known start date and a clean period before it.
- **Epidemiology:** cluster scans fit, but similar hot-spot statistics are already used on landslides.
- **Robotics and 3D vision:** loop-consistency methods fit, but loop closure is already standard in this kind of radar work.

## Exploratory test X1: the top idea, tried once

The protocol was written before running (`x1_protocol.txt`), but this is **not blind**, because the slope had been seen. The frozen rule and its result are unchanged.

I flipped the signs of ten whole summer maps in all 512 ways and scored clusters with threshold-free enhancement ([Smith 2009](https://doi.org/10.1016/j.neuroimage.2008.03.061), not read in full).

- **The failed slope passes:** window-wide p = 0.009, with 11 scar pixels above the threshold.
- **So does too much else:** 80 downslope patches pass (5.0 per 100 km², against 1.7 for the frozen rule), and 28 score higher than the slope.
- **The p-value cannot be trusted.** Another 30 patches pass in the uphill direction, where almost none should. Control scores spread 2.7 against 1.1 expected, and summer maps correlate at 0.19. Some errors recur in the same place each year, which is the assumption expected to break.

**Verdict:** pooling over area and years does recover the weak signal that a per-pixel rule misses. It is not a usable alarm until place-fixed errors are modelled. Next, run idea 2 on these patches, then test X1 blind in another valley.
