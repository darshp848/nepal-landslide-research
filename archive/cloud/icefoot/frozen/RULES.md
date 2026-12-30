> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# icefoot: rules, written before any end outline was opened for any slope

## Dates
- An outline labelled year y is made from pictures of 20 July - 20 September of y-1 and y (user guide, 1.3.2 and 2.2). **Last outline** = highest y with 20 September of y before the first possible day (`first`).
- **Starting outline** = the one whose middle (19 February of its label year) lies nearest to ten years before `first`; at least six years before the last one, else missing. Twenty years the same, only for events of 2006 on.
- **Known problem, found before the run.** The guide and the paper (10.3390/rs14184582) say the pictures first went through LandTrendr, which bends every year's values to straight pieces fitted through the whole 1985-2020 series. Heights of 2014-2017 enter every year, and the network learned from outlines of about 2008-2010. So pictures from AFTER a collapse can shape an outline labelled before it. Stepping back two years does not cure this.
- **Therefore two levels.** STRICT: `first` after 20 September 2020, when every picture in the whole data set is older. LABEL YEAR: the label taken at its word. Only STRICT satisfies "all pictures end before the collapse". If STRICT has fewer than 20 usable cases, or not all three regions, the verdict is "not testable", and the label-year result is given as what the outlines would say if their labels were honest. It cannot raise the verdict.

## Foot, zone, measure
- Copernicus 30 m heights on the outlines' own 30 m grid, moving mean over a circle 500 m wide. Direction = steepest way down at the source cell on those heights. Foot, zone and sector rules as in `icelib.py`: nearest ice cell, 100 m lower or more (smoothed), within 45 degrees, within 3 km; circle of 500 m radius.
- Ice = the "overall" outline: clean ice and rubble-covered ice together.
- Primary = cells with ice in the starting and none in the last outline / all cells of the zone. Variants shown: minus gains; divided by the ice that was there; last outline moved back two years.
- Missing (never zero): any cell outside Alaska or without height met before the foot is found; under 80 % of the zone inside Alaska; no pair of outlines.
- **Main analysis:** ice covers half or more of the ground within 1.5 km of the foot on its downhill side and no higher than the foot, in the last outline. Collapses and like slopes alike; at least 20 like slopes must remain.
- Against itself: loss in the last window minus the mean loss in all windows of equal length on the same slope that start at least two years earlier; two or more such windows needed. Windows after the event are not used.

## Cases and like slopes
- `first` in 1996 or later. Going through time, a case within 1 km of a kept one is a repeat. Shaking of 0.05 g or more in the date window = earthquake, apart.
- 50 like slopes: surveyed ground of the packet, 1-40 km away, same rock class, foot touching ice in the same starting outline, at least 300 m apart; nearest in slope (2 degrees), height (400 m), facing (60 degrees), glacier size (factor 2.5), distance to nearest earlier collapse (factor 1.35 on distance + 250 m); limits widened step by step to 4 times. Fewer than 30: left out.

## Smallest retreat the outlines can resolve
Larger of (a) the ice edge moved by one 30 m pixel across the zone, 3.8 % of it, and (b) the 95th percentile of apparent ice GAIN in the like slopes' zones, since real growth is rare there. Share of main cases above it under 30 %: "not testable".

## Check by eye
60 zones in `eye_key.csv` (30 cases, one like slope of each, shuffled). Five fixed points per zone (centre and 300 m north, east, south, west): ice or not in the picture before the event; rubble-covered ice is ice. Read before the key or the outlines are joined. Agreement with the last outline = share of readable points; pass at 80 % or more and a difference of 15 points or less between the groups.

## Tests
As in TASK.md. A: mean rank, ties half, 10,000 redraws of 10 km blocks within regions. B: per case, all ice-touching steep ground of its region and date under the same main rule; log(distance + 100 m) alone, and with the primary measure in a logistic model trained on the other two regions; a case whose own cell is under 30 degrees counts as missed; gain = mean of three regions, 1,000 redraws with refitting. Secondary p: draw one member of each set, Holm over three.
Order of the verdict: decoys, check by eye, strict dates, share seen under 30 %, then useful / weak / drop / undecided; opposite sign on surely older heights caps at undecided.

## What this many cases could show (before the run)
Average rank: smallest shift found in 80 % of tries = 2.8 x 0.289 / root(n), before allowing for neighbours: 147 cases 0.067; 100 cases 0.081; 5 cases 0.36. Test B: with 147 cases a gain of 10 points is about 15 extra cases; the interval would be roughly +-7 points.

## Diagnostic, enters no test
Ice and rubble share of the zones in outlines 6 years before to 6 years after. It uses later outlines and is only for judging how the outlines treat fresh debris.
