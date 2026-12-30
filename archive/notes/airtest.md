> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# airtest: is the remaining motion only air?

## Answer

**No sign of it. By your marks, REMAINING MOTION HOLDS.**

| Mark | Needed | Measured |
|---|---|---|
| Speed of patches below ÷ above their surroundings | 0.6, same sign | **1.08** (0.93–1.44) |
| Units that survive leaving out any year | 60 % | **84 %** (195 of 233) |

![Air test](../cloud/airtest/fig5_airtest.png)

## 1. Height

| Patch | Units | Median speed, cm a year | Quiet patches |
|---|---|---|---|
| Above | 185 | 2.4 (2.2–2.6) | 0.2 |
| Level | 29 | 2.7 (2.4–3.0) | 0.1 |
| Below | 19 | 2.6 (2.3–3.4) | 0.1 |

Speed does not grow with height; it falls very slightly (rank correlation -0.14, range -0.27 to -0.003). In quiet patches, height changes the speed along the slope by at most 0.06 cm a year per 100 m.

## 2. One season

All 233 can be measured and still move downslope, 226 clearly. That is almost all May–October. For November–April only 13 can be measured; 9 are clear.

## 3. One year left out

195 survive; 38 do not. No single year carries the result.

## Limits

- The 233 were chosen for moving downslope, so their sign could not flip. All 415 units of the 811 measured on long pairs, chosen without that rule, give 1.11 (0.90–1.37); 67 % survive.
- Four in five flagged patches lie above their surroundings, against half of quiet ones. I cannot explain that.
- Only height-linked air was tested. Summer snow, soil or plant effects remain possible.

`states.csv`, column `airtest`: 195 pass, 38 fail. Rules were hashed first.
