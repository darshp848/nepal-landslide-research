> **Historical project record.** AI-generated analysis or review, December 2026. The [project guide](../README.md) records later changes and limitations.

# Hostile review — Sentinel-1 Langtang precursor

**Verdict:** The August coherence anomaly is convincing. Decimetric displacement is plausible and independently supported by NISAR. The claimed precision, false-positive probabilities and attribution specifically to failing bedrock are considerably less convincing.

I inspected the requested scripts, subsequent analyses, logs and tables, and independently recomputed statistics from the saved terrain, coherence and correlation arrays. I changed nothing.

## 1. Errors ranked by importance

| Severity | File and lines | Finding |
|---|---|---|
| High | `14_scan.py:53–62` | The registered coherence baseline specifies corresponding weeks. Implementation averages three **whole-summer medians**. Seasonal snow and melt differences therefore survive correction. |
| High | `rule.py:175–194` | Matching uses 200 nearest neighbours without enforcing the stated elevation, slope or aspect tolerances. Worse, the target requires eight valid samples, but its reference median includes invalid cells stored as zero (`08_hyp3.py:89–92,112–123`). |
| High | `25_equal_test.py:17–26` | “Same demands” is false. Controls require ≥40 steep rock cells in squares, without terrain matching. Source cells have no equivalent slope cutoff and occupy an irregular outline. |
| High | `13_offmap.py:29–31`; `15_offset_scan.py:46–56` | Registered offsets sample every source cell but alternate distant cells. The eight-point eligibility and control scatter therefore compare differently sampled populations. |
| High | `26_inject_check.py:10–22` | Injection validates the original point estimator. Applying its 15% bias estimate to the summed estimator is unjustified. |
| Medium | `22_rock_detail.py:98–110` | Wrong-chip permutations destroy genuine stationary texture. Their peak-height test establishes correspondence, without testing whether the displacement differs from zero. |
| Medium | `25_equal_test.py:91–105` | “As large” silently becomes 90% of the source in the combined test. Agreement and quiet-history thresholds were selected retrospectively. Missing offsets count as non-exceedances, although I verified all final whole-area offsets were finite. |
| Medium | `rule.py:162–171`; `14_scan.py:28–36` | Persistence pools previous clusters, including ice, and source alarm logic lacks an explicit off-glacier requirement. Neither changes these two final non-alarms. |

`freeze.py:7–13` records local hashes, without independent timestamping. The nine frozen files I checked matched their final hashes. I found no sign reversal or obvious arithmetic error producing +0.64 m.

## 2. Alternative explanations

**Checked evidence and proposed discriminating tests**

| Explanation | Evidence in files | Cheap test |
|---|---|---|
| Snow, rain, melt, rockfall | June 2018 T121 rock anomaly −0.380, larger than August 2026’s −0.288. NISAR notes report bare rock on 12 August. | Compare dated optical snow/debris masks, SAR brightness changes and precipitation against equally elevated slopes. |
| Terrain error | Modelled shadow 22% and 50%. High-pass filtering changes +0.60 to +0.64 m, weakening simple brightness explanations. | Perturb DEM heights, exclude shadow boundaries, regress offsets against perpendicular baseline. |
| Misregistration | I recovered scene corrections of −0.080 and +0.136 m. Summed processing removes a single median. | Fit local spatial and elevation trends separately on stable rock surrounding the scar. |
| Weak correlation peaks | O4 reports 14–24% of incoherent 400 m blocks exceeding 0.6 m. O5 gives much lower frequencies. | Inject zero and known shifts into realistically decorrelated pairs and rerun the complete summed estimator. |
| Moving ice | Summed source ice moves +2.081/+2.208 m. Chips extend approximately 335 × 190 m beyond individual classification points. | Erode contemporary ice and scar boundaries by projected chip footprints, then repeat. |
| Variant selection | Final T19 estimates are +0.167, +0.319 and +0.639 m across methods. | Freeze one estimator and evaluate untouched summers and failures. |
| Unequal controls | Of 601 T19 squares, I found only **five** satisfying both the weak-peak criterion and ±500 m elevation/±8° slope matching. | Use translated outlines matched jointly on terrain, visibility, historical coherence and final matching quality. |

## 3. False discoveries

**Checked:** The adjusted rock coherence ranks are **1/290 on T19 and 1/355 on T121**, including the source. Cluster ranks are separately 1/1.

My independent raw-coherence comparison gives:

| Track | Previous → final | Controls losing at least as much |
|---|---|---:|
| 19 | 0.685 → 0.364 | 6/289 |
| 121 | 0.710 → 0.378 | 0/354 |

Thus the strongest wording depends on adjustment. Moreover, the source ranks first on adjusted rock coherence in **6/40 comparison pairs**, including two July-starting pairs.

I reproduced the summed offsets and absolute exceedances:

- T19 **+0.639 m**, 1/601 overall, 1/165 weak.
- T121 **+0.803 m**, 5/542 overall, 5/166 weak.
- Among 401 common square locations, none reached both observed magnitudes.

The search included 120 submitted interferograms, 54 scanned pairs across four summers, 14 event-year pairs, two usable tracks, three surface partitions, phase and coherence, ten original offset pairs, six small-chip pairs, eight O5 pairs, O2–O5 variants and several retrospective subdivisions. These are correlated trials.

**My estimate, conditional on assumptions:** Add-one weak-control probabilities are 1.2% and 3.6%. Six effectively independent opportunities at 1.2% give approximately **7%** for one T19-like result. Assuming roughly 100 independent common locations, zero joint exceedances gives a 95% upper bound near 3% for a fixed two-track test. Selection and unmatched terrain invalidate a precise overall probability. I would regard a **few-percent to low-tens-percent** false-discovery scenario as credible, with considerable uncertainty.

## 4. NISAR agreement

Meaningful corroboration. Independent imagery, different wavelengths and similar projected sensitivity strengthen the motion interpretation. However, NISAR measures 26 July–19 August over 0.083 km². S1 uses different intervals and a 30 m dilated patch (`22_rock_detail.py:36–42`). All three intervals overlap only on 12–19 August. NISAR’s result was known before exploratory processing. Agreement supports the sign and order of magnitude, without independently validating timing, uncertainty or rigid bedrock motion.

## 5. Publication wording

**May claim:** Two Sentinel-1 tracks recorded exceptionally low adjusted August coherence, and exploratory amplitude tracking yielded range increases consistent with independent NISAR observations of decimetric movement.

**May not claim:** Sentinel-1 established 0.64 ± 0.17 m of failing-bedrock displacement with a 0.2% false-positive probability or demonstrated a reliable prospective warning.
