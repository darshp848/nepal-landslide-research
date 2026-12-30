> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# pairtest: is the motion real, or an error of short radar pairs?

## Answer

**Partly. Half of the measured speed vanishes in long pairs; slow downslope motion remains.** The closure test ties about a quarter of the speed to short-pair error. My repeat test could not see it.

| Mark | HOLDS needs | Measured |
|---|---|---|
| Long/short speed, relative to planted motion | 0.7 | **0.50** (0.46–0.53) |
| Units still moving downslope in long pairs | 60 % | **84 %** (303 of 361) |

Flagged units slow from 4.1 to 2.0 cm a year; planted motion hardly changes (4.1 to 3.9). This covers the 372 slower units. 255 were too fast to measure this way.

Pair test *(original reference outside this export)*

## The 811 units

| | Units | Of which on 72–96 day pairs |
|---|---|---|
| Passes | **418** | 233 |
| Fails | **178** | 143 |
| Cannot tell | **215** | 39 |

The 185 passes that rest on 36–60 day pairs are weak: see "added later". A pass means motion is likely, not that its speed is right. In `states.csv`, `in_811` marks these rows.

## Closure

Over the same dates, short pairs add up to 1.5 cm a year more downslope motion than long ones in flagged units (1.2–1.8), and 0.1 in quiet ones. In the 372 units it is 1.1, about half of the slowdown. The rest is unexplained; uneven motion is possible.

## Splits (long/short, relative to planted)

- **Facing:** north 0.55, south 0.46.
- **Ground:** rock or soil 0.51, debris or rock glacier 0.37, cannot tell 0.59.
- **Season:** May–October 0.53. November–April 0.94, but only 19 units in one frame.
- **Your strongest group:** I count 51 units, not 50 (49 of the 811). 31 were measurable: 0.48, and all still move downslope. Of the 51, 25 pass, 19 fail, 7 cannot tell.

## Repeating proved nothing here

Units that fail repeated in 92 % of cases, units that pass in 84 %. The error comes back every year.

## Added later (changes no mark)

- **Pairs of 100–200 days** (82 units, two eastern frames): 1.7 cm a year against 1.8 in 72–96 days. The speed levels off, so the rest is probably real.
- **Faster units** (238, wrapping allowed for): ratio only about 0.3. The fastest finds are the least reliable.

## Rebuilding 431 of 557

`states.csv` lacked the columns; they are there now. Keep rows with `ice_free`, both `block_trustworthy_to_2019` and `block_trustworthy_from_2020`, values in `X_to_2019_cm_per_yr` and `X_from_2020_cm_per_yr`, and `flagged_to_2019`: 557. With `flagged_from_2020`: 431.

Rules were hashed first: `pairtest_rules.txt`, `pairtest_rules.sha256`.
