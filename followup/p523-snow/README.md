# P523 in 2026. Could snow explain the signal?

[Project overview](../../README.md) · [Whole-slope comparison](../two-slopes/) · [Illustrated report](findings.html) · [2027 test](../p523-forecast/)

**Result.** A small area in southern Tibet showed a repeatable difference between radar viewing directions. Downhill movement explains that difference better than a simple model of uniform dry-snow change. The available measurements cannot establish that the rock moved.

## Why this test

Radar measures changes in the apparent distance from a satellite to the surface. Movement along this particular slope would appear larger on two southbound tracks than on the northbound track because each sees the slope from a different angle. A change in snow can also delay a radar echo. The AI compared the patterns that these two explanations predict.

## What the AI did

The AI used six summer image pairs to pick a point near the eastern edge of P523. It excluded those pairs from the comparison below. It then compared the point with surrounding terrain on other 12-day intervals between 29 June and 17 December 2026. The point was chosen because its signal was strong, so the remaining observations provide a consistency check, with some shared dates.

![Location of the 40 m test circle within the larger P523 patch](../p523-forecast/location.svg)

The [fixed point](../p523-forecast/P523.kml) is at **28.700648° N, 85.061201° E**, about 5,010 m above sea level. The small circle is used for the fine-grid check and the 2027 test. The table below uses the earlier 80 m grid. Track 149’s nearest grid center is about 42 m from the point.

## What it found

| NISAR track | Satellite direction | Usable 12-day pairs | Median apparent distance change |
| --- | --- | ---: | ---: |
| 048 | Southbound, descending | 7 of 8 | +18.21 mm |
| 098 | Northbound, ascending | 8 of 8 | +3.73 mm |
| 149 | Southbound, descending | 8 of 8 | +15.02 mm |

A positive number means the target appeared farther from the satellite relative to the surrounding terrain. **These values are observations along three lines of sight.** They cannot be added together or interpreted directly as a downhill speed. [Source rows labeled `common12`](hot_stats.csv) · [Individual measurements](hot_check.csv)

To test each explanation, the AI fitted its size using two tracks and predicted the third, taking turns leaving each track out. The typical error (root mean square across three predictions) was **1.11 mm** for motion along the local terrain grid and **6.58 mm** for a common dry-snow change using the local viewing angles. The relevant rows are `hot` / `grid` in [motion models](hot_models.csv) and `grid` in [snow models](local_snow.csv). Different estimates of the local slope give different errors. Three tracks are too few to establish a cause.

## Why the cause remains open

- **Snow can vary.** The model assumes a common change in dry snow between the target and reference area. Different wetness, melt or snowfall on different dates could produce other patterns. [Optical snow estimates](hls.csv)
- **The views were staggered.** The satellite observed the tracks on different days. Several comparisons share dates, so they cannot be counted as independent trials.
- **The same radar data went through two processing methods.** The [finer 20 m measurements](wrapped.csv) help check processing errors. They reuse the same satellite observations.
- **Other sensors did not confirm movement.** Earlier radar and optical images provide limited evidence at the exact point and time. See the [independent checks](../p523-forecast/#what-other-sensors-found).

## What to check next

Test new dates at the fixed location, including independently verified snow-free intervals. Simultaneous measurements of snow and surveyed ground positions would help separate radar delay from actual movement. [Development priorities](../#further-development) · [Analysis code](point_models.py) · [2027 scoring rules](../p523-forecast/protocol.txt)
