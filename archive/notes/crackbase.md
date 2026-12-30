> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# crackbase: how often do slopes with visible cracks not fall?

Research, not a hazard assessment. Standing slopes appear by code only. 24 December 2026.

## Answer
**Drop, by the marks set beforehand.** Single vertical air photos at 25-50 cm do not give a usable watch list. The best of 14 rules, a fresh colour change, flagged 4 of 18 later failures (22 %, 95 % interval 9 to 45) and 8 of 200 standing slopes (4 %, 2 to 8). At least 60 % of failures was needed; under 40 % means drop.

**Cracks themselves:** an open crack was scored on 11 of 200 standing slopes (5.5 %, 3 to 10) and on none of 18 slopes that later failed (0 to 18 %). A sign counts only when both passes saw it; one pass alone saw a crack on one failed slope (Cengalo 2017).

The interval for the best rule reaches just above 40 %, so 18 readable failures cannot rule out "undecided". They do rule out 60 %.

## Of 1,000 steep slopes
| | Colour change | Open crack |
|---|---|---|
| Flagged | 40 (20 to 77) | 55 (31 to 96) |
| Fall within 10 years, all 1,000 | 0.07 to 0.21 | 0.07 to 0.21 |
| Flagged and fall | 0.02 to 0.05 | 0 observed |

So roughly 1 flagged slope in 850 to 2,500 would fall in ten years. A steep slope is a 400 m square averaging 34.7 degrees or more, the 10th percentile of the cases measured the same way; Switzerland has 37,808. (At 39.6 degrees: 18,094, and 1 in 410 to 1,200.) The lower rate is published (86 failures of 100,000 m3 or more in the Swiss Alps, 1700-2019; Loew and others 2020, EGU2020-7361). The higher one is our list: 28 in 35 years. This assumes that the matched standing slopes resemble steep slopes in general.

## Signs, readable tiles only
| Sign | Failed (18) | Standing (200) | Matched odds ratio (95 %) | Kappa |
|---|---|---|---|---|
| Fresh colour change | 4 | 8 | 7.2 (1.1 to no limit) | 0.73 |
| Fresh rockfall scar | 2 | 14 | 1.3 (0 to 7) | 0.74 |
| Trench or double ridge | 1 | 5 | 2.4 (0 to 19) | 1.00 |
| Open crack | 0 | 11 | 0 (0 to 4.6, exact) | 0.74 |
| Bulged foot | 0 | 0 | none | none |
| Offset along lines | 0 | 0 | none | none |

The last two were never seen; they may not show from straight above.

## Growth
Two dates could be compared on 17 failed and 36 standing slopes. Something clearly new or larger showed on 2 and 0 (p = 0.10). In the 16 and 35 also readable in both passes, a crack, trench or scar was present on 3 and 6 (p = 1.0). Two cases prove little; one was recognised.

## What was done
- **Availability:** 28 Swiss failures, 1991-2025, had a listed photo from the 10 years before. Three (1991, 1996, 2000) dropped out before any case photo was opened, because the open service could not deliver their black-and-white images. 25 remained. Cases abroad were left out to keep one photo source.
- **Controls:** ten per failure, random, matched on steepness, height, aspect, relief, position on the slope, rock class and photo year.
- **Order:** list, rule and sheet were hashed first, then 275 tiles were scored twice under new names and orders, then the key was opened (`frozen.txt`).
- **Licence:** swisstopo says its free data "may be used, distributed and made accessible", with the source named. Source: Federal Office of Topography swisstopo.

## Limits
- **One reader, an AI model, did both passes.** Agreement between passes is therefore flattering, and a trained geologist might see more. The scorer had seen the case list and recognised Brienz; without it the best rule finds 3 of 17.
- One standing slope's tile was opened as a download test before scoring.
- **Unreadable:** 7 of 25 failed and 50 of 250 standing slopes, through shadow, snow, cloud or forest. Counting them as not flagged gives 4 of 25 against 8 of 250.
- **Positions:** a later before-and-after check showed the scar clearly inside 15 of 25 tiles. Six were unclear and three had no later photo. Preonzo's tile missed the scar: our height-difference position was wrong. It was unreadable anyway. With only the clear, readable cases the best rule finds 3 of 12.
- **Steep faces** look thin from above. This tests vertical photos, not oblique photos, laser scans or field visits.
- **"Standing"** means in no list we used. Photos after 2016 have had less than ten years to be proved wrong.

## Already published?
Partly. Chigira and others (2013, doi 10.1016/j.geomorph.2013.07.020) found small scarps above all 10 landslides they studied in Japan, in 1 m laser heights, and noted elsewhere that most were too small to see easily on air photos. A short search found no blind count with matched standing slopes; one may exist. Most positions come from Metzger (2026, MSc thesis, University of Zurich).

## Next
Repeat with 0.5 m laser heights from two dates, usable in shadow and forest. Score growth, use two geologists, and add the cases abroad.
