> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Fast movers: can open Sentinel-1 data flag "something here moves too fast to measure"?

## Answer

**Partly.** In planted tests, yes. On real failures, only for slopes that had recently sped up.

- **Planted motion, five regions not used for tuning, one false find per 100 km² for each detector:** the new detector found **66 %** of fast slopes (0.5–10 m/yr, 0.25–2 km²). The standard method, emulated with our own unwrapping, found **11 %**.
- **Real slopes, frozen detector:** it found **1 of 7** testable slopes, Elliot Creek 2020, from 82 days before failure. The standard product missed it. A second hit, Achoma 2020, was marginal and fell outside my testability rule.
- **Two of four pass marks failed outright, one failed on its first half and one passed.** This is not a warning system.
- **Tsangbu Ri was never flagged** in 2016–2023. Its score peaked in 2018 on both tracks.

## 1. What is lost (computed)

Slopes above these line-of-sight speeds lose cycles in one pair:

| Pair | C band, rigid block | C band, smooth bowl (0.1 to 2 km²) | L band, rigid block | L band, smooth bowl |
|---|---|---|---|---|
| 6 days | 0.84 m/yr | 0.8 to 3.5 | 3.6 m/yr | 4.2 to 19 |
| 12 days | **0.42 m/yr** | 0.4 to 1.8 | **1.8 m/yr** | 2.1 to 9.4 |
| 24 days | 0.21 m/yr | 0.2 to 0.9 | 0.9 m/yr | 1.1 to 4.7 |

- A rigid block looks **still** at whole cycles: every 0.84 m/yr (C band, 12 days).
- Pixel tracking over 90 days starts near 2.4 m/yr, if its error is 0.2 m (assumed). If motion began 12 days ago, it starts near 18 m/yr. The blind zone lies between (Figure 1).
- The 55 cm reported from NISAR is 4.6 L-band cycles, so the standard product could easily have lost it.

![Blind zone](../cloud/fastmovers/fastmovers_all/fig1_blind_zone.png)

## 2. Detectors, and who published them first

