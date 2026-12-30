> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Can the shape of the valley tell which collapses become long floods?

**Undecided. Do not use the path model for warnings.** It misses your false-alarm limit, and what it learned is mostly "this is not Alaska". "Half become long flows" has no support either, but nothing solid replaces it for the Himalaya.

M = measured here, R = reported, G = guessed.

## The count was tight
Cases and outcomes were hashed before any height data were opened (`frozen.txt`).

| | Needed | Found (M) |
|---|---|---|
| Long flows | 15 from 4 regions | **15 from 6** |
| Short runs | 25 | **392** (339 Alaskan surveys) |

- The minimum is met exactly. Two of the 15 are weak: Villa Santa Lucía 2017 (about 10 km) and Cowee Creek 2016 (distance from a blog). Without them there are 13, **too few**, so still "undecided".
- Corrected after the results: Huascarán 1962 is out, as no list I could open calls it rock. The verdict is unchanged.
- Only flows that began within a day count. Six later or undated dam-break floods are left out; with them there are 21. Fourteen more cases are "cannot tell".
- Two lists were not seen: Kharismalatri's (Springer's server was down throughout) and Schneider's (closed; I used a similar one in a Zurich thesis).

![Cases](../cloud/farflow/fig1_cases.png)

## Result on unseen regions

| Long flows caught at 40 % false alarms (M) | All cases | Without Alaskan surveys |
|---|---|---|
| Path model | 87 % (67–100) | **36 %** (13–80) |
| Size and fall height | 73 % (47–93) | 40 % |
| Name of the list | 12 % | 37 % |

- **False alarms:** with the threshold set on the other regions, the model called 63 % of short runs long. Outside the surveys it was 87 %, including every one in the Himalaya and the Alps.
- **Gain over size and fall height:** 13 points (−13 to +40), so neither "useful" nor "drop".
- **Unstable:** dropping the two weak cases lifts the catch to 100 %, with 13 cases.
- **Trap 1 is real.** Without the Alaskan surveys the model is no better than chance (40 %). It mostly chose narrow valleys, large size and little ice; Alaska's paths are nearly all ice.
- Weak lead, noticed afterwards: outside the surveys, long flows had narrower valleys (660 m against 1,140 m).

Scores *(original reference outside this export)*

## Published limits as they stand
"Below 60 degrees and steeper than 10" caught **0 of 15** long flows (M). The angle alone caught 13, but called 81 % of short runs long. The authors measured slope differently, so this is not a like-for-like test.

![Limits](../cloud/farflow/fig3_thresholds.png)

## Instead of "half"
- **Alaskan coast, complete surveys (M):** 0 of 339 mapped collapses whose path reaches a river; at most 1.1 %. Over 2 km²: 0 of 15, at most 22 %. Entering an ice-free valley: 0 of 19, at most 18 %.
- These surveys mapped debris, so a watery flood could have been missed. **Do not carry this over to Nepal.**
- **High Mountain Asia:** the data cannot give it. "Half" counts any follow-on process, including dams and short debris flows. Of 34 cases checked from that list, 3 were long, 19 short, 12 unclear.
- For the flood model I would run both 10 % and 45 % (G: 3 of 34, and 15 of 34 if every unclear case was long).

## The 2026 events, reported last
Both became long (R: over 100 km; 63 km after a brief dam). The model calls both long (M), as it does most cases outside Alaska. The published rule says "flow" for Chamar and nothing clear for Langtang Lirung.

## Limits
- Heights are from before the event for only 12 long and 116 short cases.
- The predicted path passed within 500 m of the mapped end in 90 % of St Elias cases (M).
- Survey volumes are estimated from area (G). Many short cases were checked only to the debris end.

## Done before
Zhong 2024 modelled follow-on processes in Asia, but with the real path length, which gives the outcome away. Kharismalatri 2025 set the limits. Mitchell 2020 (10.3389/feart.2020.543937) estimated the reach of such flows from volume and terrain. Two literature searches found no earlier test on unseen regions.

## Next step
Get Kharismalatri's Table S1 (64 debris flows); it could settle the count. So would more checked short runs outside Alaska.

Sources per case are in `cases.csv`; the DOIs were checked against their titles.
