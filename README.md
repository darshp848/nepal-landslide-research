# Radar and optical slope screening in the central Himalaya

**AI-generated research materials for reuse.** AI agents wrote the analysis code, performed the calculations and drafted the interpretations and documentation. The results have not been independently verified. This is exploratory open-source work. No peer review, validated landslide inventory or operational warning capability is claimed.

The project started with the 2026 Langtang collapse in Nepal. A separate Sentinel-1 analysis spans the Nepal–China border. **Geographic correction** — of 195 candidate patch centers, 36 fall in Nepal and 159 in southern Tibet, including all seven selected for optical comparisons. The earlier description of the regional sample as entirely in Nepal was incorrect. A terrain unit can contain multiple disconnected features. The 195 are unconfirmed radar signals.

## P523 monitoring and follow-up studies

[Download the 2027 observation register](followup/p523-forecast/monitor.html) or inspect the [current status table](followup/p523-forecast/status.csv), [quarterly scores](followup/p523-forecast/scores.csv) and [observations](followup/p523-forecast/observations.csv) directly on GitHub. Download HTML reports to view them offline.

**P523 remains unconfirmed.** One small area in southern Tibet showed a direction-dependent radar pattern in 2026. Earlier Sentinel-1 and optical checks did not confirm persistent downslope movement. These 68 forecasts predict relative radar range changes through September 2027. They cannot predict a landslide or its timing.

| Study | Report | Supporting material |
| --- | --- | --- |
| Ten candidate slopes and cross-region checks | [Ten-site findings](followup/ten-sites/findings.html) | [Computed tables and sources](followup/ten-sites/evidence/) |
| Comparing P179 and P523 | [Optical and radar checks](followup/two-slopes/findings.html) | [Derived measurements and code](followup/two-slopes/) |
| P523 snow and terrain effects | [Fixed point and surrounding slope](followup/p523-snow/findings.html) | [Sensitivity tests](followup/p523-snow/) |
| P523 independent checks and 2027 predictions | [Forecast and validation report](followup/p523-forecast/findings.html) | [Coordinates and test area](followup/p523-forecast/P523.kml) · [Predictions](followup/p523-forecast/predictions.csv) · [Frozen rules](followup/p523-forecast/protocol.txt) |

The [checksums](followup/p523-forecast/frozen.sha256) preserve the December 30, 2026 inputs and predictions. The first three pairs started in 2026 and are descriptive. The primary January–March test requires four usable intervals per track. April–June is secondary and July–September is the replication period. Near-daily catalog checks on the project computer depend on its availability, NASA access and product releases. The register changes only when the results or their status change.

### Verify the P523 release offline

Use Python 3.11 or later. Run these commands from the repository root in a working copy. The tests require no NASA account or additional packages.

```sh
cd followup/p523-forecast
python test_score.py
python test_monitor.py
python compare.py
python fallback.py
python monitor.py
```

The final command recreates the observation register using the current UTC date. Before each quarter closes, its figures are provisional. A missing or rejected pair never counts as zero. The forecast report is the original study snapshot. The register tracks observations separately.

For independent replication using a downloaded NASA product, use a separate checkout and run `python ingest.py PATH_TO_GUNW.h5` in the forecast folder with h5py, NumPy, pyproj and Shapely 2.1 or later. Use the original filename and verify the publication order under the protocol before selecting a product. This reads the area around the point and records only summary values. The project-specific fetch and replay options use additional local readers and data outside this repository.

## Check the radar results in one command

From the repository root, use Python 3.10 or later. No account, satellite imagery or external packages are needed to check the table.

```sh
python repeatability.py
```

The [radar methods and data dictionary](radar.html) describe the [11,401-row export](results/radar_screen.csv). Download the HTML file to read it offline. The script reproduces the counts, compares screening rules and checks sensitivity to removing geographic blocks. The original [pair analysis](research/insar/pairtest/pt_analyse.py) used local radar stacks that are not included here.

**Does a repeat signal establish real movement?** The two screens often disagree. Among 811 units flagged by the regional search, 500 have a recorded repeat result and a decisive pair test. The table shows how often the early flag appeared again from 2020 onward. A failure means the estimate over longer intervals fell well below the expectation from short pairs and synthetic controls. It does not establish that the slope was stationary.

