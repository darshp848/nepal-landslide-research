Order: 01 download MADIS -> 02 rivers (functions) -> freeze -> 06 weather, 07 Iowa storm days -> 04 count -> 05 floods -> 08 flood gauges -> 09 summary -> 10 other route -> 11 figures.
Python with numpy, pandas, scipy, matplotlib, requests, netCDF4. SIL_CACHE names the folder with all_dcp_defs.txt, ALL_USGS-HADS_SITES.txt (hads.ncep.noaa.gov), usgs_sites.csv, places.csv and nldi/.
Raw centre files are not in this zip. test_rules.py checks the frozen rules on made-up data.
Frozen: 01 to 07 except as listed in frozen.txt. Written after the freeze, not part of the rules: 08 to 11. In 09 the bound for faster reporting was replaced once, after a dry run, because squaring a mostly shared rate gave nonsense (980 a year); 08 leaves out rises over 25 m (a gauge changing its zero point).
The river lists were drawn by calls to 02: choose(candidates(present), cache, n=60, cap=6), `present` as RULES.md says; pilot third by SHA-256 of the two gauge names.
