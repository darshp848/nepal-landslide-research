# Nepal landslide research

Can optical imagery independently detect the slow movement suggested by satellite radar in the Nepal Himalaya?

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

## Reproduce the summary

Run from the repository root with Python 3.10 or later. The first check uses only the standard library and the published tables.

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
* [research](research/) also preserves exploratory Sentinel-1, NISAR, optical, seismic, runout and forecasting studies. These are historical research scripts. Some execute on import, read trusted local pickles or write outputs in place. Inspect them in an isolated workspace before use. They depend on study-specific inputs, helpers, paths and additional libraries outside the small matcher environment. Only the summary check and synthetic matcher test are standalone workflows.

## Data and attribution

This release omits imagery, image chips, masks, scene orders, account files and the original working directory. Reproducing the measurements from pixels requires separate data access and reconstruction of the study inputs.

PlanetScope imagery © Planet Labs PBC 2019, 2020, 2023, 2024 and 2026. Research supported by [Planet’s Education and Research Program](https://www.planet.com/industries/education-and-research/).

[LiCSAR](https://comet.nerc.ac.uk/earthquakes/COMET_EIDP.html) contains modified Copernicus Sentinel data (2015–2026) analysed by the Centre for the Observation and Modelling of Earthquakes, Volcanoes and Tectonics (COMET). See [Lazecký et al. (2020)](https://doi.org/10.3390/rs12152430). Terrain context uses the [Copernicus DEM](https://registry.opendata.aws/copernicus-dem/).

The [MIT license](LICENSE) applies to the original software. Third-party data and imagery remain subject to their providers’ terms.
