> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Does the coherence loss seen at Langtang show up before other failures?

24 Dec 2026, track s1slc. Rules, case list and hashes: `code/s1slc/registered_coherence.md`, frozen before any failure-year image was opened.

## Answer
**Not shown.** Neither rule fired in the last pair before any of the failures it could be tried on.
1. **Rule A: not decided.** 0 of 3 usable cases (five needed), two of them near misses.
2. **Rule B: drop.** 0 of 6. As registered, cases stay in its count even where it cannot fire. It needs a usual coherence of 0.71 and none of the six had it, so this rejects the rule, not the sign.
3. **Usually there is nothing to lose.** At 12 of the 21 scars Sentinel-1 sees, normal coherence is already 0.30 to 0.35, the level of fully changed ground (snow, ice, forest, moving debris).
4. Under a looser exploratory rule (E), a loss that is rare on similar slopes appears at 2 of 9 cases, pws_88 and Hitardalur. Hitardalur's result was already published.
5. The sign is blind on about **three quarters** of steep ice-free ground and season. It cannot be a general warning.

## Last pair before failure
| Case | Days before | Usual -> last | Similar places losing as much | A | B |
|---|---|---|---|---|---|
| Dickson, Sep 2023 | 4.2 | 0.71 -> 0.36 | 40 % of 458 | no | no |
| pws_88, Alaska, Aug 2020 | 5.7 or more | 0.53 -> 0.33 | 4 of 234, p 0.021 | **no** | no |
| Hitardalur, Jul 2018 (known before) | 0.4 | 0.71 -> 0.44 | 2 of 150, p 0.020 | **no** | no |
| *Not usable for A:* | | | | | |
| pws_88, second track | 7.7 or more | 0.79 -> 0.39 | 0 of 2,922 | few places | no |
| Ecstall, Sep 2022 | 0.7 | 0.46 -> 0.33 | 10 % | few places | no |
| Piz Cengalo, Aug 2017 | 3.1 | 0.60 -> 0.34 | 33 % | few places | few places |
| Tracy Arm, Aug 2025 | 8.4 | 0.43 -> 0.33 | 16 % | no room | no |
| pws_63, Aug 2020 | 7.7 or more | 0.41 -> 0.32 | 18 % | no room | no |
| Chamar, Oct 2026 (rough outline, not counted) | 7.4 | 0.39 -> 0.55 | rose | no room | no |
| stelias_216, Jun 2019 | 7.7 or more | 0.37 -> 0.38 | rose | no room | few pixels |

- **Dickson shows why the comparison matters:** the scar lost more than Langtang did, but so did 40 % of similar slopes in the same days.
- pws_88 passed Rule A one pair earlier (p 0.004). Only the last pair counts.
- Hitardalur's second track also misses (p 0.014). Without this case: A 0 of 2, B 0 of 5.

**Not usable for A (30).** No suitable image pairs, 7: Xinmo, Villa Santa Lucia, Lucia Glacier, Lamplugh, Iliamna, pws_48, pws_117. Scar hidden or too small, 5: Karrat, Ellsworth, pws_53, pws_62, pws_72.
No coherence to lose, 16: Blatten, Elliot Creek, Chamoli, Brienz, Sedongpu, Baige, Shovi, Fluchthorn, Peters Dome, Matai'an, pws_69, pws_114 (these 12 not run; B could not fire there either) and the four
"no room" above. Too few similar places, 2: Cengalo, Ecstall. No outline or too small: Piz Scerscen, Joffre, Shuicheng, Pedersen Lagoon.

## Ordinary years
| | Rule A | Rule B |
|---|---|---|
| On the scars | 0 of 22 pairs | 0 of 35 pairs |
| Any slope in the scene, per pair | 1.1 % (mark: at most 2 %) | 0.01 % |
| Alarms per 1,000 km2 and pair | 49 | 0.7 |
| Per 1,000 km2 a year, if 12 pairs are usable | about 590 | about 9 |

Rule A meets the 2 % mark by design (it takes the lowest 1 %), yet is far too noisy for a blind scan.

## Blind time
Share of steep (25 deg or more) ice-free ground too incoherent for Rule A, estimated from the seasonal map of Kellndorfer 2022 matched to our products:
| | winter | spring | summer | autumn | all |
|---|---|---|---|---|---|
| Median of 27 scenes | 95 % | 93 % | 59 % | 61 % | 77 % |
| Langtang | 81 % | 86 % | 59 % | 48 % | 69 % |

Rule B: 88 % and 81 % over the year.

## Limits
- I added 10 cases after seeing that most scars have little usual coherence, but before opening failure-year images. Rule E was fixed then too.
- Three usable cases say little either way.
- The outlines of Hitardalur, Dickson and Cengalo are traced from published maps; a 100 m shift moves p at Hitardalur between 0.004 and 0.105.
- 242 of 600 HyP3 credits used.

## Two new sources on Langtang
**UNU brief** (10.53328/INB26KAU001), speed-up of about 2 mm/month2 in the last month: **our data neither support nor refute it.**
- Its end date fits our track 121. There the source rock reads 0.38 in the last pair, near the floor, so the phase is unreliable just where the speed-up is reported.
- Our phase gives 10 +- 11 mm/month2 over the last four pairs: an error five times the reported signal.
- Our offsets give about +0.8 m in that pair, nearly 30 phase cycles, so millimetres cannot be the full motion. The direction (away from the satellite) agrees.

**Carla and others** (10.1007/s10346-026-02886-8): open cracks along the later scar on 11 September 2024. This fits our loss on rock. In mid August 2025 coherence there was still high
(0.70 and 0.80), but 0.11 to 0.15 lower than expected, among the lowest of about 300 similar slopes on both tracks. I saw this afterwards; it is not evidence.

Files: `data/s1slc/coh/` (`case_table.csv`, `results_a.csv`, `results_b.csv`, `results_e.csv`, `scene.csv`, `blind_year.csv`); `figures/s1slc_coherence_cases.png`.
