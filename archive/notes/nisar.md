> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# NISAR track: would a blind scan have flagged the slope?

Every test and correction, with clock times: `data/nisar/rules/LOG.md`. Hashes of each frozen rule: `REGISTRY.md` beside it.
**Corrections kept in view.** (1) Log times before 19:02 CST on 23 Dec were estimates, later rebuilt from file times. (2) Found 22:27: in the two Alaska windows of the holdout the look
vectors were on the wrong axes. Section 6 now uses the rescored windows. (3) I blamed the baseline for the sign flips in section 7: wrong.

## Short answer
**Blind scan: no, not in a way anyone could have used.** Of 24 pairs that end before the collapse (7 public in time), the rule flagged the scar in one, public 12 days ahead: 18 cells
against a minimum of 16, in ground whose unwrapping the product itself does not trust, direction unknown. Elsewhere it gives about 39 alerts per 1,000 visible km2 per month, as
often uphill as downhill, none followed by a known failure.
**Checking one slope already under watch: yes, with care.** Pixel offsets that became public 36 hours before the collapse read +60 cm on the scar, and viewing geometry does not explain
it. An ordinary slope reads 40 cm or more in 0.5 % of pairs. But Chamar failed after reading "still", so a "no" is not safety.

## 1. What was public before the collapse (26 Aug 2026 02:52 UTC)
Seven pairs, published 12 to 25 August (`figures/nisar_1_timeline.png`). In phase, track 098 (ascending) sees 5-18 % of the scar; track 048 none, all layover. Key pair 26 Jul-19 Aug
(24 days, because of a data gap): offsets (GOFF) 24 Aug 14:21, phase (GUNW) 25 Aug 01:07, images with both bands (GSLC) 25 Aug 22:32.

## 2. The blind rule
Unwrapped phase minus ionosphere, minus the median of a 500-1500 m ring; flag above max(2 cm per 12 days, 4 x scatter), area >= 0.10 km2, slope >= 25 deg.
Frozen 18:32:20 on 23 Dec, before the first unblanked run. I knew the place and the published "up to 30 cm", and tuned on this scene with a 5 km disc blanked.

| Seven live pairs | Version 1 (as frozen) | Version 2 (five coding faults fixed, same thresholds) |
|---|---|---|
| Scar flagged | once, 14-26 Jul, rank 1 of 2 | the same, 18 cells, +6.2 cm |
| All clusters / off glaciers | 42 / 38 | 44 / 39 |

Lost if the minimum area is 0.15 km2 or the coherence cut 0.40.

## 3. What moved (range change, positive = away from the radar = downslope)
| Pair | Rock patch, 0.083 km2, 11 % of the scar | Reading |
|---|---|---|
| Jan-Mar, 8 Jun-14 Jul | within +-1.5 cm per 12 days | quiet |
| 14-26 Jul | +6.7 **or** -5.4 cm | **ambiguous**; triangle closure cannot settle a whole cycle |
| 26 Jul-19 Aug | **+54 cm** two-band (statistical +-7, honest 10-20) | offsets +53/+64/+69, my speckle match +54 +- 9 (but a false -30 on 2-14 Jul) |

- **Not a baseline error (R07).** Fitted on 20 earlier pairs (baselines -141 to +188 m), the baseline part of the last pair (+45 m) is -1 cm; **+61 +- 12 cm is left** (95 % 36-85), rank 1
  of 190 matched slopes before and after. By the marks set beforehand the movement stands.
- Same two images: **consistent, not independent.** Two-band shares the geometry, so it cannot rule that error out; the fit does. Neither excludes a local fault in the 19 Aug image.
- On 12 Aug the patch was bare rock or debris in Sentinel-2; buried ice cannot be excluded.
- ICIMOD's "up to 30 cm" has the same sign, about half the size, and no stated error.
- **Failure date:** inverse velocity cannot give one. The best case, 20 Aug, contradicts the 2-14 July pair.

## 4. Does the scar stand out? (R03; `figures/nisar_3_equal_freedom.png`)
Each of 201 matched off-glacier slopes in 40 x 40 km got the same freedom to pick its best patch. The scar ranks **1 of 191** by its most coherent piece (54 cm; largest control 40)
and by its largest window (80; 47), 3 of 191 in offsets. Made after the event.

## 5. Against published work (`figures/nisar_2_patch.png`)
- **Meena, 22 Sep 2026 (10.21203/rs.3.rs-11022365/v1) published the first blind footprint scan:** 101 zones in 116,707 km2, 93 on glaciers, the source ordinary. We claim neither
  the first blind scan nor the first pre-event NISAR motion. The source zone in that scan lies on glacier ice and misses our rock patch.
- **Kutoglu and others (10.3390/rs18213727) report about zero here.** Missed cycles explain it: unwrapped (-0.7 cm) equals wrapped phase (-0.9 cm), all 11 cells labelled 0.

## 6. Holdout: how often does the blind rule cry wolf? (H01; `figures/nisar_4_holdout.png`)
Rule v2, frozen first. 17 random windows of 82 x 82 km in six regions, 12 pairs each, 17 Jun-1 Dec 2026. Rates are per 1,000 visible km2-months (95 %, clustered).

