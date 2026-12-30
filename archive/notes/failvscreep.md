> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Would open Sentinel-1 products have singled out slopes that later fell?

## Plain summary

**Mostly no, because they could not see them.** Of 66 large slope failures from 2015 to 2025, the open LiCSAR interferograms could not measure 59 (89 %; 95 % interval 79–96 %) before they fell. For rock slopes, the main group, it was 41 of 44 (93 %; 81–99 %).

**On outlines it could measure, the frozen rule flagged few failed slopes, but no like ones:** 1 of 7 failed slopes (Matai'an, Taiwan) and 0 of 198 like slopes. On a wider definition of "measured", listed beforehand: 2 of 20 (Matai'an and Brienz) and 0 of 563.

**Verdict by the marks fixed beforehand: does not help as a screen.** It flagged 1 of 44 rock failures (2 %; 2 of 44 counting Brienz), below the 10 % mark. Whether it separates slopes it can see stays open: only 3 rock cases were measurable.

**It points to a place, not a date.** Both were already flagged one and two years earlier.

## Cases

87 candidates came from the packet, three open inventories and the literature, by a rule fixed before any radar value was read. Dropped: 10 (mines, repeats of one slope), 2 without a date to the month, 8 too small or of unknown size. That leaves 67; one more had no certain position.

| | Failures | Not seen: archive | view angle | coherence | Seen |
|---|---|---|---|---|---|
| Rock slopes | 44 | 20 | 1 | 20 | 3 |
| Glaciers, ice | 12 | 3 | 1 | 7 | 1 |
| Soil, debris | 6 | 1 | 1 | 1 | 3 |
| Volcanic flanks | 4 | 2 | 0 | 2 | 0 |

"Seen" is the frozen definition: at least 100 usable pairs on a quarter of the outline. Counting slopes measured by short pairs alone as well, 45 of 66 (68 %) remain unseen.

For ten natural failures in the packet, others report InSAR motion found in hindsight. Here Achoma was seen but not flagged, and Brienz flagged. Custom processing evidently recovers more than these ready-made products (inferred).

Seen, flagged and missed *(original reference outside this export)*

## Failed slopes against like slopes (measured here)

Each like slope has the same outline shape in the same window, matched on slope, aspect, height, glacier share and coverage.

| Rock slopes | Flagged, failed | Flagged, like | Difference (95 %) | Odds ratio (exact 95 %) |
|---|---|---|---|---|
| **Main comparison** | 1 of 3 | 0 of 78 | +33 points (0 to 100) | no upper limit (from 0.46) |
| Wider definition | 2 of 12 | 0 of 335 | +17 points (0 to 42) | no upper limit (from 5.6) |

All materials, main comparison: 1 of 7 against 0 of 198, +14 points (0 to 43), odds ratio from 0.46. The odds ratios have no upper limit because no like slope was flagged.

- **Rate rank:** failed rock slopes sat on average at percentile 73 of their like slopes (23–100, 3 cases); wider definition 70 (51–87, 12 cases). 50 means no signal.
- **Speed-up in the last year:** none shown. Mean percentile 55 (24–84, 6 cases, all materials).
- **Placebo dates:** with the cut-off one year earlier 1 of 7 flagged, two years earlier 1 of 4; Matai'an each time.
- **Flags elsewhere:** outside the failed outlines, the 37 windows held 170 downslope clusters and 12 uphill ones (noise). A flag alone does not mean a coming failure.
- **Looser rule (75 % of thresholds, secondary):** 1 of 7 failed slopes, about 1 % of like slopes.

**Matai'an** moved at about 11 cm/yr, and was flagged with data ending in July 2023, before the April 2024 earthquake. Others report cracks and deformation there in optical images from 2017–18 ([preprint](https://www.researchsquare.com/article/rs-10678671)). **Brienz** showed about 50 cm/yr on short pairs; only 12 % of it met the main definition.

Failed slopes against like slopes *(original reference outside this export)*

## One-pixel grid error: checked and corrected

The warning was right. I compared all file origins and tested each pair by shifting and correlating.

- **29 of 65 stacks** were affected: 6,210 of their 22,818 pairs sat one pixel off. Nine others had 14 stray pairs. In 12 stacks, phase and coherence disagreed. Labels alone mislead: 22 stacks mix labels, yet no single pair was off.
- Against terrain, 27 whole stacks seemed one to two pixels off. I moved them, but this fit is only good to about one pixel.
- I re-read, corrected and re-scored everything. In 34 cases scored both ways, no flag changed. Blatten fell from 35 % to 16 % measured, so "seen" rock slopes went from 4 to 3. The verdict is the same.

**Langtang (`insar.md`): 2 of 3 stacks were affected.**

| | Published | Corrected | Changed? |
|---|---|---|---|
| Creep | 1.3 cm/yr | 1.3 cm/yr | no |
| Flagged places | 27 | 27 (25 the same) | count no, two places yes |
| Rank | 83 of 5,662 | 57 of 5,661 | **yes** |
| Rate used for rank | 0.94 cm/yr | 1.02 cm/yr | yes |

The slope that failed is still not flagged.

## Exploratory: is poor coverage itself a sign? (independent adviser)

Second set of like slopes, matched on terrain and glacier share but not coverage. Score and marks were hashed before looking; I already knew the uncorrected coverage of 34 cases.

- **Result: undecided.** 4 of 22 rock failures were in the top 5 % (18 %; 5.2–40 %): Brienz, Fluchthorn, Upper Kameng, Baige. The pass mark was 30 %. All materials: 4 of 33 (12 %; 3–28 %).
- **Failed rock slopes were harder to measure than like slopes:** odds ratio 11 (1.9–82). This was not the pass test, but deserves one.

| Rock slopes | Seen, moving | Seen, quiet | Not measurable |
|---|---|---|---|
| All failed | 1 | 2 | 41 |
| Failed, radar data read | 1 | 2 | 20 |
| Like slopes of 22 of these | 0 | 666 | 1,284 |

Brienz counts as not measurable here, though flagged.

## Limits

- **Selection bias.** Well-studied failures are over-represented. The Nepal failure of August 2026 prompted this study and is not counted.
- **Publication dates.** Cut-off is 14 days before failure by image date. LiCSAR does not record first publication, and files were re-uploaded later.
- **Outlines** were mostly drawn on Sentinel-2 images, good to about 100–200 m.
- **Changes after freezing**, all logged: full history re-read for rock cases limited to four years (one ice case, Dehdal, was not); one frame each left out at Brienz and Alausí; one download bug fixed.
- Like slopes may include unrecorded failures. For Matai'an, 17 of 18 needed the wider matching limits.

## Files

`cases.csv` (87 candidates), `results.csv` (705 rows: cases, controls, placebos). In `failvscreep_all.zip`: protocols, `freeze_log.txt` with hashes and times, `grid_check.csv`, adviser test, uncorrected results, code.

Sources: [USGS landslide catalogue](https://doi.org/10.5066/P90VGCSK), [High Mountain Asia inventory](https://doi.org/10.5281/zenodo.10458200), [glacier failure database](https://doi.org/10.5281/zenodo.19477908), RGI 7.0, Copernicus GLO-30, COMET LiCSAR. Contains modified Copernicus Sentinel data 2014–2026.
