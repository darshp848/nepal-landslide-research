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


# Notes on the pair test (added 24 December 2026)

- Rules hashed 19:15 UTC, code hashed 19:22 UTC, first number read 19:49 UTC. No threshold was changed. To check that the analysis script runs, it was run once on part of the data; only errors were read.
- 1,174 more image pairs were fetched (three readers, no refusal): 72-96 days for the test, short ones for closure chains, 173 of 100-200 days for the later check. About 80 listed pairs had no file.
- One look per unit, the one with most flagged pixels. Every flagged unit has a row in `states.csv`; those under 4 slow-detector pixels read "cannot tell".
- The control in reversed data gave a LONG/SHORT ratio of 0.96, the one in random-sign data 1.00. With the second the mark is 0.48 instead of 0.50.
- The analysis of both-direction units finds 51 that are rock or soil, flagged from both directions and repeat; 49 of them are among the 811.
- A "pass" is lenient. It asks that the long-pair range lies above zero and is not wholly below 0.7 of the expected speed. Passing units on long pairs still have a median of only 0.64 of the expected speed.
- `later_speed_72_96d_wrap_allowed` (added later) searches a 12 cm/yr wide range around half the short speed, so that fast units can be measured. Of 129 units that pass on 36-60 day pairs and are ice-free, 56 % have less than 0.4 of their short speed there.
- The 100-200 day check was first run with an extra limit that was not in its written rule: units with a 72-96 day line-of-sight speed under 0.3 cm/yr were left out (78 units, 1.7 against 1.9 cm/yr, 0.97 of planted). `pairtest.md` now gives it by the written rule: 82 units, 1.7 against 1.8 cm/yr, 0.94. The reading is the same.
- `in_811` in `states.csv` marks the 811 units. Without it, a filter on `pairtest` also returns flagged units of the two untrustworthy blocks and units searched before.
- The earlier speeds in `states.csv` and `speed_change.csv` mix all pair lengths and are too high. Use `speed_pairs_72_96d` where `would_wrap_in_72_96d` is "no".
- The "no motion above X" answers were not retested. A phase error could in principle hide motion as well as fake it.
- Figure 2b in `fillcat.md` said downslope in both senses of view. That argued against an error of one fixed sign everywhere, but this error differs from slope to slope and is strongest where the search flagged.


# Notes on the air test (added 24 December 2026)

- New columns in `states.csv` and `moving.csv`: `airtest`, `height_above_reference_m`, `speed_72_96d_same_season` and its lower bound, `lowest_bound_leave_one_year_out`, `weakest_when_leaving_out` (the year). Filled for the 233 units only.
- The search had already removed one height slope per image pair and block, so large height-linked air errors were gone before this test.
- Line-of-sight speed of quiet patches against height: -0.006 cm/yr per 100 m (-0.038 to 0.028). Along the slope: -0.002 (-0.061 to 0.045). For the 233 along the slope: -0.062 (-0.165 to 0.029). Taken at its worst, it changes no unit's verdict: all 38 fails fail by leaving out a year.
- Only 19 of the 233 lie more than 50 m below their surroundings.
- Ten points lie outside the axes of figure 5a; they are in the statistics.
