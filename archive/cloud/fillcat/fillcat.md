> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# fillcat: searching the slopes nobody had searched

*This shows where ground looks as if it moves, not where it will fail.*

## Answer

**Yes, for about six tenths of the ground.** By the marks fixed beforehand, the result is **useful as a catalogue**.

| Mark | Needed | Measured here |
|---|---|---|
| Unsearched ground with a tested answer | 50 % | **62 %** (76 % above settlements) |
| Flagged ice-free units flagged again in later years | 50 % | **77 %** (431 of 557; interval 72–82 %) |
| Compared with matched, unflagged units | 5 times | **9 times** (8 %) |

All ten blocks were searched. The 9,073 units now read:

| State | Units | Ground |
|---|---|---|
| Moving | 811 | 12 % |
| No motion above X | 4,559 | 53 % |
| Searched, not measurable | 3,379 | 32 % |
| Not observable | 314 | 3 % |
| Too small for the grid | 10 | 0 % |

- **Moving** marks the whole unit; the flagged patches cover about 3 % of searched ground. Median speed: 5 cm a year. Ground: 400 rock or soil, 130 debris on ice or rock glacier, 281 cannot tell. Glacier outlines date from 2009–2010, ice cover from 2021.
- **X** is mostly 5 or 10 cm a year. In about half of these units, motion above 20 cm a year could slip through.
- **Not measurable** is mostly ice and snow (22 % of ground).
- **Two north-eastern blocks are not trustworthy:** 15–16 % of their ground was flagged. Those flags do not count as moving. Without these blocks the tested share is 57 %.

States before and after *(original reference outside this export)*

## Is it real?

![Tests](fig2_is_it_real.png)

*a: ice-free units, 95 % intervals. b: ground summed over looks.*

- **It repeats,** with similar speeds (rank correlation 0.90). Over all blocks: 74 %, 5 times the matched share. Of 21 reversed-sign (false) finds, 4 repeated.
- **It points downslope both ways.** A one-signed radar error would look uphill on slopes facing the satellite. There, 1.2 % of ground looked downslope, none uphill. This later check covers only 5 % of the ground.
- **Two directions:** of 536 units measured from both, 93 were flagged and 22 by both (6 expected by chance).
- Mapped rock glaciers, known to creep, were flagged 4.9 times as often as other ground in trustworthy blocks (2.8 times over all blocks).

An error tied to the slope itself, such as snow or soil moisture, could still repeat. No find was checked in images or on the ground.

## Change of speed

Of 461 repeating units, **1 sped up and 4 slowed** by more than twice the uncertainty. Luck alone would give 1 to 10 each way. The typical smallest visible change is 2.2 cm a year. Unit numbers: `speed_change.csv`.

![Speeds](fig3_speeds.png)

## Whole mountain ranges?

**Yes; checking is the limit, not computing.**

| | Per 1,000 km² above 3,500 m (measured) | High Mountain Asia, 2.6 million km² (scaled) |
|---|---|---|
| Download | 1.7 GB, 2.5 min | 4.3 TB, 4.5 days |
| Computing | 0.08 core-hours | about 220 core-hours |
| Checking finds, 5 min each (guessed) | 8 h | about 22,000 h |

Assumes equal coverage and find density everywhere.

## How

Open COMET LiCSAR radar data, 2,425 image pairs, four of seven frames corrected for the known one-pixel fault. Last images: July 2024 (019D), January 2025 (085A), December 2025 (012A), February or December 2025 (121D). Thresholds allowed at most 1 false find per 100 km² in reversed data; 0 to 0.8 occurred. Rules: `frozen.txt`; one correction before any result: `amendments.txt`; other choices: `notes.md`. We claim no first: [radar mapping of slow slopes in Nepal](https://www.researchgate.net/publication/343455994_InSAR-based_detection_method_for_mapping_and_monitoring_slow-moving_landslides_in_remote_regions_with_steep_and_mountainous_terrain_An_application_to_Nepal) was reported in 2020.

## The slope of 26 August 2026, opened last

**Not flagged.** Its units read "searched, not measurable": too noisy or icy. This search would not have singled it out, and its radar images end before 2026.

*Contains modified Copernicus Sentinel data 2015–2025, processed by COMET LiCSAR.*
