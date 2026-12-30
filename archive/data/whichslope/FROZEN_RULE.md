> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# whichslope: rules and pass marks, fixed before any result

Known when written: the pastplaces report (rules trained elsewhere fail; inside a region AUC 0.66 to 0.88), knox (no clustering at 5 to 100 km within 60 days), table shapes, column names and year ranges. Not known: any distance between cases, any score of the rules below.

## Data
`data/cloud/pastplaces/pastplaces_all/frozen/`: cases.csv (STE, GLBA, CHU), background_ground.parquet (set "main": steep cells of 30 degrees or more within 1 km of mapped ice; area = sum of cell_km2). HMA is not used.

## Time split
- Main: events with year <= 2004 make every list and fit every model. Events with year >= 2005 score them.
- Strict (elevation model cannot show the scar): list from year <= 2014, scored on year >= 2015.
- Rolling (side result): each scored event is judged against all events of earlier years.

## Scored events
- A later event counts once. Later events within 500 m of another later event in the same region: the earliest only.
- A later event whose own cell is under 30 degrees (slope column) is missed by every list, as in pastplaces. Shares are also given for in-domain events only.
- Side result: later events within 500 m of a list-making event ("same scar again") removed.

## Rules
- **H2 (history, primary):** watch every searched cell within 2,000 m of the point of a list-making event.
- **H (history, graded):** score = minus the distance to the nearest list-making event. Lists: top 1, 5, 10, 20 % of searched area.
- **B (simple):** logistic regression on slope and elev_z, fitted inside the region: list-making events (label 1) against 5,000 random background cells drawn with seed 20261224 (label 0), balanced class weight, standardised, C = 1.
- **R (region's own map):** same, with slope, slope250, relief1k, tpi1k, curv, north, east, elev_z, rk_meta, rk_plut, rk_volc, dist_ice, icefrac.
- **HR (joined):** mean of the area-weighted rank of H and of R.
- Each rule is compared with B and R cut at the same area as the list it is compared with.

## Measures
- km2 watched and share of searched ground; share of later events inside; events per 1,000 km2 a year inside and outside (scored years: STE 2005-2019, GLBA 2005-2020, CHU 2005-2024), with exact Poisson intervals; rate ratio.
- 95 % intervals for shares and differences: 2,000 redraws of 10 km blocks of later events (column block), seed 20261224, list held fixed. Pooled = all later events of the three regions together.

## Pass marks
1. **History beats the simple list:** pooled share inside H2 minus pooled share inside B at the same area is above zero with its 95 % interval above zero, and is not negative in any of the three regions.
2. **History beats the region's own map:** the same against R.
3. **A usable short list:** the top 5 % of searched ground by H holds at least 30 % of later events in each region (the pastplaces mark).
4. **Joining helps:** HR at 5 % holds more than both H and R at 5 %, pooled, interval of the smaller difference above zero.
5. If 1 fails: "no list beats steepness and height". Marks 1 to 4 are reported as passed or failed whatever the outcome; the strict split is reported beside each.

## Known ways this can mislead, to be stated with the result
- Surveys see only debris on ice or snow, and people look harder near known events: history can mark where collapses are *seen*. Mark 2 (R holds the ice map) is the only guard available; it is partial.
- The same source failing again counts for history. The side result without "same scar" shows how much rests on that.
- Elevation data date from 2011-2015: B and R fitted on early events see their scars. H uses no elevation beyond the steep mask.
- More images in later years change rates per year, not shares.

## How the three results still to come are joined with this one (fixed now)
Tracks: `heights` (height models), `oldphotos` (old satellite photos), `failvscreep` (radar). For each, only its own frozen primary measure counts.
1. A track counts as a sign only if it passes its own frozen pass mark. A track that fails or is "not testable" gets a likelihood ratio of exactly 1. No rescue by subgroup.
2. For a passing track: likelihood ratio = (share of failed slopes flagged) / (share of its controls flagged), taking the **lower end of the 95 % interval** of the ratio (Langtang excluded from the count).
3. Tracks are joined by multiplying these ratios only for slopes that the track could measure; an unmeasurable slope keeps ratio 1 for that track (and is listed as unseen, not as quiet). Not flagged in a passing track: ratio = (share of failed not flagged) / (share of controls not flagged), upper end of its interval.
4. The watch-list rate from this note (events per 1,000 km2 a year inside the H2 list or, if mark 1 fails, on all searched ground) is multiplied by the joined ratio. That product is the only "joined" figure to be reported.
5. Independence between tracks is assumed only if, on slopes measured by two passing tracks, their flags among controls agree no more often than chance (kappa interval includes 0). Otherwise only the stronger track counts.
6. On slopes shared by two or more tracks, also report plainly how many failed slopes were flagged by 0, 1, 2, 3 tracks against controls. No other joining rule may be used in the report.
