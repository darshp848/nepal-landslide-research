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


# Notes on the truth test (added 24 December 2026)

- Rules hashed 20:42 UTC, before any number. Part A uses only data already held. The slope list was hashed 20:59 UTC; no radar pair of a listed slope was ever requested.
- The refusal: `gws-access.jasmin.ac.uk` answered 403 for the outline of frame 002A_16119, a small text file. I was fetching the remaining outlines to look for GNSS stations that slide downhill, so as to lengthen the list. No pair was involved, and the frame was not needed. It may be a fault of that one file, but the rule says stop, so no further request was made.
- The first check in the part A script stopped because 36 of the 811 have fewer than 4 slow-detector pixels in one look and never reached the pairtest. They count as flagged and as "cannot tell", as before (811, 415, 233, 195 are all reproduced).
- Leave-one-year-out was only ever run for the 811, so the last step has no downhill number for all units.
- Ranges: 2,000 draws of 0.1 degree cells, uphill and downhill together. With counts of 3 and 2 a plain counting range is a little wider: 0.3-3.8 % of the 233 and 0.1-3.7 % of the 195.
- With the random-sign control table the 20 uphill verdicts are the same: 6 pass, 2 fail, 12 cannot tell (all units, any pair length).
- The two uphill units that survive every year move steadily by about 5 cm/yr in the long pairs. Real ground motion that does not run straight downslope would look like this too, so they need not be radar errors.
- 20 uphill units, all in `truthtest_uphill_units.csv`; 7 of them are also flagged downhill elsewhere in the unit.
- Quiet patches: those matched to the 415 units, whole 95 % range above or below zero in 72-96 day pairs. Median 0.22 cm/yr downhill (0.14-0.29). The whole pass rule also asks that the upper bound is not under 0.7 of the expected speed; with the expected speed of the matched unit 22 of the 829 pass and 739 fail. The 4.7 % is an illustration, not an estimate: it assumes that flagged errors behave like quiet ground. (Corrected: an earlier version left out the second half of the rule and gave 50 units and 22 %.)
- Part B, places: the Laengschnee slope, Laengschnee ridge and Gugla ridge lie within about 500 m and count as one place. Four of the seven were measured before the radar years; two are wooded. Outlines without a published size are a circle of 0.04 km2 (Patigno 0.13 km2).
- Part B, outlines: my first cut used only the cells that hold survey points. I widened it to the hull of the moving points plus 50 m, before the list was hashed and with no radar pair seen. This departs from the rules, which ask for a circle or ellipse of the published size. Hochmais uses the outline read off its published map, which departs in the same way.
- Part B, Patigno: 4.3 cm/yr horizontal is from GNSS stations and repeated surveys (2016, 2018, 2020). The same page gives about 3.5 cm/yr for the GPS station since 2004. The hashed list `truthtest_slopes_list.json` still says 2004-2020 and is left unchanged; `truthtest_slopes.csv` is corrected.
- No radar frame of the archive covers the nine Troms rockslides or Aknes in Norway in the frame rows I listed.
- `tt_read.py` and `tt_test.py` are written but were never run.
