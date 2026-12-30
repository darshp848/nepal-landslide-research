# Why P523 received more attention than P179

[Project overview](../../README.md) · [All follow-up studies](../) · [Illustrated report](findings.html)

**Result.** P523 retained a localized radar signal after stricter checks. P179 lacked enough consistent radar coverage. PlanetScope imagery did not independently confirm movement at either site. Both are in southern Tibet.

## Why this test

Both sites stood out in the [ten-site comparison](../ten-sites/). If the usable pixels change between dates, a radar average can change simply because it sampled a different part of a slope. Optical images can help if the expected shift exceeds the errors measured on nearby terrain.

## What the AI did

It recalculated radar changes using pixels that remained usable throughout a shared time window. In a separate check, it compared 18 full-resolution PlanetScope clips from 2017–2026 using 14 planned image pairs, filtering for clear terrain, successful matches and usable controls.

## What it found

- **P179.** Neither primary radar track had the required 17 consistent cells. One October interval accounted for over half the apparent change on track 098. The other track had a gap during that interval.
- **P523.** On track 048 the apparent change over the record through 26 December 2026 fell from 36.81 to 24.81 mm when the pixels were held fixed. The signal persisted, but its size depended on how the measurement was made.
- **Optical evidence.** Only four red-band pairs passed quality checks. None showed downhill displacement above the local control threshold. In one P523 winter pair, red and near-infrared measurements indicated opposite directions. No pair entirely within 2026 passed all checks.

## What to check next

P179 needs repeat observations of the same terrain through autumn. At P523 the next question was whether [snow could explain the radar pattern](../p523-snow/). The P523 center used for this whole-patch analysis differs from the later small test circle.

[Fixed-pixel results](fixed.csv) · [Planned optical pairs](optical.csv) · [Exploratory pairs](optical_extra.csv) · [Snow checks](snow.csv) · [Study design](design.txt)

In the optical files, `along` gives the estimated shift along the slope in meters. Positive points downhill. Check `quality` and the nearby control threshold `group90` before interpreting direction.
