> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# slopewatch on real satellite files (24 December 2026)

Research, not a warning system. Marks fixed first: `data/nisar/rules/FROZEN_SLOPEWATCH_REAL.md` (sha256 begins bd0db9aebaba8888). Tool: branch `build/slopewatch`, commit 2e94bb8, settings untouched. Crops: `code/nisar/goff_crop.py`.

## Answer
**The tool can read real files, but it could not answer for the slope that fell.** It refused the key pair of 26 July to 19 August, so it would not have raised a flag.

| Mark | Result | |
|---|---|---|
| R1 real files are read, layout as expected | 5 of 5 | passed |
| R2 last pair flagged, 60.6 cm inside its reading | refused: the cells of the area disagree by 33 cm, limit 30 | **failed** |
| R3 four earlier pairs not flagged | one read (6 cm, give or take 29), three refused (scatter 111, 143 and 39 cm) | none flagged, but only one was a test |

## Looked at afterwards (exploratory, no mark)
- **The value underneath agrees.** Before the refusal the last pair reads +56 cm in the tool's own window size, +48 and +64 cm in the two others; our earlier readings were +53, +64 and +69 cm. Same files, other code, so this checks the arithmetic, not the movement.
- **Most ground can be read.** Of 600 random places within 10 km, 90 to 93 % pass the tool's scatter limit in each pair; typical scatter is 5 to 9 cm, and 95 % of those readings lie within 9 to 12 cm. This counts all ground, not steep slopes only.
- **The slope that fell belongs to the ragged 7 to 10 % in four of five pairs.** With the surveyed scar outline (0.75 km2) instead of the rough box, all five pairs are refused.
- Real matching windows are 317 m across and 286 m along the track. The marks in the build assumed 240 m; its own trial with 400 m found 85 % of planted shifts, not 90.

## What follows
1. The passes on made-up files do not carry over to ragged ground. The made-up slopes were as calm as their surroundings.
2. **Do not raise the limit of 30 cm because of this result.** It came from a test on 5,308 other readings (R06), where it cut false readings from 1.26 to 0.08 %. A better way for ragged ground needs its own test on slopes nobody has looked at, for example reading the calm part of a slope, with the false flags counted.
3. The report should list "cannot be read" slopes at the top, not in the last line: a slope that is refused is not a quiet slope.
4. That a slope which failed was hard to read fits an earlier lead (failed rock slopes were harder to measure in Sentinel-1 maps, odds ratio 11, `failvscreep.md`). One slope, seen afterwards: a lead, not a sign.
