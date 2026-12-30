flownet: files
flownet.md                     report
flownet_design.md              design and pass marks written first, with every later change listed
flownet_map/curves/people/travel_time.png   figures
flownet_curve_*, near_curve_*  score against number of sensors, A = Bhote Koshi / Trishuli, B = Budhi Gandaki
flownet_T4_*, near_T4_*        greedy against the best simple rule, with 95% bootstrap ranges
flownet_types_*, seismic_options, seismic_sites   other sensor types and seismic stations
flownet_robustness_*, sirens_*, siren_reaches, flood_height_*   robustness
flownet_people_*, near_people_*, who_gets_out, places, hydropower   warning and walking
flownet_calibration, test_2026_arrivals, T6_2026_events   travel-time fit and the two 2026 events
first_run_worldpop/            the first full run, on the faulty population map
scripts/                       code. Get data: fn_download.py, fn_download2.py, fn_download3.py, fn_download4.py DATA ; then
                               run_all.sh DATA CACHE RESULTS   (put DATA in a folder named data beside CACHE). About 5 minutes on 2 cores.
Python: numpy pandas scipy numba rasterio pyproj shapely pyarrow requests matplotlib
Places in the siting tables are 1 km river reaches rounded to 0.01 degree, for planning only.
