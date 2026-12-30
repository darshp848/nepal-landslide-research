> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# nepalpast2: method, fixed before scoring (24 December 2026)

Known when this was written: Glacier Bay images, events and scores (used for all tuning); the *table* of the Saint Elias survey (dates, sizes);
published places and dates of the four Nepal events. NOT looked at: any Saint Elias image, break map, candidate or score; any Nepal image.
Pass marks are those of TASK.md, unchanged.

## Images
Microsoft Planetary Computer `landsat-c2-l2`, Landsat 4 to 9, 30 m, every scene with scene cloud <= 60 % (all of them, no choice by eye).
Alaska 1 April to 5 October (Glacier Bay 1984-2021, Saint Elias 1990-2021). Nepal 15 September to 31 January, 1988-2026.
The cloud flag is used only where the pixel is bright (red or NIR reflectance >= 0.34), because it often marks fresh dark debris as cloud.

## Change rule (whole run of images for each pixel; code `breaks.c`)
- Debris index q (0-1) of each clear observation: low snow index AND dark against the bright ground (75th percentile) within 3.3 km in the same scene.
- Channel A (ice or snow buried): a break is a rise of q of >= 0.20 between two consecutive clear observations to >= 0.35. Score = (q after, same season,
  rewarded for repeat images) x (1 - 1.5 q before), where "before" is the highest of: mean q at the same or later stage of the season over the 6 years before,
  mean q of the last season, and the last observation. Best break per pixel and season.
- Channel B (ground bare before and after): red, NIR, SWIR or NDVI of up to 8 observations before and 6 after separate and move by >= 0.1 reflectance (or 0.2 NDVI) x 1.1.
- Patches: score >= 80/200 or >= 125/200 (both levels tried), closed and opened 3x3, >= 60 pixels, within 3 km of RGI 6.2 ice.
- Channel A patches are ranked by a random forest trained on Glacier Bay only (`train.py`, file model.joblib).
## Size limit and candidate cuts
Deposit >= 0.1 km2 (111 pixels). Channel A: >= 444 pixels and model score >= 0.02, or 111-443 pixels and score >= 0.05.
Channel B: >= 222 pixels, mean score >= 125, edge contrast >= 80, >= 5 % steep ground above, >= 300 m rise to the highest ground within 1 km, >= 100 m height span.
Patches of one season whose boxes lie within 450 m are one candidate, shown by its best patch.
## Reading
`reading_rule.md`. Two readings; the second by a separate reader that never sees the first. Names, dates and scores hidden, order shuffled,
decoys mixed in (random unflagged places near ice; known Glacier Bay events). Kept = sum of the two readings >= 2 ("sure" 3-4, "unsure" 2).
## Scoring on Saint Elias (once)
- Scored events: survey polygons whose first summer of visibility is 1999-2019, area (source + deposit) >= 0.5 km2 for the mark; 0.1-0.5 km2 reported too.
- Candidates: first seen in seasons 1999-2019, within the convex hull of the survey polygons.
- Match (`match.py`): patch covers >= 20 % of the polygon or >= 50 % of the patch lies in it; first image not earlier than 30 days before the survey's last clean date;
  last clean image not later than the end of the first summer after the event. An event is found if a KEPT candidate (any of its patches) matches.
- Precision: share of kept candidates that match any survey event of any size.
- Glacier Bay (tuning) for comparison, whole years left out: 21 of 26 events >= 0.5 km2 become candidates; practice readings kept 39 of 120, 36 right.
## The four Nepal events
Boxes of about 0.14 degrees around each published point, same code and cuts. "Visible" = at least one scene with >= 70 % clear ground within 2 km before the event
(within 3 seasons) and one after (within 2 seasons). Found = a kept candidate whose dates bracket the event (first image after it, last clean image before it or same season)
and whose patch comes within 2 km of the published point. Read blind, mixed with the other candidates of the boxes and with decoys.

## Nepal search (only if all three marks pass)
- Ground: within 3 km of RGI 6.2 ice, 80 to 88.3 E, inside Nepal or within 5 km of its border.
- Could have been seen, per pixel and season: >= 2 clear observations that season, >= 1 in the two seasons before, and either clean ice/snow before (last season's mean q <= 0.35)
  or, off the glacier, >= 4 bare observations before and >= 3 after. Everything else is "could not have been seen" (cloud, shadow, stripes, fresh snow, old debris).
- **Independent miss check, drawn and read BEFORE any Nepal candidate is looked at:** 144 random places of 3 x 3 km (seed 20261224), 36 in each of four groups
  (clean / debris-covered ice x fewer / more clear images than the median), each looked at in one strip with the best image of every season 1988-2026 (all place-years of that place),
  Sentinel-2 added from 2016 where a change is suspected. Events >= 0.1 km2 seen there and not kept by the search = misses.
- For every event: last clear image without it, first clear image with it, from all months of the year.
- Source point: centroid of the highest tenth of the outlined patch, moved to the nearest cell of >= 30 degrees that is not lower, within 1 km; if none, left where it is. Published points: moved to the nearest cell of >= 30 degrees within 1 km.
## History test
- Ground: cells of 90 m, slope >= 30 degrees (Copernicus GLO-30), within **1 km** of RGI 6.2 ice (as in the Alaska rule); 3 km only as a side result.
- List: events first seen in seasons up to 2007 (middle of 1988-2026). Scored: 2008 and later; later events within 500 m of another later one count once (the earliest).
- H2: cells within 2,000 m of a list event. B: logistic regression on slope and standardised elevation, list events against 5,000 random cells (seed 20261224), balanced, standardised, C = 1, cut at the area of H2.
  H at 500 m as second look. Events whose own cell is outside the ground or under 30 degrees are missed by every list.
- 95 % interval: 2,000 redraws of 10 km blocks of later events, seed 20261224.
- Main count leaves out events triggered on 25 April 2015 (and its aftershocks); both given. Fewer than 15 later events: "too few to say".
- Beside it: (a) without events whose date interval crosses the 2007/2008 split or April 2015; (b) also without the ground mapped as shaken by Roback et al.;
  (c) only ground judged in >= 5 seasons of both halves with a ratio of judged seasons between 0.5 and 2; (d) events >= 0.5 km2 alone; (e) 3 km ground.
