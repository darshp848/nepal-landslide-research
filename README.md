# Could satellite or ground sensors have warned of the Langtang collapse?

**This project did not demonstrate a reliable warning for the 26 August 2026 collapse in Nepal.** Some satellite images showed a change when the analysis focused on the known failure site. Searching an entire mountain range before knowing where to look was much harder. The regional radar method could not measure either Langtang or the later Chamar failure site.

That result led to three questions. How can we find moving slopes? Which speed-ups end in failure? If advance warning fails, how quickly can instruments recognize a collapse already in progress?

AI agents wrote the software, analyzed the data, reviewed each other’s work and drafted the reports. The results have not been independently validated or peer reviewed. **This is a research archive. Do not use it for hazard alerts, evacuation decisions or operational monitoring.**

## Start here

| What you want to understand | Where to start |
| --- | --- |
| How each hypothesis was tested, which ideas failed and why | [Research guide](archive/) · [December 24 report, edited for release](archive/notes/REPORT_V2.md) |
| What was measured at Langtang | [Radar evidence](archive/notes/nisar.md) · [Sentinel-1](archive/notes/s1slc.md) · [Optical checks](results/langtang_terrain.csv) |
| Where the 195 unconfirmed signals are | [Locations and study membership](archive/candidates.csv) · [Patch boundaries and comparison areas](archive/cloud/patches/patches.csv) |
| Whether rapid movement predicts failure | [Speed-up register](archive/data/results/episodes/) · [Forecast tests](archive/data/results/sixfold/) · [Merged event database](archive/prototypes/collapsedb/) |
| What the sensors and cameras actually did | [Eight research prototypes](archive/prototypes/) · [Electronics and KiCad files](archive/prototypes/board/) · [Seismic results](archive/notes/netalarm.md) |
| Why the project is still following P523 in southern Tibet | [Snow versus movement](followup/p523-snow/) · [2027 radar test](followup/p523-forecast/) |
| How to check or extend the analysis | [47 experiment folders](archive/cloud/) · [Technical guide](methods/) · [Coverage and exclusions](archive/coverage.md) · [File inventory](archive/inventory.csv) |

## The main findings

### 1. A signal at a known site is easier to spot than an impending collapse

The AI tested whether a search could have found the source without being told where it was. One NISAR rule flagged the scar in just one of 24 earlier image pairs. Only seven of those pairs were public before the collapse. The rule also flagged many other places. A separate Sentinel-1 search missed the source in 14 pairs. Later, looking directly at the scar revealed apparent movement of roughly half a meter in targeted radar analyses. Changing the image alignment correction reversed the estimated east–west direction in optical images.

The known-site results deserve study. They do not establish that the search could have issued a useful warning. [Test designs and corrections](archive/)

### 2. Regional screening found 195 candidates with an important blind spot

Radar compares satellite echoes on different dates to estimate a change in apparent distance. Downslope movement, changes in snow and errors in the measurement can all affect the result. The search started with 11,401 terrain units, including 9,073 with no earlier search recorded. It flagged 811. Of those, 233 passed the check using images 72–96 days apart, and 195 survived additional checks. Their centers fall in Nepal (36) and southern Tibet (159).

The search could not measure 3,379 of the 9,073 units reliably. Training a model to treat these places as stable would erase a major source of uncertainty. A machine-learning model improved recovery of simulated motion but showed no clear improvement on previously mapped real movers. [Regional results](archive/data/results/fillcat/) · [Machine learning test](archive/notes/mlscan.md)

### 3. Many slopes sped up and then slowed again

The AI collected histories of 122 slopes and glaciers to see how often similar changes ended differently. Among 76 exceptional speed-ups, 46 slowed down, six ended in major falls, three ended in partial falls, two were still fast when observation stopped and 19 had unclear outcomes. This selected collection cannot establish a collapse probability.

A rule based on reaching six times the usual speed gave at least a week of warning in 9 of 17 tested collapses. Two had been explored earlier. Excluding them leaves 7 of 15. Across eight comparison landslides the average was 3.94 false starts per slope-year. The analysis rejected the rule as a stand-alone warning method. [Case records](archive/data/results/sixfold/cases.csv) · [Results and definitions](archive/data/results/sixfold/sixfold.md)

### 4. Recognizing a collapse after it starts is a separate problem

In a different set of 17 events, a network of seismic stations detected six within five minutes. Only three were detected within one minute by the catalog timestamps. Tests also found false alarms, outages and delays. A model that assumes an immediate alert cannot establish how many people would have received one in time. The [prototype guide](archive/prototypes/) distinguishes simulated sensor behavior, recorded data, software tests and hardware that was never built. [Event-by-event timing](archive/cloud/netalarm/netalarm_cases.csv)

### 5. P523 is an unresolved follow-up in southern Tibet

Full-resolution PlanetScope comparisons at seven sites could not separate the expected movement from image errors. A separate ten-site study failed to confirm any candidate in both radar viewing directions. Two sites, P179 and P523, showed unusually large signals. When the same pixels were required on every date, P179 had too little coverage. P523 retained a concentrated signal.

At a point selected after examining summer data, two southbound tracks showed typical apparent distance changes of 18.2 and 15.0 mm over 12 days. The northbound track showed 3.7 mm. Movement along the local slope would produce a similar contrast. A simple dry-snow model fit less well, but the views were on different dates and snow can vary. Independent observations have not established ground movement. [Follow the evidence in order](followup/) · [Read the detailed regional explanation](methods/regional/)

## Further development

**Scheduled.** The [P523 test](followup/p523-forecast/) fixes the location, 68 planned radar intervals and scoring rules before the 2027 observations. It predicts radar readings. It cannot predict a landslide. The first quarterly test needs at least four usable intervals on each track. [Observation status](followup/p523-forecast/status.csv) · [Quarterly scores](followup/p523-forecast/scores.csv)

**Proposed.** The following work still requires new data or independent evaluation.

1. Measure the [P523 test area](followup/p523-forecast/P523.kml) and nearby controls with repeat ground surveys and simultaneous snow observations.
2. Test the regional search on surveyed moving and stable sites. Reserve entire basins and future dates before selecting the model. Report how much terrain the method cannot measure.
3. Expand the speed-up register with quiet years and non-failing episodes. Replay forecasts using only information available on each date.
4. Test the detection and communication components against independent event recordings and hardware measurements. Record misses, outages, delays and false alarms together.

[Detailed validation priorities](followup/#further-development) · [Important corrections to the early interpretation](archive/notes/codex_16_final.md)

## Check the results

With Python 3.10 or later, run these commands from the repository root. No satellite account or extra packages are required.

```sh
python archive/verify_archive.py
python repeatability.py
python verify.py
```

These commands check the published tables. They cannot verify the physical cause of a signal. Download HTML reports and open them in a browser. The [technical guide](methods/) explains the remaining tests and data requirements. Raw imagery, credentials, private communication and some inputs are excluded. Historical scripts may write files immediately or require an earlier environment.

Original software is available under the [MIT license](LICENSE). Third-party material retains its [source-specific terms](archive/coverage.md). PlanetScope imagery © Planet Labs PBC. Research supported by [Planet’s Education and Research Program](https://www.planet.com/industries/education-and-research/).
