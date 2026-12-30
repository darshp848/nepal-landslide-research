> **Historical project record.** AI-generated analysis or review, December 2026. The [project guide](../README.md) records later changes and limitations.

## 1. Strongest objection to each task

**Landform — it could rediscover old scars and call that better modelling.** Your earlier work found that 2.4% of the ground around old scars contained 33% of later collapses. Removing repeats after the height map leaves earlier scars in place. The old control selection makes this worse.

Paste into the task:

> Draw fresh controls from surveyed ground, without excluding sites because they collapse later. Match on distance to the nearest known earlier collapse as well. Report first failures and repeat failures separately. In B, compare history alone against history plus landform at the same 5% area. Require a positive gain over history.

**Farflow — the absence of a reported flood could become evidence that none occurred.** Remote valleys and populated valleys have very different chances of a flood being recorded. A model could learn that difference.

Paste into the task:

> Count a short flow only where published observations or suitable imagery establish that it stopped before the limit. Silence means unknown. Record how far downstream each case was checked. Never use the observed deposit endpoint to calculate fall height, choose the path or locate the entry. Choose the warning threshold on training regions only. Compare models at the same false-alarm rate.

## 2. Landform score

**I would replace it.** Matching on steepness and ice leaves useful variation in shape and actual ice loss, but excess rock and dry stability partly measure the same geometry. Averaging gives that geometry two votes. Ice lowering may be unavailable for many cases.

Use **the volume of connected rock above the 40° surface, divided by slope-unit area**, ranked against matched slopes. Fix the slope boundaries and resolution beforehand. Test ice lowering separately where measured. Keep dry stability exploratory.

## 3. Pass marks

- **Landform A:** I counted approximately 90 Alaskan candidates in `frozen/cases.csv` after conservative date cuts and 1 km spacing, before other exclusions. Twenty-five looks attainable. Seven hits in 25 pass under an ordinary exact binomial interval. Use geographic blocks for uncertainty. Require the upper interval below 25% before dropping.
- **Landform B:** Demanding but meaningful. The earlier history rule achieved 26%, 23% and 34%. Expect considerable uncertainty.
- **Farflow:** Fifteen verified long flows across four regions looks doubtful. Even 13/15 caught gives a 95% interval of roughly 60–98%. Require adequate verified short cases too. A zero estimated gain alone cannot justify dropping. The reach test also needs an interval on improvement.

## 4. Missing measure

**Rock left supporting the slope at its foot.** Measure how deeply the valley cuts into the lower mountainside relative to neighbouring valley walls. I would prioritise this over Culmann height.

## 5. Five-hour cuts

- **Landform:** Cut full 3D rupture searches, rock-specific angles, wet runs and the before/after comparison.
- **Farflow:** Cut speed modelling, the tree and manual sediment mapping. Count independently verifiable outcomes first. If insufficient, deliver the audited inventory and leave the assumed 50% unresolved.
