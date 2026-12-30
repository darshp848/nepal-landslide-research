> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Appendix to pastplaces.md

## Surveys checked
| Survey | Area searched | Years | Smallest | How searched | Locations open? | Used |
|---|---|---|---|---|---|---|
| Saint Elias, Bessette-Kirton and Coe 2020 (data 10.5066/P97JTGDH) | 3,700 km², US side, Icy Bay to Yakutat Bay | 1984-2019 | 0.1 km² | by eye on Landsat | yes, 220 | A, B |
| Glacier Bay, Smith and others 2023 (data 10.5281/zenodo.6510034) | about 5,000 km² | 1984-2020 | 0.1 km² | 24 by eye, 45 by automatic detector | yes, 69 | A, B |
| Chugach, USGS (data 10.5066/P14MQPGO) | 4,621 km² | 1984-2024 | 0.1 km² | by eye, 252 images, plus detector | yes, 118 | A, B |
| Karakoram, Pamir and neighbours, Liu 2021 | over 600,000 km² (reported) | 1999-2018 | not stated; smallest listed 0.016 km² | by eye on Landsat | yes, 127, but points mark deposits or valley landslides | B only |
| High Mountain Asia, Zhong 2024 (data 10.5281/zenodo.14209995) | none: a list of reported events | prehistoric to 2022 | not stated | literature | yes, 60; 37 dated since 1980 | far check only |
| Alps, Metzger 2026 | thesis; an Alps-wide list since 1925 | | over 100,000 m³ | compiled | university archive not reachable from here | no |
| Alps, PERMOS | none | | | reports | browser not reachable; PERMOS says it is not complete | no |
| Alps, Fischer 2012; Greenland; New Zealand; Iceland | | | | | no complete, dated, open source list found in a short search | no |

## Data faults found
- Glacier Bay: the published file lists the coordinates of the 24 older events in the wrong order (up to 47 km off). The USGS original has them right and was used.
- Chugach: one listed headscarp lies 1.1 km from its own outline; the nearest outline point was used.

## Choices and departures
- The first freeze (08:02 UTC) was replaced at 08:04, before any fit: distances to thinning ice were infinite in some Asian tiles and are now capped at 20 km, and the background sample was thinned. Both sets of hashes are kept.
- Case and control averages had been printed as a data check before the freeze. No feature was changed because of them.
- Saint Elias publishes no outline: the hull of the events was widened to 3,700 km².
- 17 % of Saint Elias, 12 % of Glacier Bay and 22 % of Chugach collapses sit on cells under 30 degrees and count as missed, so the most any list could catch is 78 to 88 %.
- "Lower edge of permafrost" is modelled simply: the height where the 30-year mean air temperature is -2 °C. "Ice lost" is distance to ice thinning 1 m a year or more in 2000-2020.
- Shaking sits outside models (ii) and (iii). Adding it to both changed nothing.
- Regional yearly counts from Liu 2021 include debris and moraine slides.
- The tree model's interval in the frozen run redraws only the test region. The wider one (0.02 to 0.11) redraws the training regions too and was run afterwards.
- The climate mark was fixed on the logistic model before any fit. Judged on the tree model alone it would have passed: +0.049 (0.025 to 0.075).
- `after_*.csv` and `watching.csv` were made after seeing the results.

## Part C
Mean rank of the 30 days before (0.5 = usual, 1 = warmest), trend removed. Small classes are not interpreted.

| List | Under 1,000 m³ | 1,000 to 100,000 | 100,000 to 1 million | Above 1 million |
|---|---|---|---|---|
| Italian Alps | 0.37 (0.30-0.46), n 54 | 0.43 (0.34-0.52), n 23 | 0.54 (0.33-0.77), n 11 | n 1 |
| Yosemite, no permafrost | 0.44 (0.37-0.52), n 267 | 0.43 (0.30-0.59), n 12 | n 1 | none |
| Large collapses, project list | none | n 2 | n 4 | 0.59 (0.47-0.71), n 22 |

Over the two mountain lists together, larger falls followed *warmer* months (rank correlation 0.25, p = 0.007), the reverse of a fade. That comes from joining two different lists: within the Italian list alone it is 0.09 (p = 0.38). The 7- and 90-day results are in `tables/partC_by_size.csv`. The code was checked on known months: August 2003 at Mont Blanc ranks 1.0, cool August 2014 ranks 0.02, 400 random days average 0.47.

Published figures (reported, not measured here):

| Study | Falls | Finding |
|---|---|---|
| Legay 2021 | 209 falls, 2007-2015 | rock surface unusually warm up to at least 2 months before; frozen ground or close to 0 °C at every fall deeper than 6 m |
| Ravanel 2017 | over 100 m³ each | very many falls in the hot summers of 2003 and 2015, mostly small and shallow |
| Courtial-Manent 2024 | 210 falls, 1 to 15,500 m³, one wall | erosion much higher in 2016-2022 than 2006-2014, "probably" linked to heat waves; no day-by-day test |
| Jacquemart 2024 | review of 103 studies | more rockfall at height with warmth; no measurable climate effect found for large rock avalanches |

Norway: hazard score present for 112 of 125 main sites; yearly chance of failure 1 in 100 for 2 sites, 1 in 1,000 for 11, 1 in 5,000 for 29, 1 in 10,000 for 59, not given for 24. Risk: 13 high. Red alerts were raised at Veslemannen 16 times; 15 passed without a collapse (Kristensen and others 2021).

## DOI checks
Each of these leads to the named paper: 10.3389/feart.2020.00293, 10.1016/j.geomorph.2023.108591, 10.1007/s10346-024-02421-7, 10.1038/s41598-021-81212-9, 10.5167/uzh-435616 (a University of Zurich thesis), 10.5194/nhess-12-241-2012, 10.1002/ppp.2110, 10.1016/j.earscirev.2024.104886, 10.1088/1748-9326/ad281d, 10.1016/j.scitotenv.2017.07.055, 10.25560/136420.

## Has this been done?
Related work studies which conditions go with rock avalanches (Fischer 2012; Zhong 2024) or counts them (the three Alaskan surveys). A short search found none that trains with slopes that stayed up and tests on a surveyed region left out. That is not proof that none exists.

## Other sources
Copernicus 30 m elevation; RGI 6.2; Hugonnet 2021 glacier change (OGGM copy); CHELSA 2.1; Berkeley Earth; ERA5 (Open-Meteo); NASA POWER; USGS earthquakes and Landsat catalogue; GLiM rock types; Paranunzio 2019 (PANGAEA 903761); Stock 2013 (USGS DS 746); NVE map service for Norway; Carbon Brief question-and-answer page on the 2026 floods.

## Run order
s1 grids, s2 climate, s2b scene counts, s3 cases (called by s3c), s3b Asian check, s3c freeze, s7 places, s8 times, s6 size, s9 after the fact, s10 figures. Paths at the top of each script point to the sandbox; raw downloads are not in the zip.
