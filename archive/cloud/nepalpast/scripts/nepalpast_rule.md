> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# nepalpast: rule, fixed before Saint Elias or Nepal were scored (24 December 2026)

Known when written: the Glacier Bay list and how this detector does on it (tuning area); the size, outline area and dates-of-coverage of the Saint Elias list, but no comparison with it; published dates and places of the four Nepal test events; Roback, Marc, Zhong lists. Nepal images were only downloaded, not looked at. Pass marks are those of TASK.md, unchanged.

## Images
- Landsat Collection 2 Level 2 (Planetary Computer), 30 m, cloud under 85 % (Alaska) or 80 % (Nepal) in the catalogue. Two looks a year. Alaska: 1 May to 5 July, 6 July to 30 September. Nepal: 1 October to 15 November, 16 November to 31 December.
- Deviation from "one or two images a year, same path and row", noted: each look is the least snowy clear value of up to 4 (Alaska) or 2 (Nepal) scenes, any path, because single scenes leave too much cloud. Scenes are terrain-corrected. A look is compared only with the same look of earlier years.
- Cloud, shade, no data: rule in `nplib.scene`. Glaciers: RGI 6.2. Heights: Copernicus GLO-30 (2011-2015). Sentinel-2 L2A for checking.
- Ground: Alaska within 1 km of mapped ice. Nepal: within 3 km of mapped ice and inside Nepal's border (geoBoundaries) plus 3 km.

## Change rule (`detect.py`)
- A, new dark ground on ice or snow: snow or ice in the newest clear earlier look and in at least half of up to 4 earlier years (at least 2 clear), and now either snow index under 0.35 with a drop over 0.30, or visible brightness halved (log drop over 0.7) to under 0.36 with near-infrared at least 0.66 of green (shade is bluer).
- B, changed ground off ice: bare in at least 3 earlier years, and brightness, colour, plant index and short-wave ratio together over 4 robust standard deviations from their usual values, one of them by over 0.22.
- Patches: 3x3 median, closing, opening with a 5-pixel disc. Size limit 0.1 km2; patches from 0.07 km2 are listed because edges are lost.
- Rank: A by an extra-trees model trained on Glacier Bay only (`pipeline.train`), B by a fixed formula (`pipeline.scoreB`). Elevation and place are not used. Same ground flagged again within one year counts once.
- Shortlist: Saint Elias 130 best of 0.4 km2 or more and 170 best smaller ones (1999-2019). Nepal 300, 350 and 150 of type B (1988-2026). For the four Nepal test events the numbers are the test blocks' share of Nepal's ground.

## Eye check
- Reading 1: sheets of 30 crops, two earlier years, candidate year, next year; codes only. Lenient: pass unless there is plainly nothing new. Reading 2: everything passed, plus as many decoys and some rejects of reading 1, in new order with new codes, larger crops with both looks of the year and the patch outline; first marks not shown.
- Marks: yes = a new dark or rough tongue or fan, lobed, reaching from steep ground, not there in the earlier looks. Unsure = could be. No = snow line, old deposit melting out, moving moraine, cloud, shade, stripes.
- Kept = "yes" in reading 2 and at least "unsure" in reading 1. "Sure" when both are yes, else "unsure". "Unsure" in reading 2 is listed apart as "possible", not kept.
- Decoys: 40 in Saint Elias, 80 in Nepal: half random unflagged spots, half known Glacier Bay events. Agreement (kappa) on what both readings saw; decoys that fooled the reader.
- Both readings are by the same AI reader, in one session. They are not two people; this is stated with the result.

## Proof
- Saint Elias: a listed event first seen in 1999-2019 is found when a kept candidate of that year or the next overlaps its outline (grown by 30 m) by 30 % of the smaller of the two. Precision: share of kept candidates dated 1999-2019 inside the convex hull of the survey outlines grown by 2 km that match any listed event of that year or the year before.
- Nepal four: found when a kept candidate of the event's first Oct-Dec season or the next has ground within 3 km of the given point. Not visible = no clear look at the deposit in either season.
- Stop rule: any of the three marks fails -> Nepal is not searched; published list only.

## Only if the proof passes
1. **Seen or not:** a 30 m cell counts as judged in a year when either look is clear (not cloud, shade, no data) and at least 2 of the 4 earlier years are clear in the same look. Cells judged but snow-covered now and usually bare are counted as "fresh snow"; bare mapped ice as "debris-covered ice", where deposits are hard to see. Reported by year.
2. **Miss rate (adviser, before any candidate is looked at):** 96 squares of 4 x 4 km, seed 20261224, 16 in each of 6 groups: mainly clean ice, mainly debris-covered ice, other ground; each split at the median number of judged years. Every yearly look 1988-2026 is read by eye for new deposits; anything seen or doubted is then checked with every usable scene of the years around it and Sentinel-2. Miss rate = share of deposits found there by eye that the detector's kept list lacks. Few are expected; the interval is given.
3. **Dates:** for every kept event the last clear scene without it and the first with it, from all scenes. Flag intervals that cross the end of 2007 or 25 April 2015.
4. **Source point:** `pipeline.source_point` (from the top of the changed ground, steepest way up, first lasting 30 degrees or more). Published source points are used for published events.
5. **History test** (`history.py`): record 1988-2026, middle year 2007. List = first seen by 2007, scored = first seen 2008 or later, once per 500 m. Ground: cells of 90 m with mean slope of 30 degrees or more within **1 km** of mapped ice (main); 3 km is a side result. Main score: 2,000 m list against steepness and height on the same area, without April 2015 earthquake events; 95 % interval from 2,000 redraws of 10 km blocks. Pass = difference above zero with its interval above zero. Under 15 later events: "too few to say".
6. Beside it, never instead: with earthquake events; 500 m; without events whose interval crosses the split or April 2015; without the area mapped by Roback 2017; only ground judged in at least 8 years of both periods with yearly image counts within a factor of 2; events of 0.1-0.5 km2, of 0.5 km2 or more, and the largest quarter alone.
7. **2026 slopes:** kept events and published events within 500 m and 2 km of 28.288 N 85.527 E (and the outline in `optical_scar_outline.geojson`) and 28.534 N 84.935 E, with the years judged there.
