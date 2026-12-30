Order: dev_moosfluh.py, dev_eval.py, dev_field.py, test_a.py (development, Alps only) -> freeze.py -> gate.py -> run_all.py -> shape_make.py -> extras.py, extras_spring.py -> make_tables_figures.py OUTPUT_FOLDER
Set OP_PACKET to the unzipped packet, OP_CACHE to a scratch folder (about 70 GB at peak) and PYTHONPATH to this folder. RGI 6.0 region shapefiles go in OP_CACHE/rgi/<region>/ (open copy: cluster.klima.uni-bremen.de/~oggm/rgi/www.glims.org/RGI/rgi60_files/).
Needs numpy, scipy, pandas, matplotlib, opencv, rasterio, shapely, pyproj, geopandas, requests, gcc.
Hashed before measuring (see ../frozen.txt): track.c, lib.py, pipeline.py, sites.py, freeze.py, measure.py, test_a.py, gate.py, protocol, image and slope lists. Written later: run_all.py (only calls measure.py), shape_make.py, both extras, make_tables_figures.py.
shape_make.py and dev scripts hold two fixed paths (./work/op/...): change them for another machine.
frozen/*.json list where like slopes are, so the comparison can be repeated. Speed tables use shuffled numbers and no positions: a fast like slope is not a warning.