| Comparison | Failed pair test | Passed pair test |
| --- | ---: | ---: |
| Recorded repeat, both interval classes | 139/151 (92.1%) | 294/349 (84.2%) |
| Original repeat eligibility, both classes | 111/122 (91.0%) | 218/261 (83.5%) |
| Original eligibility, 36–60 days | 27/28 (96.4%) | 100/106 (94.3%) |
| Original eligibility, 72–96 days | 84/94 (89.4%) | 118/155 (76.1%) |

For the 72–96 day subset, the gap was 13.2 percentage points using unrounded rates. It ranged from 11.3 to 15.1 points when dropping each geographic block in turn. **Selection matters.** Among all 557 eligible early flags, 426 of 506 retained by the all-years screen repeated, versus 5 of 51 outside that screen. The all-years selection uses later observations. These retrospective comparisons cannot estimate an independent false-positive rate.

The **195** come from a different selection. Of 811 flags, 233 passed on 72–96 day pairs. Of these, 195 survived the archived leave-one-year-out and elevation-related sensitivity checks. This table exposes their stored membership, without recomputing raw phase measurements. Researchers can use the code to design tests with non-overlapping dates, geographic holdouts and independent ground measurements. Methods context includes [Zheng et al. on phase closure](https://doi.org/10.1109/TGRS.2022.3167648) and [Bekaert et al. on landslide detection in Nepal](https://doi.org/10.1016/j.rse.2020.111983).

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

[Read the illustrated HTML report offline](report.html) by downloading the file and opening it in a browser. See the [seven-site table](results/two_rounds.csv), [comparison protocol](results/protocol.json) and [Langtang reference sensitivity](results/langtang_terrain.csv).

## Check the optical summary

Run from the repository root with Python 3.10 or later. The optical check uses only the standard library and the published tables.

```sh
python verify.py
```

It checks the 195-candidate population, recomputes horizontal projections from radar rates, dates and slope, checks date separation across rounds and reproduces the pair counts and reference sensitivity. It does not reprocess satellite imagery.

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

See [input preparation](research/planet/seven_pack.py) for the exact mask logic. Use only locally authorized data.

## Repository guide

* [optical](optical/) contains the matcher, injection test, reference controls, common-window analysis and terrain checks.
* [results](results/) contains derived statistics. The two site-check CSVs distinguish multi-year comparisons (`first`, `repeat`) from within-year controls (`base`, `later`). Blank measurements are unavailable. Positive along-slope shifts point downhill. Columns with `_cm` use centimetres. Langtang east and north offsets use metres.
* [research/insar](research/insar/) contains the regional radar screen, temporal baseline comparisons and sensitivity checks. [research/planet](research/planet/) contains site selection, data preparation and optical–radar comparison code.
* [research](research/) also preserves exploratory Sentinel-1, NISAR, optical, seismic, runout and forecasting studies. These are historical research scripts. Some execute on import, read trusted local pickles or write outputs in place. Inspect them in an isolated workspace before use. They depend on study-specific inputs, helpers, paths and additional libraries outside the small matcher environment. The two table checks and synthetic matcher test are standalone workflows.

## Data and attribution

This release omits imagery, image chips, masks, scene orders, account files and the original working directory. Reproducing the measurements from pixels requires separate data access and reconstruction of the study inputs.

PlanetScope imagery © Planet Labs PBC 2017, 2019, 2020, 2023, 2024 and 2026. Research supported by [Planet’s Education and Research Program](https://www.planet.com/industries/education-and-research/).

[LiCSAR](https://comet.nerc.ac.uk/earthquakes/COMET_EIDP.html) contains modified Copernicus Sentinel data (2015–2026) analysed by the Centre for the Observation and Modelling of Earthquakes, Volcanoes and Tectonics (COMET). See [Lazecký et al. (2020)](https://doi.org/10.3390/rs12152430). Terrain context uses the [Copernicus DEM](https://registry.opendata.aws/copernicus-dem/).

Patch-center classifications were checked against [geoBoundaries, Open Data Nepal, 2019, CC BY 4.0](https://www.geoboundaries.org/api/current/gbOpen/NPL/ADM0/) and [GADM 4.1](https://gadm.org/download_country.html). The boundary files are excluded.

The follow-up studies include derived measurements from NASA–ISRO NISAR, NASA Harmonized Landsat Sentinel-2, Copernicus Sentinel-2 and COMET LiCSAR. NASA granule identifiers and scene references are included where available. The reports describe the masks, limits and product versions.

The [MIT license](LICENSE) applies to the original software. Third-party data and imagery remain subject to their providers’ terms.
