> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Does the rock standing above a stable surface pick out slopes that collapse?

**No. It adds nothing detectable beyond slope, height, ice and earlier collapses, so by the fixed marks it is dropped.** Landform as such may still matter. Research, not a hazard map.

*[M] measured here, [R] reported by others, [G] guessed.*

## What was asked
For each collapse I measured the rock standing above an imagined 40-degree surface, from heights measured **before** it fell, and compared it with about 50 nearby slopes alike in steepness, height, facing, rock, ice and distance to the nearest earlier collapse.

| Fixed mark | Result [M] |
|---|---|
| **A.** 25 % of collapses stand out above 95 % of their like slopes | **Drop.** 2 of 83 = 2.4 % (0 to 5.4); luck gives 5.9 % |
| **Decoy check.** At most 8 % of ordinary slopes stand out | **Passed.** 14 of 200 = 7.0 % |
| **B.** Top 5 % of ground holds 30 % of collapses in every unseen region, and the score improves the list | **Not reached.** See below |

![Test A](../cloud/landform/fig1_testA.png)

- **First failures:** 1 of 51. **Repeat failures:** 1 of 32. **Matched on rock and ice only:** 3 of 83 [M].
- **Direction:** collapsed slopes held, if anything, slightly less such rock. The median collapse beat 44 % of its like slopes (34 to 53) [M].
- **Named secondary scores:** ice lowering at the foot 0 of 73, valley cut 3 of 81 [M]. The ice test is weak: whole-glacier averages only.
- **A mild signal could hide:** had collapses held twice the rock measured, only 18 % would have stood out; three times, 41 % [M].

## Does it improve a short list?
No sign of it. Collapses inside the top 5 % [M]:

| Unseen region | (1) Distance to earlier collapse | (2) That plus the score | (3) Old model |
|---|---|---|---|
| Saint Elias, 31 | 15 (48 %) | 14 (45 %) | 0 |
| Glacier Bay, 22 | 4 (18 %) | 3 (14 %) | 2 (9 %) |
| Chugach, 30 | 6 (20 %) | 6 (20 %) | 1 (3 %) |

Gain of (2) over (1): -2.6 points (-8.3 to +1.7). With so few events a small gain stays **undecided**. The old model ran without permafrost and thinning (not in the packet for the ground).

## Cases lost
Of 407 surveyed collapses, 267 have no surely older heights. Another 25 of Glacier Bay's 51 candidates fall in gaps of the shuttle map. These 292 are **missing, not quiet**. 31 are repeats, 1 had too few like slopes, none coincided with strong shaking. Reasons: `case_table.csv`.

![Lost cases](../cloud/landform/fig2_lost.png)

## Asia, and the two 2026 collapses
- **Asia, apart:** 1 of 17 stands out [M]. Ten of 29 fall in gaps.
- **Langtang Lirung** beat 66 % of its like slopes, **Chamar** 76 %: neither stands out [M]. Against slopes matched on ice only: 96 and 94 %, because both were very steep. Positions are reported [R], areas rough [G]. The shuttle map has gaps at both, so Copernicus heights were used.

## How this can be wrong
- **Heights north of 60 degrees are patchy.** Only 9 of 61 patches are mainly TanDEM-X; the rest lean on ASTER fills, which end in 2013 [R] but may blur a real signal.
- **Ice thickness is modelled.** Masking ice instead gave 4 of 83 [M].
- **90 m cells** miss cracks and rock structure; all marks rest on Alaska only.
- **Not settled:** heights before against after (only 3 cases had both). **Not done:** slope units, 3D stability.

Choices and departures: `notes.md`.

## Who did this before
- Blöthe 2015 introduced the measure: large Himalayan landslides sit where it peaks, along inner gorges [R].
- Liu 2021 found 71 % of 4,430 Tibetan landslides on such ground [R], but heights often postdate the slide.
- Jones 2021 found Nepal's 2017 landslides *less* common at higher values [R].
- Bessette-Kirton 2020 showed that Saint Elias slopes fail repeatedly [R].

A short search found no earlier test with older heights and matched slopes. DOIs, checked against titles: `sources.md`.
