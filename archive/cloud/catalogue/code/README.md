> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Rebuild the catalogue

Python 3.11 or later with numpy, scipy, pandas, geopandas, rasterio, shapely, pyproj, pyogrio, numba, pyarrow, jsonschema, matplotlib, scikit-image, requests.

Set four folders (each ending in `/`):
- `RADAR_DATA`: from the radar job: `dem30.tif`, `terrain_box.npz`, `visibility_class.tif`, `downslope_sensitivity_x100.tif`, `source_refined.geojson` (made by the scripts in `radar_all.zip`; too large to repeat here).
- `CAT_DATA`: downloads. Copy `inputs/frozen/` into it, then run `python fetch.py overture`, `rgi`, `worldcover`, `zenodo`. Fetch the Gorkha map by hand (see `fetch.py`).
- `CAT_PACKET`: the packet with `insar_flagged_clusters.csv`.
- `CAT_CHECKS`: the file `inputs/checks.csv`.

| Step | Command |
|---|---|
| Build | `python build.py ../` |
| Schema, then validate | `python make_schema.py ../` and `python validate.py ../` |
| 26 August look-up | `python asof.py ../` |
| Other boundaries | `python boundaries.py ../` |
| Rebuild test | `python compare_rebuild.py ../ /tmp/rebuild/` |
| Validator test | `python test_validator.py ../` |
| Figures | `python figures.py ../` (after `optical.py` for the third) |
| Add a pass | `python add_pass.py ../ inputs/example_pass.json inputs/example_measurements.csv ../next/` |
| STAC | `python make_stac.py ../` |

`frozen/` holds the pass list and the coherence samples as they were on 23-24 December 2026. A new download may differ, because archives grow.
