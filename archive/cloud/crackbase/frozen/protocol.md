> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# crackbase protocol, fixed before any photo of a case was opened

**Unit.** One 400 m x 400 m, north-up tile, centred on a slope, moved by a random 0-40 m so that nothing sits exactly in the middle.

**Cases.** `cases.csv`. Swiss (or Swiss-photographed border) rock-slope failures of 100,000 m3 or more, 1991-2025, with a stated date, volume and position, and a SWISSIMAGE photo of 50 cm or better flown in a calendar year before the failure year and at most 10 years earlier.
Repeat failures of one slope less than 5 years apart are one case (the largest). Pure ice falls (Weissmies 2017, Weisshorn 2005) and quarry or worked slopes (Raron 2021) are out. Photo used: the latest one that qualifies.
Abroad: more failures have open photos, but they are left out so that photo source, flight year, rock map and failure rate stay the same for cases and controls.

**Controls.** `controls.csv`. Ten per case, drawn at random (seed 20261224) from the 25 m height model DHM25, which shows most slopes before they failed, within 60 km of the case.
Matched on: steepness (mean within 100 m) +-5 deg, height +-200 m, aspect +-45 deg, relief within 250 m +-30 %, position above or below the mean ground within 300 m +-30 m, rock class (igneous, metamorphic, sedimentary; swisstopo GK500), photo year +-1, same pixel size and colour mode.
If ten are not found: stage 2 (+-8 deg, 350 m, 60 deg, 45 %, 60 m), then stage 3 (+-10 deg, 500 m, 90 deg, 60 %, 90 m, photo year +-2). Stage 4, used for 2 controls of one very high case: +-12 deg, 600 m, 90 deg, 60 %, 90 m, photo year +-3, anywhere in Switzerland. The stage is recorded. No control within 1 km of any listed failure or listed moving slope, or within 800 m of another control.
"Standing" means: not in any failure list used here up to December 2026. An unlisted failure cannot be excluded.

**Signs (yes / no, anywhere in the tile).**
- A open crack: a dark, narrow, continuous line at least 20 m long, behind or along an edge, that cuts rock or ground and is not a gully, path, snow edge, bedding or a plain shadow edge.
- B trench or double ridge: a linear hollow or uphill-facing step running along the slope or crest, at least 40 m long.
- C fresh rockfall scar: a sharply bounded patch of rock clearly fresher (paler or differently coloured, unweathered) than its surroundings, at least 10 m across, on a face.
- D bulged foot: the lower part of the slope swells outward, with a convex or broken front.
- E fresh colour change: new pale debris, a pale streak or a dust fan below a face, distinct from old scree.
- F offset along lines: a ridge, gully, band or surface visibly stepped or displaced along a line.
A tile is "unreadable" (U) if snow, shadow, cloud or blur hides more than about half of the ground.

**Scoring.** All tiles get random names and are shown six to a sheet with only the name. Pass 1 and pass 2 use different names and different orders. The key stays in a file that is not opened until both passes are saved and hashed. A sign counts when both passes say yes. Single passes are reported too.

**Rules compared.** Fourteen, fixed now: each of the six signs alone; at least k of six for k = 2, 3, 4, 5; A or B; A and C; (A or B) and (C or E); C or E. Best rule = largest (share of failures flagged minus share of controls flagged). Because picking the best flatters it, a leave-one-case-out figure is given as well.
Tiles unreadable in either pass are left out; a second count treats them as not flagged.

**Pass marks (from TASK.md, unchanged).** Useful: best rule flags >= 60 % of failures and <= 10 % of controls, and kappa between passes >= 0.6 for that rule. Drop: > 30 % of controls or < 40 % of failures. Otherwise undecided.

**Statistics.** Wilson 95 % intervals for shares. Mantel-Haenszel odds ratio stratified by case, 95 % interval by resampling whole case sets (5,000 times), plus an exact test on the pooled table.

**Per 1,000 slopes.** Steep slope = 400 m cell of Switzerland with mean steepness at least that of the 10th percentile of the cases. Published rate: 86 failures of 100,000 m3 or more in the Swiss Alps, 1700-2019 (Loew and others 2020, EGU2020-7361). High variant: the number of cases in this list divided by its years.

**Growth.** For each case and its controls 1 and 2: the photo used and one flown 5-12 years earlier (for controls, the flight whose gap is closest, at least 4 years), side by side, blind, one pass: is a crack, trench or fresh scar clearly new, longer or wider in the later photo? Compared with presence of A, B or C in the same tiles.

**Whoever scores** is the AI model that also wrote the code. It did not see the key or any case photo before scoring. It may recognise famous mountains. Any tile it recognises is noted and a count without those tiles is given.
