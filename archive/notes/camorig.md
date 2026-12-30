> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Original slope-camera version on the 8 new scenes

**The original does not pass: it misses M1 at 3 km (16 of 19 shifts found, 84.2 %; 90 % needed).** It passes every other mark. All 8 runs finished, and no code, setting or mark was changed.

| Mark | 2 km (scenes 0, 2, 4, 6) | 3 km (scenes 1, 3, 5, 7) | Passed? |
|---|---|---|---|
| M1: 5 cm shifts found within 24 h, at least 90 % | 17 of 18 (94.4 %) | 16 of 19 (84.2 %) | 2 km **yes**, 3 km **no** |
| M2: at most 1 false MOVED episode in each run | 0, 0, 0, 0 | 0, 1, 1, 1 | **yes** |
| M3: at least 95 % of hidden pictures called CANNOT SEE | 554 of 554 (100 %) | 581 of 581 (100 %) | **yes** |
| M4: scatter of still zones at 2 km at most 5 cm | 0.67 cm (worst zone 0.95) | 1.42 cm (worst 1.68), not judged | **yes** |

Not marks: with blind days included, 18 of 20 shifts were found at 2 km and 16 of 20 at 3 km. Clear pictures wrongly called CANNOT SEE: 56 of 648 at 2 km (8.6 %) and 15 of 581 at 3 km (2.6 %).

## Every false MOVED episode
Days run from 0 to 29 and zones from 0 to 29, as in the software.

| Scene | When | Zone | Pictures | Largest false shift |
|---|---|---|---|---|
| 3 (3 km) | day 10, 10:00 | 15 | 1 | 3.3 cm |
| 5 (3 km) | day 12, 07:00 to 08:00 | 1 | 2 | 3.9 cm |
| 7 (3 km) | day 20, 14:00 to day 21, 08:00 | 23 | 4 | 3.1 cm |

## Missed shifts that count
Scene 2, day 12 (2 km); scene 3, day 12; scene 5, day 16; scene 7, day 16 (all 3 km). Each had only 3 or 4 usable pictures, all within 6 hours of the shift; after that, cloud hid the slope until the 24 hours were over.

## What can be compared with the new version
- **M1 to M4: yes**, if the other session used the same 8 seeds and the new `score.py`. The simulator and the settings are the same in both versions.
- **The new `score.py` reads the original's output without trouble.** The raw json holds what the new hit rule needs. The old and new rules give the same M1, M2, M3 and M4 numbers here.
- **Rounding:** the original saves the hidden share and snow to 3 decimals. I recomputed them unrounded. No mark changed. For clear pictures at 2 km, use 56 of 648 against the new version; `score.py` prints 55 of 647 because of the rounding.
- **Not comparable:** the older table in `results/version2_judging.md`. It came from other seeds.
- **Check library versions:** these runs used numpy 2.5.3, scipy 1.18.1 and OpenCV 5.0.0. I do not know what the other session used; other versions could change close calls.
- **Small numbers:** one shift is worth about 5 points. At 3 km the mark needed 18 of 19, so the original was 2 short.

Checks: seeds 231425060 and 169661653 matched. The reviewer's own `check_judging.py` gave the same counts for M1 to M3 and the same middle scatter.
