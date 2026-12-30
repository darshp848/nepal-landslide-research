> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# icefoot: choices, departures, sources

## Read first in the outline guide and paper [R]
- Outline "y" = pictures of 20 July - 20 September of y-1 and y (guide 1.3.2, 2.2).
- Predictors come from the LandTrendr series, which fits straight pieces to all 18 two-year composites (1985-2020) and adjusts the values to them (guide 2.3; paper 2.1). **Later years enter earlier outlines.** The paper does not say how strongly, and this could not be measured directly.
- Heights are from 2014-2017 and serve all years. The network was trained on outlines and pictures of about 2008-2010 and older inventories.
- No outlines for Canada; ground there is missing, not ice-free.

## How the date rule was applied
Fixed before the run (`frozen/RULES.md`): only collapses after 20 September 2020, the end of the whole picture series, meet it. The label-year run is reported beside it and could not raise the verdict.

## Choices where TASK.md left room
- "Smooth to 500 m": moving mean over a circle 500 m wide, on Copernicus 30 m heights.
- Primary measure divides by all cells of the foot zone, not only those that had ice. The other version gives the same rank (0.58).
- "Half of the ground within 1.5 km downslope": the half circle on the downhill side, no higher than the foot.
- "Smallest retreat": larger of a one-pixel edge shift (3.8 %) and the 95th percentile of apparent ice growth at like slopes (7.3 %).
- Repeats: counted against kept cases, going through time, so a slope's first measurable collapse from 1996 on is used.
- Like slopes widened where needed: 19 cases found theirs at the first limits, 10 needed four times those limits. On average they match (`tables/balance.csv`); facing is the loosest, 42 degrees apart on average.
- 13 cases had fewer than 30 like slopes and were left out. Two more were measured, but kept only 18 and 9 like slopes with enough ice below the foot, under the 20 needed.
- Test B: cases whose own cell is under 30 degrees (17) count as missed by both lists.
- Check by eye: five fixed points per zone, read before the key, outlines or results were looked at. Result files already existed on disk by then, unopened. Eight of the older pictures were unreadable through cloud or haze; they only affect the "before" readings.

## Departures and slips
- A first trial of the code on made-up end outlines opened real middle outlines for the "against itself" windows. Its files were deleted unread. Cases and rules had been drawn before.
- The shuttle map used (SRTMGL1 version 3) has its gaps filled from other sources, partly undated, so "surely older" is slightly generous for the events of 2000-2014 south of 60 degrees.
- The decoys' interval in the first output was meaningless (no blocks given to them) and was removed; only their average was a mark. Of the 200 decoys, 190 could be ranked: 9 had ice on under half of the ground below the foot, and 1 kept only 10 like slopes, under the 20 needed.
- `s7_report.py`, the profile around the collapse, the comparison of limits and the figures came after the results. They decide nothing.

## Side table
Hillsides are the left, right and head parts of each stream link's drainage area (after Carrara 1991), cut on 90 m heights. The starting area of a valley line, 2.0 km2, was picked so that the middle hillside holding steep ground is near 2 km2 (2.1). Ties at the edge of the 5 % share the room left. Random pieces: 200 draws. This is not the `r.slopeunits` program of Alvioli 2016.

## Files
`code/` s1 to s7 in order, h1 = side table, `freeze.sh`, `dl_outlines.sh`. Paths point to this machine's folders and need changing elsewhere. `frozen/` rules, cases, like slopes, decoys, key, `frozen.txt`. `tables/` `case_table.csv` (all 444 rows with a reason), `testA.csv`, `testA_cases.csv`, `testB.csv`, `summary.json`, eye readings, `side_hillsides.csv`.

## Sources, DOI checked against title
- 10.7265/8esq-w553 Glacier Covered Area for the State of Alaska, 1985-2020 (guide read)
- 10.3390/rs14184582 Changes over the Last 35 Years in Alaska's Glaciated Landscape (Roberts-Pierel 2022; read in part)
- 10.5194/nhess-25-2045-2025 Landslide activation during deglaciation in a fjord-dominated landscape (Walden 2025; abstract)
- 10.5194/nhess-12-241-2012 On the influence of topographic, geological and cryospheric factors on rock avalanches and rockfalls in high-mountain areas (Fischer 2012; 56 Alpine sites; read in part)
- 10.1002/esp.3290160505 GIS techniques and statistical models in evaluating landslide hazard (Carrara 1991; title only)
- 10.5194/gmd-9-3975-2016 Automatic delineation of geomorphological slope units with r.slopeunits v1.0 (Alvioli 2016; title only)
- 10.5066/P97JTGDH, 10.5281/zenodo.6510034, 10.5066/P14MQPGO: the three collapse surveys
- Pictures: Landsat Collection 2 through Microsoft Planetary Computer, no login. Heights: Copernicus GLO-30, SRTMGL1. Earthquakes: USGS. Border: US Census 2020.

"No earlier matched test" rests on two web searches only.
