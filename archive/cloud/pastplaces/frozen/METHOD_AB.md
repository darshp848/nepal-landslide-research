> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# pastplaces: method for Parts A and B, fixed before any model was fitted

Known when this was written: case and control averages of each feature had been printed as a data check, and yearly image counts had been seen. No model, AUC, capture figure or count-temperature relation had been computed.

## Surveys used
- **STE** Saint Elias, USGS release 10.5066/P97JTGDH: 220 events, 1984-2019, 3,700 km2, 0.1 km2 and larger, eyes on Landsat images.
- **GLBA** Glacier Bay, Zenodo 10.5281/zenodo.6510034: 69 events, 1984-2020, 0.1 km2 and larger, by eye (24 events) plus an automatic detector of fresh debris on ice (45 more). The published file lists the coordinates of the 24 older events in the wrong order; the USGS original gives the right ones.
- **CHU** Chugach, USGS release 10.5066/P14MQPGO: 118 events, 1984-2024, 4,621 km2, 0.1 km2 and larger, by eye plus the detector.
- **HMA (far check, outside the pass marks)**: rock and rock-ice collapses dated 1980 or later in the catalogue of Zhong and others (Zenodo 10.5281/zenodo.14209995). A list of reported events, not a survey. 37 cases; searched ground is a random draw from 120 of the 267 one-degree tiles with at least 5 km2 of ice; climate features are those of 2010 for cases and controls alike.
- **Left out of Part A:** Liu 2021 (127 landslides, open). Its points mark deposits or valley landslides: median slope 18 degrees and median distance to mapped ice 7.5 km for the "rock" class. Its yearly counts are used in Part B.

## Ground, cases, controls
- 90 m equal-area cells from the Copernicus 30 m elevation model. Steep = mean 30 m slope of 30 degrees or more.
- The surveys can only see debris that lands on snow or ice. Searched ground is therefore steep cells within 1 km of mapped ice (RGI 6.2). Main test uses this; a second run uses all steep ground in the surveyed outline.
- STE outline is not published: hull of the mapped events widened to 3,700 km2.
- Case point: centre of the part of the mapped outline within 300 m of the headscarp point (the headscarp point itself sits on the crest and would give the answer away). Case year: year of the first image that shows it.
- Controls: 50 per case, random searched ground more than 1 km from any case, each given the year of its case. Seed 20261224.
- A case on a cell under 30 degrees stays in the count and is scored as missed by any watch list.

## Features
- Model (i): slope, height. Model (ii): plus slope within 250 m, relief within 1 km, height above surroundings within 1 km, curvature, north and east facing, rock class (GLiM). Model (iii): plus height above the modelled lower permafrost edge, 30-year warming rate, thaw days a year, rain on thawed ground, thinning of the nearest glacier 2000-2010, distance to ice thinning 1 m a year or more (2000-2020, capped at 20 km), distance to ice, share of ice within 250 m.
- Height enters as a z-score within the region's own searched ground (needs no knowledge of collapses). Everything else is in physical units.
- Permafrost edge: height where the mean air temperature of the 30 years before the event is -2 C. Temperatures: CHELSA 1981-2010 monthly normals, 0.6 C per 100 m to the cell, shifted by the Berkeley Earth anomaly of the 30 years before.
- Shaking: strongest estimated ground acceleration of the 20 years before (USGS list, M5+, Sadigh 1997 rock formula). It is neither terrain nor climate, so it is added to (ii) and (iii) alike in a side test.
- **Not strictly knowable beforehand:** the elevation model dates from 2011-2015, the glacier thinning from 2000-2020. The strict test therefore uses only cases and controls from 2015 on, and drops the 2000-2020 thinning map.

## Models and split
- Logistic regression (C = 1, standardised) and a random forest (500 trees, at least 20 per leaf). Each training region weighs the same; cases weigh the same as controls. No tuning.
- Train on two surveyed regions, test on the third, three times. Far check: train on all three, test on HMA.
- Scores on the unseen region: AUC; share of collapses inside the top 1 % and 5 % of searched steep ground on one map made for the median event year; watched km2, and watched km2 lying in 1 km squares without a caught collapse.

## Pass marks (from TASK.md, unchanged) and how they are read
- Useful: logistic model (iii), top 5 % holds at least 30 % of collapses in each of the three unseen regions. All other models are shown too.
- Climate helps: mean over the three unseen regions of AUC(iii) - AUC(ii), logistic, at least 0.03 with the 95 % interval above zero. Interval from 500 redraws of 10 km blocks in the training and the test regions, refitting each time. Forest: 2,000 redraws of the test region only.
- Climate in time: see below.

## Side tests, all reported
all steep ground; strict (2015 on); shaking added; repeats within 500 m counted once; far check.

## Part B
- Yearly counts by first visible year: STE 1984-2019, GLBA 1984-2020, CHU 1984-2024, HMA = all 127 Liu landslides 1999-2018.
- Images: the authors' own yearly list for STE and CHU; Landsat scenes from May to September with land cloud of 50 % or less (USGS catalogue) for GLBA and HMA, and as a second choice for all. Years with no usable image are dropped.
- Temperature: June-August mean at the region centre, ERA5 daily means. Windows: same year, and the mean of the 1, 3 and 5 years before.
- Poisson count model with log(images). Score statistic for temperature after removing log(images) from it; p from 20,000 shuffles of the temperature residuals in 5-year blocks with a random start (two-sided). Run again with calendar year also removed.
- Pass mark: p < 0.01 for the 3-year mean, after the image correction, in at least two regions. Whether it survives removing the trend is reported beside it.
- Rise over time: rate per decade with and without log(images); size of rise found in 80 % of simulated records at p < 0.05, given each region's length, images and scatter.
- Checks: middle of the date window instead of first visible year; second image count.
