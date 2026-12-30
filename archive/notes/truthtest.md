> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# truthtest: how good is the long-pair test?

## Answer

**Half answered. Few finds of the kind that uphill sliding reveals get through: about 1 in 100. Whether the test keeps slopes that truly move is still unknown: part B was not run.**

The radar archive refused one request (403) while I was still building the slope list. By your rule I stopped there. No radar pair of any listed slope was opened, so part B has no mark.

![Truth test](../cloud/truthtest/fig6_truthtest.png)

## Part A: uphill finds, counted like the 811

| Step | Uphill | Downhill | Implied false share (95 % range) |
|---|---|---|---|
| Flagged | 17 | 811 | 2.1 % (1.1–3.3) |
| Measured on 72–96 day pairs | 9 | 415 | |
| Pass on 72–96 day pairs | 3 | 233 | **1.3 % (0–3.0)** |
| Also survive any year left out | 2 | 195 | **1.0 % (0–2.7)** |

Ice-free ground only: 2 against 198 (1.0 %, 0–2.7) and 2 against 168 (1.2 %, 0–3.1). All blocks and all units: 20 uphill units go in, 4 pass, 2 survive.

**These shares are lower limits.**

- Errors that always point downhill, such as phase bias or seasonal effects, are not caught here.
- The search thresholds were set on these same uphill finds, which keeps them few.

**The long-pair test is a weak filter by itself.** It passes 3 of 9 measured uphill units, against 233 of 415 downhill ones. The low share comes mostly from the search thresholds. Nine units are too few for a firm rate.

**A sign of a downhill error (check added later).** On 829 quiet patches, where nothing was flagged, the long pairs show clear downhill motion in 12.1 % (9.5–14.8) and clear uphill motion in 3.7 % (2.4–5.4). Real slow creep or a downhill error could cause this. Most of these patches still fail the whole pass rule, because they are far too slow: 22 of 829 pass. If all 415 units were as still as quiet ground, about 11 would pass by themselves. That is 4.7 % (2.4–7.3) of the 233, above the 1.3 %.

## Part B: real slopes

I fixed a list of 7 slopes from surveys, GNSS and papers, at 5 separate places in the Alps and Apennines. That is below your minimum of 8, so it would have been "too few" even without the refusal. `truthtest_slopes.csv` gives sources and measured speeds; the radar columns are empty.

Most surveyed rock glaciers fell out because they are too small for 100 m cells, face the wrong way or move too fast. The ready inventories were downloaded but not tested.

**So this test cannot say whether 2 cm a year in Nepal is too low.**
