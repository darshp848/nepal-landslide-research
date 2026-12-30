Run order (Python 3 with numpy, scipy, rasterio, pyproj, shapely, duckdb, networkx, pandas, matplotlib; gcc):
  gcc -O3 -march=native -shared -fPIC -o walk.so walk.c -lm
  s00_test_solver  known-answer checks          s01_fetch_osm   OpenStreetMap now and on 25 Aug 2026 (public API)
  s02_fetch_ground heights, building outlines   s04_arrivals    river km and arrival minutes
  s03_model        map quality, ways out        s05_score       frozen marks, settlement table
  s06_check2026    bridges and roads            s07_images      before/after image chips (judged by eye: image_verdicts.csv)
  s08_extra        checks added afterwards      s09_summary     all numbers in escape.md        s10_figures
Set ESCAPE_DIR to the folder holding escape_config.json and data/, PACKET_DIR to the packet.
Downloads for s04, s06, s07 kept in data/: HOT exports (production-raw-data-api.s3.amazonaws.com/ISO3/NPL/: _layers/osm/waterways.parquet as
waterways.parquet; combined/hot_flood_npl_bridge_damage.geojson as hot_hot_flood_npl_bridge_damage.geojson), Copernicus EMSR927 zips
(AOI01 v1, AOI02 v2, AOI03 MONIT01 v1, AOI05 MONIT01 v2), Vantor item list as vantor_items.json (from vantor-opendata.s3.amazonaws.com).