| Detector | Mean planted recall, development | Prior work |
|---|---|---|
| Phase-gradient stack | 15 % | [Fu et al. 2022](https://www.frontiersin.org/articles/10.3389/fenvs.2022.963322/full) |
| Local fringe rate | 24 % | wrapped-phase networks: [MB-Net 2024](https://doaj.org/article/ad3fdba0cfc7486aacb267954e716430), [YOLO 2026](https://egusphere.copernicus.org/preprints/2026/egusphere-2026-4523/) |
| Loop-closure misfit | 1 % | |
| Coherence lost only in long pairs | 3 % | |
| Coherence hole, new this year | 34 % | coherence ratio: [Jacquemart & Tiampo](https://nhess.copernicus.org/preprints/nhess-2020-227/nhess-2020-227.pdf) (Mud Creek), [Dini et al. 2026](https://nhess.copernicus.org/articles/26/863/2026/) (Achoma) |
| Block phase offset against its ring | 29 % | related: [Agliardi et al. 2025](https://meetingorganizer.copernicus.org/EGU25/EGU25-7357.html) |
| **Offset + new hole (chosen)** | **52 %** | this combination |
| Standard method, our own unwrapping | 12 % | |

Loop closure fails for a simple reason: wrapped phase closes whatever the speed. The parts are published. Dini et al. say large-scale testing without known locations is still needed; that test is what I add. My literature check was short, so I claim no novelty for the method.

## 3. Method

1. Unfiltered wrapped phase, coherence and unwrapped phase from COMET LiCSAR, 40 × 40 km windows, 120 days of pairs up to 60 days long.
2. Usable ground: slope ≥ 20°, visible, |sensitivity| ≥ 0.2, under half trees or ice.
3. Planted motion includes phase spread within each cell and 10 % random internal strain. Using 3 % or 20 % changed recall by 3 points or less.
4. **Baseline.** Published unwrapped phase cannot contain planted motion. So in every planted test the "standard" result comes from our own unwrapping (Goldstein filter, SNAPHU) of the same pairs. On one unplanted pair it differed from the published phase by whole cycles on 6 % of pixels. Real slopes (section 6) use the published product.
5. Development: Langtang (three tracks, failed slope blanked), Siguniang, Dolomites; 1,770 km², 1,600 plantings. Then frozen.

**Data fault.** The archive labels one grid in two ways. In 19 of 36 stacks some pairs, or only their unwrapped phase, sat one 100 m pixel off. I found this after scoring four sites, corrected it, voided those scores and repeated everything under the same rules. The second freeze is therefore not fully blind. The earlier `insar.md` analysis used the same archive and should be checked for this (not checked here).

## 4. Pass marks

| Test | Needed | Result | |
|---|---|---|---|
| P1 planted, 1 km², 1–5 m/yr, frozen threshold | ≥ 50 %, and 20 points above standard | 30 % (21–42), standard (our unwrapping) 3 % | **Fail** on level |
| P2 false finds elsewhere | ≤ 2 per 100 km² | median 0.3 | Pass |
| P3 real slopes | half found, p < 0.05 | 1 of 7, p = 0.07 | **Fail** |
| P4 found by new, missed by standard | ≥ 2 | 1 (plus Achoma outside the rule) | **Fail** |

The threshold does not carry well between regions. Set region by region, P1 recall is 62 % (50–73) against 9 % (3–24). One frame with only six short pairs (Joffre, 064A) gave 20 false finds per 100 km².

## 5. What it adds at the same false-find rate

![Planted motion](../cloud/fastmovers/fastmovers_all/fig2_planted.png)

"Standard" here means our own unwrapping (section 3).

- Of 230 fast plantings scored by both: 140 found only by the new detector, 2 only by the standard one, 24 by both, 64 by neither.
- **It needs a change.** It found 90 % of slopes that were still a year earlier, 45 % of those equally fast then.
- **It complements, not replaces.** At 0.1 m/yr (0.5–2 km²) the standard product finds 64 %, the new one 9 %.
- Decoys: the same places without planting gave 0 %. In forested Brienz, the standard product at its frozen threshold gave 40 downhill and 41 uphill finds per 100 km², so there it is noise.

## 6. Real slopes, earlier data only

![Known slopes](../cloud/fastmovers/fastmovers_all/fig3_real_slopes.png)

| Slope | Reported motion before failure | New (1 = alarm) | Rank among matched slopes |
|---|---|---|---|
| Elliot Creek 2020 | [sped up in summer 2020](https://www.orica.com/resource-hub/case-study/2022/landslide-at-elliot-lake-british-columbia-canada) | **1.70** | 100 % |
| Achoma 2020 * | [up to 1.1 m/yr; coherence fell from March 2020](https://nhess.copernicus.org/articles/26/863/2026/) | **1.17** | 100 % |
| Brienz 2023 | [1 to 4 m/day in the last days](https://nhess.copernicus.org/articles/24/3833/2024/) | 0.84 | 97 % |
| Moosfluh 2017, did not fail | [up to 80 cm/day in 2016](https://www.mdpi.com/2072-4292/10/5/672) | 0.47 | 97 % |
| Baige 2018 | [about 60 m, 2007–2018](https://smu.edu/lyle/departments/cee/faculty/-/media/7CDCC1BE4D18401B9665D96975EACDD9.ashx) | 0.45 | 87 % |
| Joffre Peak 2019 | not found | 0.30 | 21 % |
| Xinmo 2017 | [27 mm/yr](https://link.springer.com/article/10.1007/s10346-017-0915-7), too slow for this test | 0.26 | 45 % |
| Chamoli 2021 * | [over 10 m in 5 years](https://nhess.copernicus.org/articles/22/3309/2022/) | 0.26 | 21 % |
| Pizzo Cengalo 2017 | [few cm/yr, then faster](https://meetingorganizer.copernicus.org/EGU2018/EGU2018-14700.pdf?pdf) | 0.22 | 22 % |

\* Under 25 % usable ground: Achoma too gentle, Chamoli icy. Mud Creek had none (wrong viewing angle). Blatten's archive ends nine months early: 0.29, no flag.

**Elliot Creek** was flagged in all seven windows ending 82 to 10 days before failure. The alarm peaks inside the true scar, but 4 of its 14 cells lie outside it (Figure 4). My outline was about 550 m off. **Achoma** crossed the level only in the test window; sliding windows peaked at 0.93.

Elliot Creek *(original reference outside this export)*

**Why others were missed (after the fact).** Baige had been fast for years: its coherence was already 21 % of its surroundings a year earlier, so nothing changed. At equal false finds per frame, the phase offset alone finds 3 of 7 (Brienz, Elliot Creek, Moosfluh; 0.04 expected by chance), the standard product 1 (Cengalo). That is one of seven variants I looked at, so it needs a fresh test.

## 7. Tsangbu Ri, opened last

Tsangbu Ri *(original reference outside this export)*

No year reached the alarm level. Summer 2018 scored highest on both tracks (0.73 and 0.84; above 99.7 % and 100 % of 300 matched slopes). This fits Jacquemart naming 2018 as a year of motion, but `insar.md` measured 2018 as the slowest summer. Motion too fast for the standard product could explain both (inferred). It is one peak among 15 looks, and shared snow or weather is not excluded. LiCSAR stops before 2026, so the final weeks remain untested.

## 8. Carrying it to NISAR (computed, no data opened)

1. Take single-look images: the unwrapped product covers only [the main band](https://nisar-docs.asf.alaska.edu/gunw/).
2. Form both bands' interferograms, average over each candidate slope and over its ring.
3. The phase difference between bands repeats every 2.8 m of motion, so it gives a coarse, unambiguous value. It then picks the right 11.9 cm cycle of the main band.
4. Test on planted motion and stable slopes first.

| Coherence | 0.1 km² | 0.25 km² | 0.5 km² |
|---|---|---|---|
| 0.3 | 64 % | 85 % | 96 % |
| 0.5 | 91 % | 99 % | 100 % |

*Chance of picking the right cycle, assuming a 5 MHz second band and noise-only errors.*

## Limits

- Few real cases; most source outlines are good to a few hundred metres.
- Speeds are line of sight and assumed steady.
- A flag means "changed and moving", never "about to fail".
- Forest, snow and ice remove much of the ground.

## Next step

Freeze a two-part rule (phase offset alone, plus offset with new hole), with the threshold set per frame. Test it on slopes not used here, then on full-resolution Sentinel-1 of Tsangbu Ri for 2025–2026.

*Contains modified Copernicus Sentinel data 2015–2024, processed by COMET LiCSAR. Copernicus DEM GLO-30; ESA WorldCover 2021.*
