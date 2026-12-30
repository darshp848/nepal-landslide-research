> **Historical project record.** AI-generated analysis or review, December 2026. The [project guide](../README.md) records later changes and limitations.

## 1. Whichslope — the strongest objection

**The advantage disappears for the larger collapses, which are the ones you most want to warn about.**

I joined `later_events_scored.csv` to the frozen `cases.csv` by event ID and independently recounted the results. All three lists cover the same area within each region.

| Later collapses | History | Steepness and height | Regional map |
|---|---:|---:|---:|
| All 161 | 71 | 29 | 76 |
| ≥0.5 km², 53 | 24 | 11 | 25 |
| ≥1 km², 22 | 5 | 7 | 7 |
| ≥2 km², 9 | 2 | 5 | 5 |

These are exploratory results. There are too few large events to conclude that history performs worse. But there is no demonstrated advantage for them. Deposit area is also an imperfect measure of destructive potential.

**Three further findings from the files**

- **The denominator partly knows the answer.** `pastplaces_all/scripts/s3_cases_controls.py:66–73,135–137` constructs the Saint Elias search boundary from the outlines of *all* collapses, including future ones. The direction of bias is uncertain. Excluding Saint Elias, I get 29/85 inside history on 12.6% of ground, against 16/85 for steepness and 37/85 for the regional map. The geographical result survives.
- **The claimed minimum four-year gap is wrong as a statement about recurrence.** `w2_after.py:62–64` selects the spatially nearest earlier event, ignoring more recent neighbours. `check_history.py:43` repeats that choice. CHU040 and CHU041 are 90 m apart, in June 2004 and June 2005 (`cases.csv:330–331`). This does not establish double counting.
- **The background rate mixes populations.** `w2_after.py:63–70` counts all 221 events against steep ground, although only 175 qualify. The comparable overall rate is 3.33 per 1,000 km²/year, versus the reported 4.2. The main 44% survives my check.

**Test today.** Repeat the comparison for ≥1 km², filtering by size *before* removing repeats. The frozen procedure discarded seven of 29 large events, six of which history caught. Refit nothing. Report paired differences with spatial uncertainty and leave each region out. A consistent positive advantage over both maps would change my judgement. Until then I would withhold the sensor-placement calculations.

## 2. Nepalpast — the risk is finding easy-to-see places twice

A clean glacier can reveal successive deposits. Debris-covered ice may conceal both. Monsoon cloud and subsequent snow can erase the evidence between annual snapshots. That alone could produce apparent recurrence. Alaska tuning cannot establish Nepal sensitivity, particularly for mixed ice failures.

The pass mark is a reasonable **stop rule**, but weak evidence of a usable inventory. Recovery is tested at five times the minimum deposit area. Four famous Nepal cases are selected for conspicuousness, and one is earthquake-triggered. Fifteen later events may represent very few independent valleys.

**Capture–recapture:** I would reject a single estimate of completeness. Both searches use much the same imagery and known examples. Shared misses inflate agreement and generally underestimate the missing population. Neither search can reveal a class invisible to both.

**Three messages ready to paste**

1. Freeze a random sample of Nepal place-years before seeing candidates, stratified by clean ice, debris-covered ice and image availability. Independently inspect these using every usable image and finer Sentinel-2 where available, including places neither search flagged.
2. Record the last clear negative and first clear positive for every event, flag intervals crossing the time split or the 2015 earthquake, and publish a sensitivity count excluding ambiguous intervals and the earthquake-affected area.
3. Alongside the unchanged primary score, repeat the comparison on ground observable in both periods, matching earlier and later image opportunities. Publish recovery separately for 0.1–0.5 and ≥0.5 km², and freeze the source-location and common ground-mask rules before scoring.

The last point matters because Nepal's task specifies 3 km from glaciers while Alaska's scoring ground uses 1 km.

## 3. One thing to try before next monsoon

**Find settlements whose apparent escape route depends on a bridge that the flood could remove.**

`flownet.md` calculates walking time across elevation grids. Roads were used only for sensor access. A short uphill distance can conceal an impassable bank, retaining wall or single crossing.

Take ten exposed settlements. Compare the existing escape estimates with routes along mapped paths and roads, then remove river crossings and low riverside links. Count buildings that lose an escape route within the available minutes.

Kill the idea if almost nobody changes category across reasonable walking speeds and flood heights. Otherwise prioritise those locations for a locally timed escape drill and inspection of alternative paths.

A screening test is feasible in 15 hours using OpenStreetMap, Overture buildings, Copernicus elevation and existing flood timings. Missing paths make field verification essential. I have not checked local map completeness.

## 4. Three sentences for the report

Past collapses helped identify where others occurred in Alaska, but we have no reliable way to tell when a mountain will fall. Instruments sometimes detect a collapse quickly enough to warn people downstream, yet the tested alarm missed eleven of seventeen large events and all seven Asian cases. Before next monsoon, test whether people in exposed settlements can actually reach higher ground after receiving a warning, including when bridges are unavailable.

**I would exclude** numerical promises of deaths prevented, the 39% satellite-and-sensor claim, any Nepal prediction based on Alaskan recurrence rates, and any combined warning probability obtained by multiplying the pending studies' results. Agreement consistent with chance among controls does not establish the independence that multiplication requires.
