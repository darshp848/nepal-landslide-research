> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# mlscan: does a learned scanner find moving slopes that simple rules miss?

*This tool finds slopes that are moving. It does not predict collapse, and nothing here should be read that way.*

## Answer

**Not proven. The scanner failed its pass mark.** The mark, written first, needed clearly more planted **and** clearly more real movers in locked regions, at 1 false find per 100 km².

- **Development gate: failed.** Boosted trees found 40.6 % of planted movers against 35.5 % for the best simple method: +5.2 points, 95 % interval −2.6 to +12.9, better in 5 of 8 regions (6 needed). Under the stopping rule I trained no neural network and ran the locked regions once.
- **Locked regions, planted motion: clearly better.** 45.7 % against 32.5 % for the method chosen on development (+13.2 points, +3.7 to +24.0), and +9.6 (4.6 to 14.8) over the simple method that did best here. Better in all four regions.
- **Locked regions, real movers: not clearly better.** 34.1 % against 32.0 % for a smoothed stack (+2.1 points, −6.4 to +9.9).

So planted tests flattered the learning. For published moving slopes, a well-made stack did about as well.

![Recall by region](../cloud/mlscan/figures/fig1_recall_by_region.png)

Figure 1. Left: planted movers, trees against the loosened frozen rule. Right: published movers, trees against the smoothed stack. Bars: 95 % within-region intervals.

## Method

1. **Data.** Two years of open Sentinel-1 LiCSAR pairs (118–170 per window, up to 96 days apart) in 12 windows of 0.4° × 0.4°, with viewing geometry, terrain and land cover. The unfiltered phase was used. Searched ground: 13,509 km².
2. **Split.** Eight development regions (seven Asian and Caucasus ranges, New Zealand). Four locked: French Alps, Central Andes, south-east Taurus, northern California.
3. **Planted motion.** 40 movers per draw: 0.04–3 km², 2–150 cm/yr downslope; steady, summer-only, accelerating or one burst; noise added where motion blurs the phase.
4. **False finds.** The real stack with its sign reversed turns downslope motion uphill, so any downslope find is false by construction. Each method's threshold was set per region on that stack.
5. **Methods.** Dt-weighted stacks, a steady-rate search on wrapped phase, stacked phase gradients, and the frozen rule of `blind_rule.txt` with its thresholds moved together. Trees: 55 features per pixel, 400 rounds.
6. **Intervals.** 5,000 draws of regions, then of 0.1° blocks.

`PROTOCOL.md` holds the plan, its checksum and every later decision.

## Results at 1 false find per 100 km²

| Locked regions (mean of 4) | Planted found | Real found |
|---|---|---|
| **Boosted trees** | **45.7 %** | **34.1 %** |
| Wrapped-phase rate search | 36.1 % | 31.5 % |
| Frozen rule, loosened | 32.5 % | 6.3 % |
| Smoothed stack | 24.1 % | 32.0 % |
| Phase gradient | 17.5 % | 9.6 % |
| Terrain alone | 0.9 % | 0.8 % |

- **Frozen rule at its own settings:** 20.6 % of planted movers, with almost no false finds (0.02 per 100 km²).
- **Where the trees gain:** above 10 cm/yr. At 20–40 cm/yr they found 64 %, the next best 46 %. Below 5 cm/yr the loosened rule was better (23 % against 16 %).
- **Bursts:** the trees found only 4 % of movers that moved in one two-month burst; the loosened rule found 17 %.

**A fairness point.** The frozen rule was granted perfect unwrapping of planted motion. That was fixed in advance and favours it. Re-unwrapping the plants normally, its development score drops to 30.3 % and the trees lead by 10.3 points (2.8 to 17.6; 6 of 8 regions). This was tested after the gate and does not change it.

![Rate and calibration](../cloud/mlscan/figures/fig2_rate_and_calibration.png)

Figure 2. Locked regions. Left: share found by planted rate. Right: stated confidence against truth.

## Failure tests

