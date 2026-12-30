# Can satellite radar identify moving slopes in the central Himalaya?

[Project overview](../../) · [Earlier experiments](../../archive/) · [Technical guide](../)

**The analysis found 195 patches of terrain worth checking. None has been independently confirmed as a moving landslide by this project.** The most closely studied case is P523 in southern Tibet. Its radar signal changes with the satellite’s viewing direction in a way that fits downhill movement. Snow and measurement effects could still explain some or all of the signal.

AI agents wrote the code, ran the analyses and drafted the interpretations. The work is open for independent review and has not been peer reviewed. **Do not use it for hazard alerts, evacuation decisions or predictions of when a slope will fail.**

[Explore the 195 candidates](../../results/population.csv) · [Follow the P523 test](../../followup/p523-forecast/) · [Reproduce the calculations](../../methods/) · [See the studies in order](../../followup/)

## What the satellites measure

A radar satellite sends a signal toward the ground and records the echo. Comparing echoes from two dates can reveal a tiny change in the apparent distance between the satellite and the surface. This technique is called **interferometric synthetic aperture radar (InSAR)**.

Imagine looking at the same moving object from two directions. From one side it may move straight toward you. From another it may move mostly across your view. Radar is sensitive to the part of that motion toward or away from the satellite. Snow can also change how long the signal takes to return, even if the rock stays still.

Here, a **candidate** is a patch of terrain that passed a set of radar checks. A patch can include disconnected areas. A **control** is nearby terrain used to estimate how much apparent movement the measurement process can produce. A control can also move, which is one reason to compare several.

## How the investigation developed

### 1. Could the August 2026 Langtang collapse be seen in earlier images?

**Why this test.** The 26 August collapse in Nepal prompted a search for earlier signs of movement. A small shift between photographs can also come from imperfect image alignment.

**What the AI did.** It compared pre-collapse satellite images and tried several ways of using surrounding terrain to correct for alignment errors.

**What it found.** The estimated east–west movement changed direction when the correction changed. These images could not establish a reliable precursor. The [Langtang measurements](../../results/langtang_terrain.csv) concern the known collapse. The regional search below examined a separate question.

### 2. Which radar signals held up across dates?

**Why this test.** If a slope moves steadily, measurements taken farther apart should generally show more accumulated movement. A recurring seasonal effect can also repeat year after year.

**What the AI did.** It examined a [Sentinel-1 radar catalog](../../results/radar_screen.csv) and compared short intervals with longer ones. It also repeated the analysis while leaving out one year at a time and checked how much the result depended on elevation.

| Screening step | Patches remaining |
| --- | ---: |
| Terrain patches in the catalog | 11,401 |
| No earlier search recorded in the catalog | 9,073 |
| Flagged by the regional search | 811 |
| Passed the check using images 72–96 days apart | 233 |
| Also passed the year and elevation checks | **195** |

**What it found.** Of the 195 candidate centers, **36 are in Nepal and 159 in southern Tibet**. This corrects an earlier description that placed all 195 in Nepal. [Candidate table](../../results/population.csv) · [Selection rules and checks](../../methods/)

A separate test showed why repetition alone is weak evidence. Among 249 eligible patches, **84 of 94** that failed the longer-interval check still appeared again after 2019. So did **118 of 155** that passed. The selection already used later observations, which favors repeated signals. These counts cannot tell us how many candidates are false alarms.

### 3. Could other satellites confirm movement?

**Why this test.** A different sensor can reveal whether a pattern survives a change in how the surface is observed.

**What the AI did.** It compared full-resolution PlanetScope images at seven candidates. In a separate study it tested ten candidates with NASA–ISRO’s NISAR radar and optical satellite measurements.

**What it found.** In the first PlanetScope comparison, radar implied a typical horizontal shift of about 11 cm. For comparison, the typical error threshold from nearby control terrain was about 80 cm. For each usable pair, the analysis used a value that covered 90% of the apparent shifts in the controls, then took the median across pairs. New dates did not resolve the direction. All seven centers were in southern Tibet. [Seven-site results](../../results/two_rounds.csv)

None of the ten candidates met the radar checks in both viewing directions. Coverage, viewing angle and noise often limited the test. **An inconclusive measurement leaves open the possibility of movement.** [Ten-site study](../../followup/ten-sites/)

### 4. Why did the investigation focus on P523?

**Why this test.** P179 and P523 showed unusually large NISAR signals. Using different pixels on different dates can create an apparent shift.

**What the AI did.** It repeated the comparison using the same pixels throughout. It then checked whether the viewing directions matched what the local slope would predict for downhill movement.

**What it found.** P179 had too few consistent pixels. At P523 the estimated change shrank but remained concentrated in a small area. Choosing a point after examining the summer data favored unusually strong signals. [Comparison of P179 and P523](../../followup/two-slopes/)

In the 2026 check, the two southbound tracks showed median apparent distance changes of **18.2 mm and 15.0 mm** over 12 days. The northbound track showed **3.7 mm**. The shape of the slope matters here. Motion straight downhill would change the distance to the satellite much less on the northbound track.

The AI used two tracks to predict the third, taking turns with each track. The downhill model predicted those readings more closely than a simple model of uniform dry-snow change. The passes occurred on different dates, and local snow depth or wetness could vary. Earlier radar and optical images did not independently confirm steady movement. [Evidence for and against movement](../../followup/p523-snow/)

## What happens next?

**Scheduled test.** The AI fixed the P523 location, 68 expected radar intervals and scoring rules before the 2027 observations. The test predicts **radar readings**. It cannot predict a landslide. The first evaluation covers January–March 2027 and needs at least four usable intervals in each of three viewing tracks. [Predictions](../../followup/p523-forecast/predictions.csv) · [Observation status](../../followup/p523-forecast/status.csv) · [Quarterly results](../../followup/p523-forecast/scores.csv)

**Proposed work.** The priorities are to measure snow at the same time as radar, check the point with independent ground surveys, and repeat the regional screen on dates and areas excluded from selection. [Development priorities and evidence needed](../../followup/#further-development)

## How to use this repository

- **Read the reports.** Download an HTML file and open it in a browser. Start with the [illustrated optical report](../../report.html), [radar report](../../radar.html) or [P523 study](../../followup/p523-forecast/findings.html).
- **Check the published numbers.** From the repository root, run `python repeatability.py` and `python verify.py` with Python 3.10 or later. Both use the included tables and the Python standard library. They check arithmetic and consistency. Independent validation requires new evidence.
- **Reuse the methods.** The [technical guide](../../methods/) covers fields, assumptions, software tests, data sources and attribution. Raw imagery, credentials and the private working environment are excluded. Some archived scripts require additional inputs and write files in place.

The [MIT license](../../LICENSE) covers the original software. Satellite data remain subject to their providers’ terms. PlanetScope imagery © Planet Labs PBC. Research supported by [Planet’s Education and Research Program](https://www.planet.com/industries/education-and-research/).
