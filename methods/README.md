# Reproducing the Himalayan slope analysis

[Project overview](../README.md) · [Follow-up studies](../followup/) · [P523 scoring guide](../followup/p523-forecast/)

The public checks recalculate summaries from the included measurements. They cannot establish whether a slope moved. Repeating the original measurements requires access to the source imagery and separate processing. AI agents created the code and interpretation. The results await independent review.

## Choose a starting point

Run each section from the repository root in a fresh copy. Some scripts regenerate output files. The two regional checks use Python 3.10 or later. The P523 checks use Python 3.11 or later.

| Question | First file | How to read it |
| --- | --- | --- |
| Which patches passed the radar screen? | [Regional screen](../results/radar_screen.csv) | Keep rows with a nonblank `site` for the 195 candidates. `center_in_nepal` classifies the center only. A missing site ID does not establish stable terrain. |
| What did the original model predict? | [Candidate table](../results/population.csv) | Join on `site`. `cm_yr` is an estimated downhill rate in centimeters per year, conditional on the assumed direction. `selected` marks the seven-site PlanetScope study. |
| Did the optical estimates agree? | [Two rounds](../results/two_rounds.csv) | Compare estimates with control errors on the same dates. Blank means unavailable. The sign of a small estimate alone is weak evidence. |
| Which P523 results are observations? | [2026 training data](../followup/p523-forecast/training.csv) and [2027 register](../followup/p523-forecast/status.csv) | In the register, `mm` is observed only when `status` is `ok`. The other model columns are predictions. |

**Units matter.** Regional rates assume motion along a slope. Optical shifts measure horizontal movement. The P523 radar tests use changes in apparent distance along the satellite viewing direction. Comparisons require the same dates, spatial area and direction. A 12-day radar change cannot be read directly as an annual downhill speed.

## Check the radar results in one command

From the repository root, use Python 3.10 or later. No account, satellite imagery or external packages are needed to check the table.

```sh
python repeatability.py
```

The [radar methods and data dictionary](../radar.html) describe the [11,401-row export](../results/radar_screen.csv). Download the HTML file to read it offline. The script reproduces the counts, compares screening rules and checks sensitivity to removing geographic blocks. The original [pair analysis](../research/insar/pairtest/pt_analyse.py) used local radar stacks that are not included here.

**Does a repeat signal establish real movement?** The repeat check and the longer-interval check often disagree. Among 811 units flagged by the regional search, 500 have a recorded repeat result and a decisive pair test. The table shows how often a signal flagged through 2019 appeared again from 2020 onward. A radar pair consists of two images of the same place. The interval is the time between them. For the original eligibility rule, the patch must be classified as ice-free, meet both periods’ quality and limit checks and have an early flag. A failure of the pair test means the estimate over longer intervals fell well below the expectation from short pairs and synthetic controls. It does not establish that the slope was stationary.

| Comparison | Failed pair test | Passed pair test |
| --- | ---: | ---: |
| Recorded repeat, both interval classes | 139/151 (92.1%) | 294/349 (84.2%) |
| Original repeat eligibility, both classes | 111/122 (91.0%) | 218/261 (83.5%) |
| Original eligibility, 36–60 days | 27/28 (96.4%) | 100/106 (94.3%) |
| Original eligibility, 72–96 days | 84/94 (89.4%) | 118/155 (76.1%) |

For the 72–96 day subset, the gap was 13.2 percentage points using unrounded rates. It ranged from 11.3 to 15.1 points when dropping each geographic block in turn. **Selection matters.** Among all 557 eligible early flags, 426 of 506 retained by the all-years screen repeated, versus 5 of 51 outside that screen. The all-years selection uses later observations. These retrospective comparisons cannot estimate an independent false-positive rate. The 249 patches in the 72–96 day row include both passes and failures. They answer a different question from the 195-candidate selection.

