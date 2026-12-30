> **Historical project record.** AI-generated analysis or review, December 2026. The [project guide](../README.md) records later changes and limitations.

## 1. Is the July signal real?

**My judgement: probably a real change in the radar scattering surface, plausibly displacement. I don't know whether it was moving bedrock.** A pure unwrapping artefact is less convincing than the risk label suggests.

**Verified in `notes/nisar.md`:**
- Independently formed GSLC interferograms show a coherent arc changing from approximately +0.5 to −2.8 radians. Unwrapping alone cannot manufacture that wrapped-phase change.
- The July displacement could be +6.7 or −5.4 cm. The two-band estimate (−3.8 ± 4.8 cm) actually favours the negative branch. GOFF’s off-glacier July estimates span −11 to +5 cm, with substantial prior bias. The assertion that GOFF resolves the ambiguity is premature.
- August two-band and GOFF measurements agree much better on substantial positive displacement. They share acquisitions and are therefore dependent evidence.

**Cheap discriminating checks, in priority order:**

| Check | Expected diagnostic |
|---|---|
| Map wrapped phase, coherence, component boundaries and local phase gradients on the July arc. Re-reference within each component. | Unwrapping error produces integer-cycle discontinuities or disappears under consistent referencing. Physical displacement retains a coherent wrapped anomaly. |
| Calculate independently unwrapped triangle closure using 2, 14 and 26 July, then include 19 August where coherent. | Integer-cycle closure residuals implicate unwrapping. Closure alone cannot distinguish motion, atmosphere or DEM error. |
| Examine Sentinel-1 descending 19 offsets and coherence on the **same ground**, projecting an assumed downslope vector into both LOS geometries. | True downslope motion predicts consistent projected displacement. NISAR-specific geometry errors should disagree. Check offset detection limits first. |
| Compare amplitude, polarization where available, Sentinel-2 snow/ice boundaries and matched neighbouring slopes at similar elevation and aspect. | Wet snow or changing penetration should accompany scattering changes and often similar changes elsewhere. Displacement confined to identifiable exposed rock favours bedrock motion. RGI exclusion does not establish exposed rock. |
| Compare residual phase against perpendicular baseline across archived pairs, recompute visibility with perturbed DEM heights, and inspect elevation-matched controls. | DEM error scales with signed baseline. Geometry contamination follows visibility boundaries. Atmospheric delay tends to extend across unrelated slopes or elevations, potentially reversing across pairs sharing an acquisition. Motion should follow the unstable body's boundaries. |

The reported unchanged scene-wide scatter after tropospheric correction does little to exclude a local atmospheric anomaly.

## 2. Was it blind?

**Spatially masked during tuning, retrospectively designed, and not independently validated.**

`lib.py:38–47` genuinely blanks the principal measurements within 5 km. `tune.py:9–31` nevertheless uses the same scene and event-season pairs, including observations acquired after the July detection. The event location, timing, expected motion and approximate footprint were known.

The search window, 0.10 km² cluster minimum, 0.05 km² overlap criterion, connectivity and geometry all provide researcher discretion. The successful cluster contains just **18 pixels against a minimum of 16**. Track 048's invisibility justifies excluding it from sensitivity assessment, provided visibility is determined independently.

I counted 42 clusters across seven pre-collapse P05023 pairs, 38 classified nonglacier. The target ranks sixth by pooled raw score. It was nonpersistent, with acceleration unevaluable (`flagged_clusters.csv:39`). September reprocessing is not replication.

D2, D3, five sensitivity thresholds and the explicitly post-hoc two-band scan increase multiplicity. Report every variant separately.

**Defensible claim:** A retrospectively designed, spatially masked phase detector identified an anomalous patch entirely within the eventual scar using a product available 301 hours before failure, without establishing predictive skill.

## 3. Does the August miss matter?

Weak evidence against persistent **detectability**, little against motion. At 13% usability, a 0.75–1.0 km² scar supplies roughly 0.098–0.130 km² before connectivity and ring requirements. The detector is near its geometric limit. Approximately 54 cm represents 4.5 L-band cycles. Spatial gradients and decorrelation impede recovery, although multiple cycles alone do not prevent unwrapping. The 24-day normalization also doubles the absolute displacement threshold.

## 4. Strongest feasible false-alarm experiment

- Freeze one primary detector, alert definition, spatial matching and 30-day forecast horizon from **publication**, before opening holdouts.
- Target **20 geographically separated mountain windows × 8–12 pair dates**, stratifying season, geometry, glaciation and pair duration. Pilot two window reads first. Actual throughput is unknown. Partition machines geographically and cache terrain.
- Record eligible slope-area-time, missing coverage, individual flags and deduplicated slope episodes. Independently adjudicate failures using optical imagery and inventories, including unflagged slopes.
- Target **100 independent false-alert episodes** for approximately ±20% relative 95% Poisson precision, 400 for ±10%. Twenty-five gives roughly ±40%. Spatial and temporal dependence widen these intervals. Bootstrap whole mountain regions and acquisition-date blocks.
- Report false alerts per 1,000 observable km²-months separately from the fraction of alerts followed by failure. Zero observed failures among 100 fully followed alerts gives an approximate 3% upper 95% bound on predictive success.

A moving slope without failure within 30 days is a false **imminent-failure forecast**, potentially a valid watch-list entry. Right-censor incomplete follow-up. Report longer horizons separately.

## 5. Most valuable missing work

**Test independent failures and matched persistent movers together.** Start with October’s Chamar collapse (`event.md`). Establish observability before scoring. A detector of unusual displacement may have excellent measurement performance and negligible failure discrimination.

## 6. Code defects and discrepancies

- `run_rule.py:59–62` — `np.bincount(box.ravel()).argmax()` uses a square including the cluster and invalid zeros, instead of the specified reference ring.
- `rule.py:91` — separate `lay < 0.5` and `sha < 0.5` tests admit pixels with combined contamination above 50%. No valid-component requirement.
- `rule.py:45–65` — interpolated subsampled rings do not enforce actual per-pixel 25% coverage.
- `run_rule.py:68–70` — persistence combines multiple previous clusters rather than requiring one qualifying overlap.
- `run_rule.py:22–32,71–75` — block scatter is not a calibrated cluster-specific standard error. Shared acquisitions and selection invalidate a nominal two-SE interpretation.
- `rule.py:18–21` — terrain cache keyed only by track risks silently reusing the wrong geometry when expanding to new windows.

I reviewed only the requested files. I did not independently inspect imagery or rerun processing.
