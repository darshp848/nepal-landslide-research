> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# NISAR track: would a blind scan have flagged the slope?

Status log (newest last). All times UTC unless marked CST.

- 23 Dec 2026 18:12 CST. Inventory from ASF (608 granules) and CMR (`data/nisar/cmr.json`). No source pixel inspected.
- 23 Dec 2026 18:15 CST. One GUNW window fetched, then the laptop crashed. Restarted with one process, 3 threads, `net_slot()`.
- 23 Dec 2026 18:35 CST. Blind rule drafted below, before any map or number at the source was viewed. Thresholds are to be tuned with
  everything within 5 km of the source blanked in code (`lib.load(blind=True)`), then frozen here.

## 1. What existed before 26 Aug 2026 02:52 (measured from CMR metadata)
| Pair (reference to secondary) | Track | Processed | In the public catalogue | Hours before collapse |
|---|---|---|---|---|
| 20 Jun to 2 Jul | 098 asc | 12 Aug 02:30 | 12 Aug 05:00 | 334 |
| 2 to 14 Jul | 098 asc | 12 Aug 14:30 | 12 Aug 17:35 | 321 |
| 29 Jun to 11 Jul | 048 desc | 12 Aug 21:19 | 12 Aug 23:22 | 315 |
| 14 to 26 Jul | 098 asc | 13 Aug 10:53 | 13 Aug 13:52 | 301 |
| 11 to 23 Jul | 048 desc | 13 Aug 18:48 | 13 Aug 20:44 | 294 |
| 23 Jul to 16 Aug (24 days) | 048 desc | 21 Aug 20:00 | 21 Aug 22:26 | 100 |
| 26 Jul to 19 Aug (24 days) | 098 asc | 24 Aug 22:37 | 25 Aug 01:08 | 26 |

- ASF reports a permanent instrument data gap from 27 Jul 22:03 to 10 Aug 00:55 2026, so the passes of 4 Aug (048) and 7 Aug (098)
  do not exist. The last pair on each track is therefore 24 days, not 12.
- Dec 2025 to Jun 2026 pairs on track 098 were only published on 18-19 Sep 2026 (CRID X05026). Four beta pairs (Nov to Jan) came out on
  28 Feb 2026. Track 048 has no pair between 19 Dec 2025 and 29 Jun 2026.
- Urgent-response (UR) products over this frame start with the 28 Aug pass; none predates the collapse.

## 2. Blind detection rule (draft; frozen thresholds go in section 2b)
Input per pair: GUNW 80 m HH unwrapped phase, coherence, connected components, ionosphere screen; GLO-30 terrain; RGI 7.0 outlines.
1. Phase minus ionosphere screen, times wavelength/4pi gives line-of-sight (LOS) motion.
   A pixel is usable if coherence >= Cmin and less than half of it is in layover or shadow.
2. Remove a robust plane plus height trend over the window. Local anomaly a = value minus the median of usable pixels in a ring 500 to
   1500 m away (at least 25 % of the ring usable). Express as cm per 12 days.
3. Flag pixels with |a| >= T, where T = max(fixed floor, k x robust scatter of a for that pair). Join same-sign neighbours (8-way).
4. Keep clusters with area >= 0.10 km2 and median slope >= 25 deg. Label `glacier` if at least 50 % lies inside RGI 7.0.
5. Score = mean |a| x sqrt(area). Rank within the pair, once with all clusters and once without glacier clusters.
6. Persistence: a same-sign cluster in the previous pair of that track overlaps at least 30 %.
7. Acceleration (tier 2): the mean rate inside the cluster outline rises by at least a factor 1.5 and by more than 2 standard errors
   against the previous pair on the same track. Two successive rises are needed for "strong" acceleration.

### 2b. Frozen thresholds (23 Dec 2026, before any source value was viewed)
Tuned on the seven July-August pairs with a 5 km radius around the source blanked. Robust scatter of the local anomaly off glaciers was
0.31-0.54 cm per 12 days for the 12-day pairs and 0.17-0.21 for the 24-day pairs. The product's tropospheric model changed nothing at
this scale (scatter 0.42 vs 0.42), so it is left out of the rule.
- Cmin = 0.35. T = max(2.0 cm per 12 days, 4 x scatter). At 2.0 the tuning area (about 1500 km2) gave 1 to 16 clusters per pair, median 4.
- Area >= 0.10 km2, slope >= 25 deg, glacier label at 50 % overlap, ring 500-1500 m, persistence overlap 30 %.
- Acceleration: ratio >= 1.5 and difference > 2 SE; SE = robust scatter of 6 x 6 pixel (0.23 km2) block means off glaciers in each pair.
- `unwrap-risk` label if more than half of a cluster lies outside the connected component that is most common in its ring.
- Sensitivity to be reported whatever the result: T = 1, 1.5, 2, 3, 4 cm per 12 days, with false-cluster counts for each.
- Secondary, exploratory: (D2) coherence hole: coherence < 0.25 where the ring median is >= 0.60, same area, slope and glacier tests;
  (D3) GOFF pixel offsets: anomaly against the same ring above 4 x scatter, same area and slope tests.
- "Source flagged" means a cluster overlaps the refined scar polygon by at least 0.05 km2.
