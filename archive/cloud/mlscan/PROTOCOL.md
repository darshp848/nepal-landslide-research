> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Protocol for `mlscan`, fixed before any phase stack was analysed

Written: 2026-12-24 02:09:00 UTC. Known beforehand: frame outlines, acquisition dates, inventory maps, the packet, and three single-pair windows (one each of the French Alps, Turkey, central Nepal) read
only to check file format (percentiles printed). Later changes go to `DEVIATIONS` at the end with a time.

**Purpose.** Find slopes that ARE MOVING. Nothing here predicts collapse.

## Regions (0.4 x 0.4 degree windows, LiCSAR 0.001 degree grid). Split by region, by continent for the locked set
Development (8): PAMR Pamir 005D; TIBE Nyainqentanglha 077D; HENG Hengduan 099A; TIEN northern Tien Shan 129A; NEPA Manaslu area 019D; KUNL Kongur/West Kunlun 107D;
NZSA Southern Alps NZ 044D; CAUC Greater Caucasus 050D.
Locked (4), opened once: ALPF French Alps 139D; ANDE Central Andes 083D; TURK SE Taurus 123D; CALI northern California Coast Ranges 115D.
Locked, other sensor geometry (failure test only): ALPF 088A, TURK 043A.
Application only, never training or scoring evidence: LANG Langtang 019D (the failed slope), run last, post hoc.
Period: 2018-01 to 2019-12; ANDE 2019-01 to 2020-12; TURK 2023-03 to 2024-12 (inventory maps landslides active after the February 2023 earthquakes).
Pairs: up to 110 of <=24 days and up to 60 of 25-96 days, evenly spread in time.

## Data and planted motion
Unfiltered wrapped phase + coherence for the wrapped methods and the model; unwrapped phase + coherence for the frozen rule.
Water and permanent snow/ice (ESA WorldCover) and slopes < 10 degrees are masked for every method.
Planted: centre on random unmasked pixel with slope >= 15 deg; area log-uniform 0.04-3 km2; irregular outline elongated downslope; average downslope rate log-uniform 2-150 cm/yr;
time behaviour steady 40 %, summer only 20 %, accelerating 20 %, one two-month burst 20 %. Phase added to unfiltered phase, with extra noise and lower coherence where the
within-pixel gradient is large. For the frozen rule the same phase is added to the unwrapped product with no unwrapping error: this FAVOURS the rule.
Background for planted tests and for false finds: the real stack with its SIGN REVERSED, so real downslope motion becomes uphill and any downslope find is false by construction.

## Methods (each gives a score map; clusters of >= 4 touching pixels above a threshold)
Simple: S1 dt-weighted stack rate; S1z the same divided by its standard error; S2 best-fitting steady rate from wrapped phase (periodogram gain);
S3 stacked phase gradient (front end of Fu et al. 2022; their trained network is not available to us); S4 frozen rule of `blind_rule.txt`, adapted.
Each may use light smoothing (0, 1 or 2 pixels) chosen on development regions. S4: thresholds of both branches loosened or tightened together; value 1 = the frozen rule.
S4 adaptations: one frame, not three; branch A minimum pairs 30, not 100 (we hold about 170 pairs, not about 1,000); branch A rate from a weighted fit to all pairs <= 96 days.
Model: gradient-boosted trees (LightGBM) per pixel on hand-made features; settings fixed at 400 rounds, 31 leaves, rate 0.05, no search beyond one regularisation choice.

## Scoring
Equal false finds: per method and region the lowest threshold whose cluster count on the reversed, unplanted stack is <= 1 per 100 km2 (primary; also 0.5 and 2) of unmasked area.
Found: a cluster covers >= min(4 pixels, 25 %) of the footprint and >= 20 % of the cluster lies within the footprint grown by 2 pixels.
Development scores are leave-one-region-out. Intervals: 5,000 bootstrap draws of regions, then of 0.1-degree blocks inside regions.

## Gate (the user's stopping rule, received before any phase was analysed)
The trees CLEARLY beat the best simple method on development if, at 1 false find per 100 km2, the planted recall difference is >= 5 percentage points, its 95 % interval excludes 0,
it is positive in >= 6 of 8 regions, and recall of published real movers is not lower. If not: no neural network, locked regions run once, negative result reported.
If yes: one small physics-guided network is trained; it replaces the trees only if it beats them by the same margins on development.

## Pass mark (locked regions, one run)
PASS only if, at 1 false find per 100 km2, planted recall difference >= 5 points with 95 % interval above 0, AND real-mover recall difference with 95 % interval above 0.
Anything else is a FAIL. With four locked regions the interval is coarse; per-region values are shown.

## Real movers (testing only, never training)
ALPF FLATSIM moving areas (Zenodo 18929451); TURK slow landslide inventory (18335207); CALI USGS polygons (P9OY7FZK); ANDE, TIEN, NZSA ESA CCI rock glacier moving areas (15467203);
PAMR, TIBE, HENG, KUNL rock glacier velocity fields (15847163). Footprints of >= 3 grid pixels outside the mask. Chance level = hits in the sign-reversed stack at the same threshold.

## Failure tests
Winter-only against summer-only pairs; added height-tied delay; tree cover classes; planted uphill decoys; shuffled dates (random sign per pair); other geometry; calibration
(reliability of stated probability on held-out regions); terrain-only and no-terrain models; feature use. "Cannot see": a separate model of the chance that a 10 cm/yr plant is found.

# DEVIATIONS AND DECISIONS (added 2026-12-24 02:48:18 UTC, before any locked region was analysed; the text above is unchanged, sha256 in PROTOCOL.sha256)
1. GATE: NOT PASSED. Trees 0.406 against frozen rule S4 0.355 planted recall at 1 false find per 100 km2: +5.2 points, 95 % interval -2.6 to +12.9, better in 5 of 8 regions (6 needed).
   The user's stopping rule therefore applies: no neural network; locked regions run once; negative result reported.
2. Regularisation choice: lambda 50 (0.406) over 5 (0.402), chosen on development, so the development figure is slightly flattering to the trees.
3. Best simple method: on planted motion S4 without smoothing (0.355); on real movers S1z smoothed 1 pixel (0.293). The locked pass mark uses the better one FOR EACH outcome (stricter than the wording above).
   S2 without smoothing is the best simple method that needs no unwrapping; reported as secondary.
4. Seen on development and to be tested, as secondary only: S4 is strong on planted motion (perfect unwrapping was granted) and weak on real movers (0.05). Sensitivity test: S4 again with planted
   patches re-unwrapped by an ordinary 2-D unwrapper. It cannot change the gate or the pass mark.
5. Real movers: velocity class 0-1 and "Stabilized" entries left out; rock glacier velocity fields cut at >= 5 cm/yr; overlapping polygons merged. CAUC and NEPA have no inventory here; NZSA has 5 objects.
6. Season, height-delay and vegetation tests run on development regions with leave-one-region-out models; shuffled dates, uphill decoys, calibration and geometry are also run on the locked set.
7. Cannot see: chance of finding a 10 cm/yr, 0.5 km2 mover below 0.25, or layover/shadow from the elevation model.
8. Fixed for the locked run: final trees trained on all 8 development regions, 400 rounds, lambda 50, same features; seeds 100-105; no locked result may change any setting.

9. Correction added 2026-12-24 03:45 UTC, after the locked run: item 6 said the vegetation test ran on development regions. It had been made only on the locked set. The development split was added at this time (tables/table10_vegetation.csv); nothing else changed.
