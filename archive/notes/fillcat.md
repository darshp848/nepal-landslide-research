> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# fillcat: searching the slopes nobody had searched

*This shows where ground looks as if it moves, not where it will fail.*

## Answer

**Partly.** *Corrected; see `pairtest.md`.* All three marks below are met, but the repeat test turned out unable to spot a yearly radar error. Half of the measured speed vanishes in long image pairs, and about half of that loss is shown to be this error. Of 811 "moving" units, **418 pass** the pair test, 178 fail, 215 cannot be told. The "no motion" answers were not retested.

| Mark | Needed | Measured here |
|---|---|---|
| Unsearched ground with a tested answer | 50 % | **62 %** (56 % if only passing units count as moving) |
| Flagged ice-free units flagged again in later years | 50 % | **77 %** (431 of 557; interval 72–82 %) |
| Compared with matched, unflagged units | 5 times | **9 times** (8 %) |

The 9,073 units now read:

| State | Units | Ground |
|---|---|---|
| Moving (flagged) | 811 | 12 % |
| No motion above X | 4,559 | 53 % |
| Searched, not measurable | 3,379 | 32 % |
| Not observable | 314 | 3 % |
| Too small for the grid | 10 | 0 % |

- **Moving** marks the whole unit; the flagged patches cover about 3 % of searched ground. Median speed: 5 cm a year at first, about 2 in long pairs. Ground: 400 rock or soil, 130 debris on ice or rock glacier, 281 cannot tell. Glacier outlines date from 2009–2010, ice cover from 2021.
- **X** is mostly 5 or 10 cm a year. In about half of these units, motion above 20 cm a year could slip through.
- **Two north-eastern blocks are not trustworthy:** 15–16 % of their ground was flagged. Those flags do not count as moving.

States before and after *(original reference outside this export)*

## Is it real?

Pair test *(original reference outside this export)*

- **Half of the speed is in doubt.** Real motion gives the same speed from short and long image pairs. Here long pairs give 0.50 of the short-pair speed, relative to planted motion.
- **Slow motion remains.** In long pairs, 84 % of measurable units still move downslope.
- **Repeating is no proof.** Units that fail the pair test repeat as often (92 %) as those that pass (84 %).
- **Two directions:** of 536 units measured from both, 93 were flagged and 22 by both (6 expected by chance).
- Mapped rock glaciers were flagged 4.9 times as often as other ground (2.8 times over all blocks).

![Earlier tests](../cloud/fillcat/fig2_is_it_real.png)

No find was checked in images or on the ground.

## Change of speed

Of 461 repeating units, **1 sped up and 4 slowed** by more than twice the uncertainty. Luck alone would give 1 to 10 each way. Both periods hold the radar error, so these speeds are too high and the comparison is weak. Unit numbers: `speed_change.csv`.

![Speeds](../cloud/fillcat/fig3_speeds.png)

## Whole mountain ranges?

**Affordable, but only with long pairs included.**

| | Per 1,000 km² above 3,500 m (measured) | High Mountain Asia, 2.6 million km² (scaled) |
|---|---|---|
| Download | 1.7 GB, 2.5 min | 4.3 TB, 4.5 days |
| Computing | 0.08 core-hours | about 220 core-hours |
| Checking finds, 5 min each (guessed) | 8 h | about 22,000 h |

Assumes equal coverage and find density. The pair test needed half as many image pairs again.

## How

Open COMET LiCSAR radar data, 2,425 image pairs, four of seven frames corrected for the known one-pixel fault. Last images: July 2024 (019D), January 2025 (085A), December 2025 (012A), February or December 2025 (121D). Thresholds allowed at most 1 false find per 100 km² in reversed data; 0 to 0.8 occurred. Rules: `frozen.txt`; correction: `amendments.txt`; choices: `notes.md`. We claim no first: [radar mapping of slow slopes in Nepal](https://www.researchgate.net/publication/343455994_InSAR-based_detection_method_for_mapping_and_monitoring_slow-moving_landslides_in_remote_regions_with_steep_and_mountainous_terrain_An_application_to_Nepal) was reported in 2020.

## The slope of 26 August 2026, opened last

**Not flagged.** Its units read "searched, not measurable": too noisy or icy. This search would not have singled it out.

*Contains modified Copernicus Sentinel data 2015–2025, processed by COMET LiCSAR.*