| Phase alerts off glaciers | Alerts | Visible km2-months | Rate, six regions | Without Alaska |
|---|---|---|---|---|
| All windows | 6,402 | 162,200 | **39 (27-59)** | 39 (25-60) |
| Glaciated | 4,984 | 97,200 | 51 (32-82) | 51 (30-87) |
| Little ice | 1,418 | 65,000 | 22 (10-47) | the same |
| Also in the pair before | 546 | 162,200 | 3.4 (1.5-7.6) | 3.3 (1.3-8.8) |
| Offsets (second detector) | 12,617 | 221,900 | 57 (32-102) | 55 (27-111) |

- **Followed by failure within 30 days: 0 of 5,574;** 828 more are too recent. I found no unlisted failure of 1 million m3, but news from the Pamir is thin.
- **Mostly noise:** 2,724 alerts point uphill, 2,661 downhill. On glaciers the detector finds downhill flow (890 against 101), so the signs are right.
- Unexplained: Alaska's offset alerts point uphill 906 to 168.
- **Slopes that failed: none caught.** Chamar (10 Oct) and Wanlixi (21 Jun): visible, no alert, **two misses**. Lete: the published position is on 8 degree ground, so it tests nothing.
- Not registered: 18 % of alerts score at least as high as the scar flag; persistent alerts are 241 downhill, 260 uphill; net benefit (Vickers 2008) is negative.

## 7. Checking a slope somebody already watches (R05; `figures/nisar_5_watched_slope.png`)
The scar's outline, turned to face the slope; median offset against its 500-1500 m ring. 240 random ice-free slopes of 25-60 degrees in each of the 17 windows, 204 pairs.

| Reading in one pair | Downslope | Upslope (noise) |
|---|---|---|
| 40 cm or more | 154 of 29,631 = **0.52 % (0.17-1.63)** | 0.37 % |
| 20 cm or more | 1.39 % (0.66-2.92) | 1.13 % |
| 40 cm, two pairs in a row | 0.06 % (0.02-0.23) | 0.03 % |
| 40 cm, and two-band within 20 cm | 0 of 1,976 (below 0.35 %) | 0 |

- **By the marks set beforehand (1 % and 5 %): useful.** But the interval crosses 1 %, the Karakoram exceeds it (1.6 %), and upslope is about as common: noise.
- **The baseline does not explain them (R07):** it fits 2 of 147, fewer than wrongly assigned baselines do (3.6 %). The sign flips come partly from errors in single images (post hoc).
- **40 % of slope-pairs could not be measured:** 29 % because the radar cannot tell up from down there, 8 % for too few cells. A third of slopes never could.
- "Two in a row" would have missed the scar: it read +8 cm in the pair before, and +21 to +28 cm in four older pairs (public only in September).
- **Slopes that failed are too few for a hit rate.** Scar: yes. Chamar: -6 to +8 cm in 11 of 12 pairs, the last ending four days before failure. Wanlixi: no offset product found; two-band
  +-3 cm until March, three months before. Lete: still, position doubtful.
- **Scatter check (R06):** drop readings whose cells scatter by more than 30 cm. Found here, then confirmed, narrowly, on 5,308 readings in other Nepal stacks: 1.26 % falls to 0.08 %, 90 %
  of readings kept. The scar passes (13 cm).
- **Delay, second image to public offsets:** median 99 hours for images since 12 August, worst tenth over 523.

## 8. Limits and next steps
- The blind rule was tuned on the scene it flagged; it needs well unwrapped phase, so it misses fast motion. R05 reuses the holdout windows and was designed on Langtang.
- Without the scatter check, two of the five other Nepal stacks lie well above the 1 % mark (tracks 149, 2.5 %).
- Next: test the scatter check outside Nepal; do not run the blind rule as an alarm.

Tables in `data/nisar/`: `flagged_clusters.csv` (v1), `flagged_clusters_v2.csv`, `holdout/h01d/holdout_clusters.csv` and `rates.json`, `holdout/watch/watch_rates.json`, `baselines.json`,
`base_test.json`.

## Urgent mode over Nepal (added 24 December 2026, counted from the public file list, no login)
NISAR has an urgent mode (about 6 hours by its own page; US agencies can ask for it by hand; it starts by itself only for earthquakes and volcanoes).
- Box 84 to 86.5 E, 27.5 to 29 N: 176 urgent files. **The first image handled this way is from 28 August 2026, two days after the collapse.** None before.
- Delay from image to public file: median 9.8 hours, quickest 5.7. **Normal delivery was about 80 to 134 hours in August, but about 45 hours since the end of August**, so the gain today is about five times, not ten.
- No urgent files for images between 28 September and 25 October, so none around the Chamar collapse of 10 October (normal delivery then: 45 to 53 hours, later up to 18 days).
- **Since 30 October almost every pass over central Nepal comes in urgent mode too** (20 of 22 passes to 21 December, mostly 6 to 12 hours). So the mode is already on there.
- Who asked, and why it paused, is not known to me. Speed alone is not a warning: 0 of 5,574 blind alerts were followed by a known failure.
