> **Historical project record.** AI-generated analysis or review, December 2026. The [project guide](../../README.md) records later changes and limitations.

# Radar track: definitions and tests fixed before looking at the source (23 Dec 2026)

## A. Visibility
Domain: 200 x 100 km UTM 45N box centred on the source; pixels with slope > 30 deg and elevation > 4000 m (GLO-30).
Per geometry a pixel is
- `imaged`: inside the swath, not in layover (active or passive) and not in shadow (active or cast);
- `well seen`: imaged AND range-stretch factor sin(incidence - slope in range direction) >= 0.3 (ground cell no more than 3.3x
  the slant-range cell) AND local incidence <= 75 deg AND |LOS . downslope unit vector| >= 0.3.
Also reported with the sensitivity bar at 0.5. Expectation to be checked: north- and south-facing slopes are worst.

## B. Backscatter anomaly test
Data: Sentinel-1 RTC (gamma0), per orbit (85A, 19D, 121D) and per polarisation (VV, VH), read at 40 m.
- Target: `data/source.geojson`. Controls: at least 200 discs of 500 m radius (0.79 km2, the source's area), centres > 1.5 km from the
  source and not overlapping it; matched on mean slope (+-8 deg), mean aspect (+-45 deg), mean elevation (+-500 m), snow/ice fraction
  (+-0.3, ESA WorldCover 2021). In all patches only pixels that are imaged in that orbit are averaged (linear power, then dB).
- Step 1: subtract the median of the controls on the same date.
- Step 2: subtract the patch's own seasonal normal: median over 2016-2025 of dates within +-24 days of the same day of year.
- Primary statistic S1: mean residual (dB) over passes 1 Jul - 25 Aug 2026.
- Secondary: S2 linear trend (dB per 30 d) over the same passes; S3 last pass before failure minus mean of the previous 3.
- p value: two-sided rank of the source among the controls. Alarm if p < 0.05/6 = 0.0083 for S1 in any orbit x polarisation
  (6 tests). S2 and S3 are reported at the same bar as exploratory.
- Placebo in time: S1 for the source in the same window of 2017-2025 (each year left out of its own normal).
- Detection limit: 95th percentile of |S1| over controls, and the 99.17th percentile (alarm bar).
- Positive control: the first pass after the collapse must alarm.

## B2. Offset tracking
Same-orbit RTC pairs, 10 m, log-amplitude, 64 x 64 px (640 m) chips, upsampled phase/normalised cross-correlation.
Noise floor = 1.48 x MAD of offsets over the control discs. A source offset counts only if it exceeds 3x that floor.