| Test | Result (trees) |
|---|---|
| Winter pairs only | Planted recall fell from 40 % to 19 %. The same number of summer pairs gave 33 % |
| Height-tied delay added | 40 % to 37 %; false finds rose from 0.9 to 1.6 per 100 km² at the old threshold |
| Vegetation (tree cover over half) | Development: 27 % found, against 43 % on open ground (loosened rule 11 %). Locked: 34 % against 52 % (rule 8 %) |
| Uphill decoys | 0–18 % wrongly flagged in development, up to 24 % in the French Alps |
| Shuffled signs | 0–3.3 finds per 100 km²; above 1 in four of 12 regions |
| Other viewing direction | French Alps 35 % (50 % before), Taurus 51 % (49 %). No clear lead over the simple methods in the Alps |
| Confidence | **Not reliable.** Pooled, too high: stated 0.53, true 0.43. By region: California 0.50 / 0.25, Taurus 0.59 / 0.52, but too low in the Andes 0.50 / 0.55 and French Alps 0.58 / 0.73 |
| Moving the threshold to a new region | **Unsafe.** The development threshold gave 0.2 to 3.9 false finds per 100 km² |

The scanner therefore resets its threshold on every new area. Snow was tested only through the winter split.

![Failure tests](../cloud/mlscan/figures/fig3_failure_tests.png)

Figure 3. Left: planted recall under stress, eight development regions. Right: ground flagged with the true and the reversed sign.

**The most important warning.** With the true sign, the trees flagged 32 % of searched ground in Nyainqentanglha, 17 % in the Tien Shan and 10 % in the Central Andes, against about 0.1 % reversed. That is too much to be all moving slopes. Thawing ground and rock glaciers do creep there, but a radar bias that always has the same sign (soil moisture, for example) would also pass the reversed-sign check. I cannot separate the two, so **the true false-find rate there is unknown and probably above 1 per 100 km²**. Moving the real footprints to random ground still gave hits 4.5 % of the time in the locked regions, so the real-mover scores are mostly not luck.

## What it uses

It is not a susceptibility map. Terrain alone finds almost nothing, and removing terrain leaves locked recall unchanged (46.2 % against 45.7 %). That test is partly built in, because plants were placed at random on slopes. By share of gain, half of the model is the steady-rate search on wrapped phase, 24 % stacked rates, 11 % terrain and viewing angle, 10 % coherence.

**"Cannot see".** The third answer is given where a 10 cm/yr, 0.5 km² mover would be found less than one time in four. In locked regions, movers of 5–20 cm/yr were found 17 % of the time on that ground and 56 % elsewhere.

## Applied to Langtang (after everything else; not evidence)

For 2018–2019, one track, the scanner gives 83 candidates in 1,062 km² against 10 reversed. **The slope that failed in 2026 was not flagged**; the nearest candidate is about 2 km away. In the 1.3 km² around its centre, 66 % of pixels were masked as ice or gentle ground, 27 % showed no motion and 7 % could not be seen. The candidates are unchecked, and none is described here as dangerous.

## Measured, reported, inferred

- **Measured here:** all numbers above.
- **Reported by others:** the inventories. Most were themselves made with radar interferometry, some from the same satellite and track, so they favour slopes radar can see. Seen from the other track, the trees found only 2 % of the French Alps inventory.
- **Published detectors not run:** Fu et al. 2022 (phase gradients plus YOLO), the 2026 geomorphology-constrained YOLO preprint, and WILD-SAM (2026). I found no usable weights in the material I checked. Only the first one's phase-gradient step was imitated. WILD-SAM already reports a test on an unseen region, so testing across regions is not new.
- **Inferred:** the gap between planted and real gains probably means real movers are slower, smaller or messier than the plants.

## Limits

- Four locked regions give coarse intervals. New Zealand has 5 usable real movers, Manaslu and the Caucasus none.
- 100 m pixels and two years of data. Rates beyond about 42 cm/yr in the line of sight are ambiguous at 12-day spacing.
- The frozen rule was adapted: one track rather than three, and fewer pairs.
- Cast radar shadow was not modelled. Snow and ice were masked from one land-cover map.

## Next step

Measure the one-signed bias before any more learning: compare finds from ascending and descending tracks over the same slopes in Nyainqentanglha and the Andes, and check about 100 random finds against high-resolution images. Until then, use the scanner only to choose places for closer study.

## Files

`MODEL_CARD.md`, `model/`, `figures/`, `tables/` (ten CSV files), `PROTOCOL.md`, `mlscan_all.zip` (with `code/score_area.py`, the one-command scorer).

*Contains modified Copernicus Sentinel data 2018–2024, processed by COMET LiCSAR. Land cover: ESA WorldCover 2021. Inventories: Zenodo 18929451, 18335207, 15467203, 15847163; USGS doi:10.5066/P9OY7FZK.*