The **195 candidates** come from a different selection. Of 811 flags, 233 passed on 72–96 day pairs. Of these, 195 survived the archived leave-one-year-out and elevation-related sensitivity checks. This table exposes their stored membership, without recomputing the original radar measurements. Researchers can use the code to design tests with non-overlapping dates, geographic holdouts and independent ground measurements. Methods context includes [Zheng et al. on phase closure](https://doi.org/10.1109/TGRS.2022.3167648) and [Bekaert et al. on landslide detection in Nepal](https://doi.org/10.1016/j.rse.2020.111983).

## Can optical imagery resolve the projected displacement?

**The seven-site comparison was inconclusive.** At three sites both initial optical estimates pointed downhill. Each of those sites had only one usable measurement on the new dates, and each pointed uphill. Nearby reference areas showed apparent shifts larger than the expected displacement in every usable comparison. These measurements cannot establish the direction of movement or rule out creep.

| Full-resolution PlanetScope comparison | Initial dates | New dates |
| --- | ---: | ---: |
| Usable multi-year pairs | 6 of 14 | 4 of 14 |
| Sites with two usable pairs | 3 of 7 | 0 of 7 |
| Median projected horizontal displacement | 10.73 cm | 5.72 cm |
| Median 90th percentile of reference-group residuals | 80.25 cm | 156.00 cm |

Medians use usable pairs only. The reference statistic is a local measure of apparent movement, with overlapping groups. It is not a confidence interval.

A separate retrospective analysis of the **26 August 2026 Tsangbu Ri collapse** in Langtang found that the sign of the pre-event eastward component changed with the reference model. Neither analysis establishes an early warning capability. Do not use these results for operational hazard decisions.

[Read the illustrated HTML report offline](../report.html) by downloading the file and opening it in a browser. See the [seven-site table](../results/two_rounds.csv), [comparison protocol](../results/protocol.json) and [Langtang reference sensitivity](../results/langtang_terrain.csv).

## Check the optical summary

Run from the repository root with Python 3.10 or later. The optical check uses only the standard library and the published tables.

```sh
python verify.py
```

It checks the 195-candidate population, recomputes horizontal projections from radar rates, dates and slope, checks date separation across rounds and reproduces the pair counts and reference sensitivity. It does not reprocess satellite imagery.

## Verify the P523 release offline

Use Python 3.11 or later. Run these commands from the repository root in a working copy. The tests require no NASA account or additional packages.

```sh
cd followup/p523-forecast
python test_score.py
python test_monitor.py
python compare.py
python fallback.py
python monitor.py
```

The final command updates the local status, scores and HTML files. It recreates the observation register using the current UTC date. Before each quarter closes, its figures are provisional. A missing or rejected pair never counts as zero. The forecast report is the original study snapshot. The register tracks observations separately.

For independent replication using a downloaded NASA product, use a separate checkout and run `python ingest.py PATH_TO_GUNW.h5` in the forecast folder with h5py, NumPy, pyproj and Shapely 2.1 or later. Use the original filename and verify the publication order under the protocol before selecting a product. This reads the area around the point and records only summary values. Use a copy whose ledger does not already contain the interval. The project-specific fetch and replay options use additional local readers and data outside this repository.

### Recalculate the exploratory 2026 viewing-angle comparison

Start from the repository root in a separate working copy. These commands use the published tables and standard library. They regenerate several local files.

```sh
cd followup/p523-snow
python verify.py
python paired.py
python point_models.py
python scale.py
```

Compare the `common12` rows in [hot_stats.csv](../followup/p523-snow/hot_stats.csv) with the [study notes](../followup/p523-snow/). The motion and snow comparisons fit the size of each effect using two viewing tracks and predict the remaining track. They repeat the procedure for all three tracks. The column `heldout_rms` is the square root of the average squared prediction error in millimeters. Lower values mean the model more closely reproduced these three track medians. The choice of location and terrain model was exploratory.

## Test the optical matcher

In a fresh virtual environment run

```sh
python -m pip install -r requirements.txt
python smoke_test.py
```

The test moves a synthetic 300 m square 12 cm east and 9 cm north and checks both components within 3.5 cm. It runs in a temporary directory. This exercises the sign convention and subpixel estimator under ideal conditions. Real image errors can be much larger.

To test your own imagery, run `python /path/to/optical/seven_match.py sample` in a scratch directory containing `sample.npz`. It writes CSV files in that directory. Supply four co-registered, north-up, 3 m scenes on the same projected grid, ordered early A, late A, early B, late B. Leave at least 438 m of background around the patch.

| Array | Contract |
| --- | --- |
| `patch` | Boolean target mask of shape (height, width) |
| `red`, `nir` | Surface reflectance scaled by 10,000, each of shape (4, height, width) |
| `flags` | Unsigned bytes in the same shape as red. Bit 0 means clear and valid, bit 1 bright, bit 2 snow, bit 3 valid. The screened mask tests `(flags & 11) == 9`. |

See [input preparation](../research/planet/seven_pack.py) for the exact mask logic. Use only locally authorized data.

## Repository guide

* [optical](../optical/) contains the matcher, injection test, reference controls, common-window analysis and terrain checks.
* [results](../results/) contains derived statistics. The two site-check tables distinguish multi-year comparisons (`first`, `repeat`) from within-year controls (`base`, `later`). Blank measurements are unavailable. Positive along-slope shifts point downhill. Columns with `_cm` use centimeters. Langtang east and north offsets use meters.
* [research/insar](../research/insar/) contains the regional radar screen, temporal baseline comparisons and sensitivity checks. [research/planet](../research/planet/) contains site selection, data preparation and optical–radar comparison code.
* [research](../research/) also preserves exploratory Sentinel-1, NISAR, optical, seismic, runout and forecasting studies. These are historical research scripts. Some execute on import, read trusted local pickles or write outputs in place. Inspect them in an isolated workspace before use. They depend on study-specific inputs, helpers, paths and additional libraries outside the small matcher environment. The two table checks and the synthetic matcher test can run without the archived research environment.

## Data and attribution

This release omits imagery, image chips, masks, scene orders, account files and the original working directory. Reproducing the measurements from pixels requires separate data access and reconstruction of the study inputs.

PlanetScope imagery © Planet Labs PBC 2017, 2019, 2020, 2023, 2024 and 2026. Research supported by [Planet’s Education and Research Program](https://www.planet.com/industries/education-and-research/).

[LiCSAR](https://comet.nerc.ac.uk/earthquakes/COMET_EIDP.html) contains modified Copernicus Sentinel data (2015–2026) analysed by the Centre for the Observation and Modelling of Earthquakes, Volcanoes and Tectonics (COMET). See [Lazecký et al. (2020)](https://doi.org/10.3390/rs12152430). Terrain context uses the [Copernicus DEM](https://registry.opendata.aws/copernicus-dem/).

Patch-center classifications were checked against [geoBoundaries, Open Data Nepal, 2019, CC BY 4.0](https://www.geoboundaries.org/api/current/gbOpen/NPL/ADM0/) and [GADM 4.1](https://gadm.org/download_country.html). The boundary files are excluded.

The follow-up studies include derived measurements from NASA–ISRO NISAR, NASA Harmonized Landsat Sentinel-2, Copernicus Sentinel-2 and COMET LiCSAR. NASA granule identifiers and scene references are included where available. The reports describe the masks, limits and product versions.

The [MIT license](../LICENSE) applies to the original software. Third-party data and imagery remain subject to their providers’ terms.
