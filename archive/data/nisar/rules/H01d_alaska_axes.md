> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# H01d. Repair of H01: look vectors on the map axes in Alaska

Found 23 Dec 2026, 22:27, after all H01 results had been read. The product attributes say the look vectors are east and north; `win.py` used them as map x and y. Angle between
the two at each window centre: Alaska_ice1 102.6, Alaska_ice2 96.8 degrees; the other 21 windows between 0.0 and 1.9 degrees, left as they are.
Effect: in the two Alaska windows the layover and shadow masks and the uphill/downhill labels were wrong; phase values, glacier mask and thresholds were not.
Repair: the vectors are turned before the frozen `win.terrain` uses them (`terrain2.py`). `rule2.py`, `holdout.py` and `rates.py` are unchanged. Only the 24 Alaska pairs are rescored
(`alaska_fix.py`), then `rates.py` runs on the full set. H01's first numbers stay in `holdout/rates.json`; the repaired ones go to `holdout/h01d/rates.json`. Both are reported,
the repaired ones as the result, whatever they are. Barry Arm in R04 is rescored too.
