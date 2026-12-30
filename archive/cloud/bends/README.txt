bends_all.zip: code, tables, figures and the light inputs.
Run order (scripts/, set the W path in be_core.py): be_noise (real station noise) > be_gf (ground response) > be_paper lib > be_paper test > be_repeat > be_events (checks freeze.json; opens the real slides) > be_people, be_sets, be_diag, be_score, be_add, be_first, be_why, be_evn, be_fits.
Needs the flownet work folder (terrain grid and flood model; its code is in flownet_code/, its 1.5 GB grid is not included and is rebuilt by the flownet package).
Left out for size: the library of shaking (lib.pkl, 51 MB; be_paper lib rebuilds it, seed 5). sha256 of the frozen files is in cache/freeze.json.
Python packages: numpy scipy numba obspy pyprop8 rasterio pyproj pandas matplotlib.
