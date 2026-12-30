> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Notes: choices made without asking, and what is weaker than it looks

**Choices**
- Blocks are 10 pieces of 0.41 x 0.45 degrees (the window does not divide by 0.4). All ten were finished.
- Three readers at once. The archive never refused. One dropped connection was resumed. About 95 pairs listed in the archive's index had no usable file: 75 of them in 121D_06067, up to 2019 for the most part.
- About 180 pairs per frame and period, not the whole archive. A pair crossing the end of 2019 is not used.
- Units searched before, or called not observable, keep their old state in `new_state`. What this search says of them is in `search_state`. 57 of the 930 "no motion" units are flagged here (median about 4 cm a year, near the earlier limits). Of the 90 "moving" units, 10 are flagged here and 74 are not measurable with this method, mostly because of ice.
- The trained trees and the frozen numeric threshold of the fast detector were not in the packet. The trees are left out. The fast detector's code is unchanged; its threshold is set per block.
- Glacier outlines: GLIMS (ICIMOD and Chinese Academy of Sciences), images of 2009-2010. Newer outlines exist, but I found none that is open without a login and covers the window. Ice cover: ESA WorldCover 2021. Rock glaciers: TPRoGI (doi 10.5281/zenodo.10732042) and Zenodo 11237094.

**Weaker than it looks**
- On 95 % of searched ground downslope motion points away from the satellite. There, a radar error with that one sign would look like movement and would repeat. The evidence against it: the slopes facing the satellite (357 km2 summed over looks: 407 pixels downslope, 0 uphill) and 72 moving units seen by a second look with the opposite sense (62 also downslope, 4 uphill, 6 zero). Both checks were made after the frozen result.
- X rests on planted motion that is steady all year. Bursts and summer-only motion are found less often.
- Small moving areas (0.1 km2) at 50 cm a year are found only half the time, because the phase wraps. `X_tested_up_to_cm_per_yr` gives the fastest planted speed that still reached 80 %.
- The fast detector found 76 % of planted slopes at 50 cm a year, about 50 % at 1 m a year and 78-88 % at 3 to 10 m a year. It adds 11 units by itself.
- Speeds are relative to ground within about 1.5 km, along the slope, assuming motion straight downslope. Speeds above about 42 cm a year in the line of sight are not reliable.
- The frozen speed-change test is cautious: under 0.4 % of unflagged units pass it, not 2.3 %. An exploratory version, set so that 2.3 % of unflagged units pass each way, gives 18 faster and 39 slower of 461, with 10 expected each way. It is probably too generous, because flagged patches are smaller and noisier than whole units. Both are in `speed_change.csv`.
- "Rock or soil slope" means: no mapped glacier, rock glacier or ice. Permafrost creep and unmapped rock glaciers can hide in it.
- Five units cover the slope that failed. The packet does not give their numbers, so I took them from position and old state: SU-45RUM54552994, 55123045, 55513018, 55663057 and either 55242997 or 55332934. All six read "searched, not measurable" and none is flagged.

Scripts use the paths of the machine they ran on (`./work/fc/`, `./work/packet/`); change them to run elsewhere.

**Files**: `states.csv` (every unit), `moving.csv` (new_state = moving, 811 from this search and 90 earlier), `blocks.csv` (thresholds, planted tests), `planted_fast_detector.csv`, `speed_change.csv`, `summary.json` (frozen result), `posthoc.json` (later checks), `frozen.txt`, `amendments.txt`, `scripts/` (`fillcat_run_record.ipynb` there holds every cell as run: land-cover layers, tables, later checks, costs). Results of the 21 GB radar download are not included; `scripts/fc_download.py` fetches it again.
