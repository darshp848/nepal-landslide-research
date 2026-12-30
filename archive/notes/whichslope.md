> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Which slope will fall? How small a watch list can be (Fable, 24 Dec 2026)

Research, not a hazard map. No standing slope is named. [M] measured here, [I] inferred, [X] found after the frozen run, exploratory.

## Answer
**Yes, something beats steepness and height: the region's own past.** In three complete Alaskan surveys, lists made from collapses of 1984-2004 were scored on 161 later collapses (2005 on) [M]:

| Watch list | km² (share of searched steep ground) | Later collapses inside |
|---|---|---|
| Nearest to an earlier collapse, top 1 % | 31 (1 %) | 18 % (11-24) |
| Same, top 5 % | 155 (5 %) | 29 % (18-40) |
| Within 2 km of an earlier collapse (primary rule) | 561 (18 %) | 44 % (32-54) |
| Region's own map of terrain and ice, same 18 % | 561 | 47 % (36-57) |
| Steepness and height, same 18 % | 561 | 18 % (10-28), which is chance |
| Steepness and height, top 5 % | 155 | 7 % (2-12) |

- **Rates [M]:** inside the 2 km list 7.8 collapses per 1,000 km² a year (6.1-9.9); outside 1.4 (1.0-1.8); ratio 5.8 (3.0-9.7).
- **The short list is old scars [X]:** ground within 500 m of a collapse of 1984-2004 is 74 km², 2.4 % of the searched ground. It held 72 of all 221 listed later collapses (33 %): 60 per 1,000 km² a year (47-75) against 4.2 on average. The later event came a median of 15 years after the earlier one, never under 4, so this is not one deposit mapped twice in following summers.
- **History does not beat a map the region fits to its own early collapses**: -3 points (-14 to +5). Joining the two adds nothing.
- **Inside steep ground near ice, steepness and height carry no information.**

Lists *(original reference outside this export)*

## Pass marks, frozen before the run
Rule and script hashed 09:01 UTC (`data/whichslope/FROZEN_RULE.md`, `HASHES.txt`).

| Mark | Result |
|---|---|
| 1. History beats steepness and height at equal area | **Passed**: +26 points (14-36); regions +20, +9, +38. On the strict split (list to 2014, scored 2015 on): +19 (4-31), but one region is -4, so there it **fails** as written |
| 2. History beats the region's own map | **Failed**: -3 (-14 to +5) |
| 3. Top 5 % holds 30 % in every region | **Failed**: 26, 23, 34 % |
| 4. Joining history and map helps | **Failed** |

- Rolling list, renewed every year (named beforehand): 81 of 161 = 50 % on 21 % of the ground.
- Without "same scar again" (later events within 500 m of a list event removed): 28 % inside against 16 % (+12, 1-23); rate ratio 2.6 (1.4-4.4). Most of the gain is the scar itself.

## What the region tells you that an outside rule cannot [X]
- Terrain fitted in the region, without ice: 18 % in the top 5 %. Ice map alone: 6 %, chance. Rock type and facing direction alone: 7 %.
- So the gain is not just "where debris lands on ice and is seen"; it is a local mix of terrain [I].
- Collapses near old scars are no smaller: median 0.42 km² against 0.33 (p = 0.98). Of 29 later events of 1 km² or more, 8 lay within 500 m of an earlier one.

## For a country with N slopes, a few sensors and an alarm
My arithmetic on the simulated table (`forecast_check.csv`): a sensor on every slope warns of 64 % of collapses in the base case, 5 to 33 % in the harsher ones.

| Sensors on | Collapses inside | Warned, base | Warned, harsher cases | Same number placed blindly, base |
|---|---|---|---|---|
| Old scars, 2.4 % of ground [X] | 33 % | 21 % | 2-11 % | 1.5 % |
| 2 km list, 18 % | 44 % | 28 % | 2-15 % | 11 % |

- One collapse a year needs about 17 km² of old-scar ground (13-21), some 70 slopes of 0.25 km², against about 240 km² (950 slopes) unranked [X].
- **Two thirds of collapses still fall outside any short list.** It does not replace the valley alarm.
- **Nepal cannot make this list today:** it has no complete, dated survey of past collapses. Making one from Landsat since 1984, as the USGS did, is the measurement that would change most.

