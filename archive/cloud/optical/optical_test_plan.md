> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Optical track: tests and thresholds, fixed before any displacement or velocity was computed

Written 2026-12-24 (UTC), after looking at pictures of the slope (needed to draw the outline) and before running any tracking or opening
the velocity cube. Anything added later is listed at the end under "Added afterwards".

## Zones (UTM 45N, digitised on S2C 2026-08-12, the clearest late image before the collapse)
Rock spur, lower cliff and gully, debris/ice apron, crevassed ice front, glacier directly above the crown. Coordinates in `zones.py`.
The gully is reported apart because its picture is mostly shadow edges that move with the sun.

## Tracker
Near-infrared band 8 at 10 m, natural log, high-pass (sigma 1 minus sigma 8 px). 32 x 32 px windows with a Hann taper, step 5 px.
Phase correlation, spectrum weighted by a Gaussian, peak refined on a 1/50 px grid. Largest accepted shift 8 px. A window counts only if
the two high-passed windows correlate at >= 0.6 after the shift is applied. Pairs come from the same relative orbit only (R119 or R076).
Co-registration: plane fitted robustly to windows on ice-free ground with slope < 35 deg, away from the 2026 slide and its path.
Because Sentinel-2 orthorectification changed its elevation model in March 2021 (baseline 03.00), pairs that cross that change are not
used for rock unless both scenes were reprocessed with the same generation.
A zone's displacement = component-wise median of its valid windows; needs >= 50 % of its windows valid.

## Controls
Rock: all patches with the outline of the rock spur, ice-free, mean elevation 4000-5500 m, mean slope 30-50 deg, facing 225-345 deg
(same light), centres >= 500 m apart, >= 1500 m from the scar. Ice: all patches with the outline of the ice front, >= 90 % glacier,
4700-5600 m, slope 12-45 deg, same spacing. At least 20 valid controls are needed for a test.

## Tests
- T1 (ITS_LIVE): Theil-Sen trend 2017 to the end of the cube, and last 12 months minus the 2017-2023 median, of the mean speed of the
  five fastest cells of a 5 x 5 cell patch. Target against 30 controls. Anomalous only if ranked 1st in either (one-sided p about 0.03 each).
- T2 (last pair before failure, 12 -> 24 Aug 2026, R119, 12 days): rock spur. Motion is claimed only if its length exceeds the 95th percentile
  of the rock controls AND ranks 1st AND points within 60 deg of downslope (281 deg). Same rule for the ice front against ice controls,
  without the direction rule.
- T3 (yearly rock motion): same-orbit pairs 300 days or longer with day-of-year differing <= 20 days, displacement divided by time.
  Same three conditions, applied to the median over all pairs of a period. Periods: up to Aug 2025, and pairs ending in summer 2026.
- T4 (yearly ice motion): as T3 with ice controls; speed-up = summer 2026 speed over the earlier median, compared with the controls' ratios.
- T5 (detection limit): from control patches, for same-orbit pairs grouped by gap 5, 10, 15, 30 days (+-1; 30: 25-35). Alarm threshold = 95th percentile
  of the controls' displacement length; smallest detectable motion = the added downslope shift that crosses that threshold in 80 % of cases.
- Usable scene: median correlation of the scar's windows with the best of the nearest clear same-orbit scenes >= 0.5 after alignment, checked by eye
  on a random sample. Usable pair for a gap: both scenes usable, same orbit.
Thu Dec 24 00:52:36 UTC 2026

## Exploratory test E1 (separate from T1-T5; written 2026-12-24 before it was run)
Idea from solar physics (synthetic scenes with no real motion expose false motion): relight the 12 Aug 2026 image with the sun position of
24 Aug, using only the elevation model (slope shading plus cast shadow, ambient share 0.25), then run the unchanged tracker from the real
12 Aug image to the relit copy. Any "motion" found is false by construction. It is judged useful only if, over the valid rock controls,
(a) predicted and observed displacement components correlate above 0.5 AND (b) subtracting the prediction lowers the controls' 95th percentile by
at least 20 %. The gully signal counts as explained if the prediction lies within 1 m of the observed vector. It changes none of T1-T5.

## Added afterwards (not planned; weigh accordingly)
- ITS_LIVE against speed-matched glaciers and by image spacing (planned controls turned out slow).
- A1 "scene offsets": T3 came out positive for 2026 but the displacement did not grow with the interval, so for each late-summer end scene (2026 and
  earlier years as placebos) the median displacement in metres from all older same-orbit scenes was ranked against rock controls.
- A2 dense stacked map around the slope, with rock just outside the scar as a local control (same light, same elevation-model error).
- A3 step fit (creep + sun season + 2026 step), with the same step placed in earlier years, leave-one-scene-out range, and rock south/north of the scar.
- E1 returned exactly zero motion everywhere: relighting a copy of the same image leaves its fine texture identical, so the tracker locks to it. The
  design could not expose the effect. E1b (designed after seeing that): track the pure shading-and-shadow rendering of 12 Aug against that of 24 Aug,
  with no image texture. Same two criteria.
- Short-gap ice speeds: yearly median speed from same-orbit pairs of 9-60 days, because yearly pairs lose the texture of the ice front.
- Brightness change: share of pixels on the spur whose near-infrared brightness changed by more than 25 %, against rock controls.
- Exposed rock and ice margins from a snow index (section 4 of the report) were measured without a rule fixed beforehand.
- Results of A1 and A2 are in optical_scene_offsets_added.csv and optical_dense_offsets_added.csv; A3 in optical_step_test_added.csv.
