> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# R01. Attack on the 26 Jul to 19 Aug 2026 range change (track 098)

Claim under test: the coherent patch in the scar (`patch_mask.npz`, 0.083 km2, drawn on the 14-26 Jul pair) moved about 54 cm away from
the radar along the line of sight. Already known when this was written: the two-band value (+54 +- 7 cm), its value in overlapping pairs,
the GOFF medians over the whole scar, and the +52 cm scar median in the 40 km scan. The variants below had not been computed.

## Variants, each measured the same way (patch minus median of controls; noise = robust scatter of controls)
- V1 reference area: controls only north, south, east or west of the scar centre; only controls within +-250 m of the patch's elevation; only
  controls with range-slope gain within +-0.2 of the patch's.
- V2 look size of the band-A phase reference: 35, 65 (base), 125 m. Patch eroded by 10 m and dilated by 20 m.
- V3 HV instead of HH in both bands. V4 provisional products (CRID P05023) that existed before the collapse instead of X05026.
- V5 range offset by complex speckle correlation of the band-A RSLC in radar geometry, orbit geometry removed, no use of band B.
- V6 each GOFF layer, median over the patch cells minus the median of matched slopes.
- V7 bands alone: wrapped values of A and B and the ranges that fit each.
## Matched slopes (same pair, same estimator)
40 km window, footprint of the same shape on a 400 m lattice, non-overlapping. Match: median slope +-8 deg, aspect +-45 deg, elevation +-700 m,
at least 90 % of the footprint with layover + shadow < 0.5, RGI share < 0.2, two-band coherence >= 0.30, more than 1 km from scar and path.
Need at least 30; if fewer, widen elevation to +-1000 m, then slope to +-12 deg, and say so.
## Error terms
Perpendicular baseline from the GUNW cube; range error for a 100 m DEM error; slope of patch phase against signed baseline over all pairs.
Ionosphere: screen difference between patch and controls, and its effect on the two-band value. Two-band and single-band triangle closure.
## Survives if all hold
(a) every V1-V4 value is between 35 and 75 cm; (b) the patch exceeds every matched slope in |range change|; (c) V5 is above 3 of its own
standard deviations and within 2 combined standard deviations of the two-band value; (d) DEM-error and ionosphere terms are below 5 cm;
(e) at least two GOFF layers exceed 30 cm. Any failure is reported and the claim is reduced accordingly.
## Also reported, no pass mark
Share of the scar covered; rock or ice (snow-free Sentinel-2 image, RGI); amplitude change; publication times; July arc: wrapped map, component
labels, unwrapped triangle closure over 2, 14 and 26 July; track 048 cluster at 85.593 E, 28.234 N (called a cycle error if the wrapped
phase inside differs from its ring by less than 1 rad while the unwrapped one differs by more than 6 rad).
