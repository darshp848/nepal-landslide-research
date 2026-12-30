> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# R03. Does the scar still stand out when every control gets the same freedom?

Why: in R01 the patch was the coherent part of a scar known after the event, while the 182 controls were placed, not picked. The patch was picked by
coherence on the 14-26 July pair (coherence > 0.4, largest piece), not by its August displacement. Known when this was written: all R01 results.
Asked for by the coordinator, 23 Dec 2026. Script: `code/nisar/attack6.py`.

## A. Same freedom for every slope (pair 26 Jul-19 Aug)
Grid 40 m x 20 m. Outline = the refined scar polygon (0.75 km2), used unchanged in shape for the scar and for every control. Patch size 0.083 km2.
- M1, my own procedure: inside the outline, the connected piece of 0.083 km2 with the highest coherence on the 14-26 July pair (coherence cut lowered or
  raised until the largest piece has that size); value = two-band range change of that piece on 26 Jul-19 Aug.
- M2: as M1 but the piece is chosen on the 26 Jul-19 Aug coherence itself.
- M3, free picking: the largest |two-band value| over all 280 x 300 m windows lying at least 80 % inside the outline, at least 90 % visible, two-band
  coherence >= 0.30. The scar's largest is compared with each control's largest.
- M4 and M5: as M1 and M3 for GOFF slant range, mean of layers 2 and 3, 80 m cells, windows 320 x 240 m.
- Each run twice: (i) cells inside RGI 7 removed from every outline, the scar included; (ii) no glacier rule.
Controls: outlines on a 200 m lattice in the 40 km window, none overlapping, over 1 km from scar and path, median slope +-8 deg, aspect +-45 deg, elevation
+-700 m of the scar outline, with at least 0.083 km2 usable. If fewer than 30: elevation +-1000 m, then slope +-12 deg.
Moved outlines: the scar outline shifted by 200, 350 and 500 m in 8 directions (24 places), scored the same way; they overlap the scar on purpose.
Report: value, rank, number of controls, usable area of scar and of controls (median and range), number of controls dropped for coherence.
**The scar "still stands out" only if it ranks first in M1 and in M3 of run (i) among at least 30 controls.** Otherwise the notes say it does not.

## B. The published box (Meena 2026, doi 10.21203/rs.3.rs-11022365/v1; 85.5245-85.5400 E, 28.2847-28.2970 N)
- Median GOFF layer-2 slant range in the box, and in its parts: in the scar, outside the scar off glaciers, outside the scar on glaciers, with areas.
- Its percentile among same-size boxes (a) anywhere in his 6 km reference box, glaciers included, as he did, and (b) matched slopes off glaciers.
- M1 and M3 of part A with his box as the outline. My expectation: the box fails to stand out in (a) because the reference is full of moving ice.

## C. The published zero (Kutoglu and others 2026, doi 10.3390/rs18213727)
Read the product's unwrapped phase, wrapped phase and component label in my patch, against the 500-1500 m ring and against his 3-5 km ring.
Missed cycles explain the zero if (1) unwrapped and wrapped values agree after removing whole cycles, so the product carries no more information than the
wrapped phase, and (2) the patch has label 0, or shares the ring's label across an edge where neighbouring 20 m cells differ by more than 2 rad.
