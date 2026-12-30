> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Notes on the sign test (24 December 2026)

- Rules hashed 21:39 UTC, code hashed 21:43 UTC, first result read 21:57 UTC. No threshold or mark was changed. No download.
- The first start of the block script was stopped after three minutes because it recorded the 0.1 degree cell of a patch wrongly. No result existed.
- Blocks B03 and B04 are left out. Block B10 has no visible TOWARDS ground.
- "Upper limits" from uphill finds: exact counting limit 3.69 for a count of 0, with the recall ratio at its lower 2.5 % end. With the ratio at its best value the limit for passing finds is 29 %. Ice-free ground alone: 42 % and 34 %.
- Recall ratio TOWARDS/AWAY for like finds: 0.40 at equal speed along the slope, 1.05 at equal speed in the line of sight; for "found and passes" 0.42 and 1.01.
- TOWARDS has more finds than the recall predicts, so the density route comes out below zero before the cut (-0.45 for all ground, -0.84 for passing ground). Finds on TOWARDS slopes are small, often near the 4 pixel minimum, so the density in clusters is higher than in ground.
- A cluster takes the kind of most of its pixels. A slope found in two looks counts twice. The 21 passing TOWARDS finds lie in 21 units and 14 cells of 0.1 degree.
- The control table of the pairtest was built mostly on AWAY slopes and is used for both.
- Partners: the AWAY patches are steeper (22 against 18 degrees) and better seen (view 0.48 against 0.39). Of the 400 pairs 116 are close in all four measures; they give the same mark.

Added later, after the first results:
- Speeds come in steps of 0.1 cm/yr. With the peak placed between steps, line-of-sight medians on 72-96 day pairs are -0.02 (-0.07 to 0.06) TOWARDS and -0.13 (-0.17 to -0.08) AWAY; up to 24 days 0.26 (0.17 to 0.32) and 0.07 (-0.01 to 0.18). The figure shows these. The marks stay the same.
- Split of these medians, 72-96 days: fixed-sign part -0.08 (-0.11 to -0.03, away from the satellite), downhill part 0.06 (0.03 to 0.09). Up to 24 days: 0.16 (0.12 to 0.22, towards) and 0.09 (0.03 to 0.14).
- Mirror images: a patch moving away pulls its own reference, so still ground nearby seems to move towards the satellite, which is downhill on a TOWARDS slope. 14 of the 21 passing TOWARDS finds have an AWAY find within 1.5 km. Counting each AWAY find with its own speed, the mirror speed at a passing TOWARDS find is at most 0.24 cm/yr in the line of sight, and at most 21 % of that find's own long-pair speed. Only if every AWAY find moved as fast as the fastest one in the look could it reach 1.64, more than the own long-pair speed of 2 of the 21. So mirrors do not explain them. (Corrected: an earlier version called 0.54 the largest possible, but had left out the fastest 5 % of AWAY finds.)
- Counting passes on 36-60 day pairs too, 488 AWAY finds pass and the upper limit falls to 14 % (without a recall correction). This was not the rule and does not change the mark.
- Steepness: `signtest_rules.txt` says visible TOWARDS slopes are below about 21 degrees. That was a guess made beforehand. Measured: median 17, 80 % below 21, the steepest 29. The rules file is left as hashed; nothing was computed from that number.