## How this can be wrong
- **Seeing, not falling.** Surveys find debris only on ice or snow, and people look harder near known events. The ice map alone scoring at chance speaks against the first; nothing here tests the second.
- **Alaska only**, three neighbouring ranges, events of 0.1 km² and more, most far smaller than Langtang. Not tested in the Himalaya. Whether Langtang's slope had failed before is not known to me.
- **The 500 m figures came after the frozen run.** 500 m was the "same scar" distance fixed beforehand; its rate was not a registered measure.
- The frozen rule counts repeats within 500 m among later events once (221 became 161), which works against history.
- The elevation model (2011-2015) already shows early scars. Scoring only 2015 on gives the same picture (map: 21 % in the top 5 %).
- **Not a new discovery.** The Saint Elias survey reported it in 2020: 122 of its 220 rock avalanches came from 34 source areas that failed 2 to 14 times (Bessette-Kirton and Coe, doi 10.3389/feart.2020.00293; read by the coordinator). Ordinary landslides do the same in Italy (Samia 2017, doi 10.1016/j.geomorph.2017.04.039) and in the Nepal Himalaya (Roberts 2021, doi 10.1016/j.geomorph.2021.107868), abstracts read only. What we add: lists scored forward in time, in square kilometres, in three surveys.

## Joining with `heights`, `oldphotos`, `failvscreep` (frozen with the rule, same hash)
1. A track counts only if it passes its own frozen mark; otherwise its ratio is exactly 1. No rescue by subgroup.
2. Passing track: ratio = share of failed slopes flagged / share of controls flagged, at the **lower** end of its 95 % interval. Langtang is excluded.
3. A slope a track could not measure keeps ratio 1 and is called unseen, not quiet.
4. Ratios multiply only if two passing tracks' flags agree no more than chance among controls; otherwise only the stronger counts.
5. The one joined figure: the rate inside the list times the joined ratio.

## Checked with separate code (coordinator, `code/gaps/check_history.py`)
- **Holds.** Without any terrain data, 500 m circles round the 1984-2004 collapses cover at most 104 km2; 89 of 221 later collapses began inside (59 of 112, 10 of 39, 20 of 70). The report counts 72 because it leaves out 17 whose own cell is under 30 degrees.
- **Do not measure this with the frozen control points:** they were kept 1 km away from every collapse, which would make the effect look endless. The report rightly uses the full map of steep ground instead.
- **Prone places, not chain reactions:** shuffling the years among the same sites gives the same overlap (52, 23 and 42 % against 53, 26 and 29 % seen). So this says where, not when.
- **63 pairs share one map point** because collapses were placed on a 90 m grid. The Saint Elias authors compared successive images to tell new deposits from old ones, so double counting is unlikely there; not checked for the other two surveys.
- Saint Elias carries much of it: 59 of the 89.

## Corrections after an outside review (`codex_05_next.md`, tested in `code/whichslope/w4_size_check.py`)
- **Not shown for the largest collapses.** History against steepness and height, size chosen first, repeats then removed: 0.5 km2 or more 28 against 12 of 62 (+26 points, 6 to 43), holds; 1 km2 or more 10 against 7 of 28 (+11, -25 to +41), cannot tell; 2 km2 or more 2 against 5 of 9. Exploratory.
- **The Saint Elias search edge was drawn round all its collapses, later ones too.** Without that region the result stays: 29 against 16 of 85 (+15, 4 to 27), on 12.6 % of the ground.
- **"Never under 4 years" above is wrong.** It looked only at the nearest earlier collapse. Taking the latest one within 500 m, gaps go down to 1 year (3 of 89 under 3 years).
- **The average rate above mixes two groups.** Counting only the 175 later collapses on steep ground it is 3.3 per 1,000 km2 a year, not 4.2; inside old scars it stays 60.
- **Withheld from the report:** the table of sensors and warnings above, since the largest collapses matter most there.

Files: `code/whichslope/` (w1 frozen; w2, w3 afterwards), `data/whichslope/`.
