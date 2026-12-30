# P523 in 2027. Will the radar pattern repeat?

[Project overview](../../README.md) · [2026 evidence](../p523-snow/) · [Observation status](status.csv) · [Quarterly results](scores.csv) · [Illustrated report](findings.html)

**This is a test of radar readings.** It cannot tell us whether or when a landslide will occur. The AI selected the location after examining 2026 data. New observations test whether the pattern persists when the location and predictions stay fixed.

## Where the test measures

The point is in southern Tibet at **28.700648° N, 85.061201° E**, about 90 m southeast of the original P523 center. The analysis compares a 40 m radius circle with reference terrain more than 160 m and up to 480 m outside the original patch boundary. Those distances are measured from the boundary, while the 40 m radius is measured from the point. [Map boundaries for Google Earth or GIS](P523.kml)

![Original patch with the fixed 40 m test circle on the eastern side](location.svg)

## What other sensors found

**Earlier Sentinel-1 radar.** No exact-point pair passed the initial quality checks on either track. A separate processed product gave 15 usable measurements on the descending track (row `019D`, `unw`). The median was about **+1.12 mm** against **+10.91 mm** expected if the 2026 model applied to that earlier period. The earlier products cover a coarser area. They weaken the case for a steady long-term trend but cannot rule out a recent or very localized change. [Initial checks](s1_summary.csv) · [Processed comparison](s1_processed_summary.csv)

**Sentinel-2 imagery.** The clearest 2018–2024 match suggested an uphill shift of 8.0 m in red and 9.2 m in near-infrared. Both came from the same image pair and were smaller than a 10 m pixel. Alignment errors and terrain shadows could affect both. The comparisons ending in August 2026 failed quality checks. This provides no reliable direction of movement during the radar observations. [Image pairs and controls](optical_pairs.csv)

## What the AI predicted

The AI fitted the two explanations to [2026 measurements](training.csv) on a 20 m radar grid. On 30 December 2026 it fixed the test location, models and evaluation rules. Each number below is a predicted **change in apparent radar distance over 12 days**, relative to the reference terrain.

| Track | Downhill movement model | Common dry-snow model | Typical 2026 reading |
| --- | ---: | ---: | ---: |
| 048, southbound | +18.02 mm | +13.67 mm | +17.79 mm |
| 098, northbound | +2.93 mm | +10.75 mm | +5.01 mm |
| 149, southbound | +16.04 mm | +15.57 mm | +15.92 mm |

**Track 098 separates the predictions most clearly.** The two models differ by 7.82 mm there and just 0.47 mm on 149. The last column is the median of eight earlier intervals per track. The [earlier exploratory table](../p523-snow/) used a different grid and selection of dates. [Model values](parameters.csv) · [All 68 expected intervals](predictions.csv) · [Frozen file checksums](frozen.sha256)

## How to read the results

1. Open [status.csv](status.csv). Each row covers one expected pair of observations. `pending` means the end date is ahead of the last check. `not_available` means no observation is recorded yet. Only `ok` has a usable measurement in `mm`. Other codes mean too few target or reference pixels, or insufficient agreement among radar signals. Missing measurements never count as zero.
2. The first three pairs began in 2026 and are shown for context only. The main test covers January–March 2027. April–June is secondary. July–September tests whether the result repeats. Each quarter needs at least four usable intervals per track and a completed quarter before a verdict.
3. In [scores.csv](scores.csv), lower mean absolute error (`mae`) means a closer prediction. Each track has equal weight. For `pattern_supported`, both southbound medians must exceed the northbound median and the movement model must beat both the snow and zero-change predictions. `beats_median` separately compares it with simply repeating each track’s historical median.
4. `pattern_not_supported` means the result did not meet those rules. `insufficient` means too few observations. Even a supported pattern can have a different physical cause.

The [original report](findings.html) preserves the pre-test analysis. The [observation register](monitor.html) updates with the [measurements](observations.csv) and their status. Download HTML files to view them in a browser. [Exact rules](protocol.txt) · [Scoring code](score.py) · [Reproduction instructions](../../methods/) · [Further development](../#further-development)
