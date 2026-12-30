> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Results

Written by `replay/report.py`; do not edit by hand. Marks: [PASS_MARKS.md](PASS_MARKS.md), set before the first result.

**The replay checks the code, not the idea.** The recordings are few, many come from one volcano, and most collapses are known because instruments heard them. Whether the rule is any good is for the study `valleyhead`.

## Pass marks

| Mark | Result | |
|---|---|---|
| M1 C and Python decide alike, within 1 s | **passed** | 53 event recordings and 10 background months, 451 alarms, largest difference 1 s |
| M2 Thirty days of real noise: no crash, no stuck state, no lost sign of life | **passed** | 10 months at 7 stations, 1 of them with memory and overflow checks. Longest time between signs of life 604.7 s (limit 605), longest time without a decision 1.99 s (limit 3), longest episode 900 s (limit 900) |
| M3 Message has left within 5 s | **passed** | Worst 4.4 s in 1,000 trials with others talking 20 % of the time; worst 3.0 s in 444 replayed alarms |
| M4 At least 20 % of program and working memory free | **passed** | 80 % and 57 % free, **with a guessed allowance** for the hardware layer that nobody has written |
| M5 Fourteen days without sun at -20 C | **passed** | 1560 days by calculation, with cells that are not recharged |

## Collapses

**11 of 16 raised an alarm at the first station** (69%, 95 % interval 41% to 89%, which treats them as independent; 8 of the 16 are from one volcano). Without the records with a flat top: 9 of 14. With either of two stations: 13. 5 more had no usable open record.

Time: seconds from the listed start, which can be wrong by a minute. *Decision*: seconds from the first loud second to the alarm. *Flat top*: share of samples at the recorder's limit in the loudest 10 s; above about 15 % the recorder was probably overloaded and the signal looks longer than it was.

| Collapse | Million m3 | Station, km | Alarm | Decision, s | Peak, um/s | Times usual | Flat top | Second station | Seconds shifted |
|---|---|---|---|---|---|---|---|---|---|
| Iliamna, Red Glacier 2003-07-25 | 16.0 | AV.IVS, 2.2 | +17 s | 41 | 3.8 | 68 | 28% | AV.INE, 3.6 km: +19 s | same |
| Iliamna, Umbrella Glacier 2004-02-09 | 3.5 | AV.IVS, 2.0 | missed | - | 2.7 | 10 | 3% | AV.INE, 4.0 km: +41 s | same |
| Iliamna, Lateral Glacier 2004-09-10 | 5.0 | AV.INE, 2.8 | missed | - | 0.16 | 7 | 0% | AV.IVS, 3.1 km: +41 s | same |
| Mount Steller 2005-09-14 | 50.0 | XZ.KHIT, 12.0 | +56 s | 50 | 91 | 3844 | 1% | - | same |
| Iliamna 2013-02-02 | 5.6 | AV.IVE, 1.0 | +104 s | 36 | 8.1 | 209 | 56% | AV.IVS, 3.3 km: missed | same |
| Bingham Canyon pit 2013-04-11 | 30.0 | UU.NOQ, 13.6 | +27 s | 15 | 4 | 102 | 1% | - | same |
| Bingham Canyon pit 2013-04-11 | 22.0 | UU.NOQ, 13.6 | +57 s | 18 | 4.2 | 108 | 1% | - | same |
| Oso 2014-03-22 | 8.3 | TA.B05D, 18.1 | missed | - | 0.15 | 5 | 1% | - | same |
| Askja Caldera 2014-07-21 | 20.0 | Z7.MOFO, 3.5 | +23 s | 18 | 8.3 | 240 | 0% | Z7.ASK, 4.8 km: +25 s | same |
| Taan Fjord 2015-10-18 | 76.0 | AK.RKAV, 16.7 | missed | - | 0.78 | 30 | 1% | - | same |
| Iliamna, Red Glacier 2016-05-22 | 16.0 | AV.ILSW, 6.2 | +66 s | 62 | 2.5 | 105 | 1% | AV.IVE, 3.4 km: missed | same |
| Iliamna, Red Glacier 2018-07-11 | 2.46 | AV.IVE, 3.8 | missed | - | 0.031 | 1 | 0% | AV.ILW, 4.5 km: missed | same |
| Iliamna, Red Glacier 2019-06-21 | 11.0 | AV.ILSW, 6.4 | +35 s | 63 | 3.7 | 156 | 1% | AV.ILS, 8.0 km: -18 s | same |
| Iliamna, Red Glacier 2023-06-06 | 12.0 | AV.ILNE, 3.4 | +89 s | 36 | 9.6 | 376 | 0% | AV.IVE, 3.6 km: +93 s | same |
| Blatten, Switzerland 2025-05-28 | 9.57 | CH.LAUCH, 5.8 | +53 s | 25 | 61 | 2447 | 0% | - | same |
| St Elias Mountains (USGS ak023brp07sr) 2023-09-13 | ? | YG.SE9, 11.2 | +39 s | 24 | 46 | 1351 | 1% | YG.SE14, 12.0 km: +38 s | same |

No usable record: Hsiaolin 2009-08-08 (TW.TPUB no data); Butangbunasi / Fuxing 2009-08-10 (TW.TPUB no data); Hubbard Glacier 2012-05-21 (XZ.BCP no data); Taoyuan (near Butangbunasi) 2009-08-09 (TW.TPUB no data); Piz Scerscen 2024-04-14 (CH.BERNI gaps: 27% of the day before, 0% of the event, CH.BERNI gaps: 27% of the day before, 0% of the event).

### Two stations, both records through two linked stations

**They agreed in 4 of 10 collapses.** At least one of the two gave an alarm in 9.

| Collapse | Stations | First alarm | Agreed |
|---|---|---|---|
| Iliamna, Red Glacier 2003-07-25 | AV.IVS, AV.INE, 5.8 km apart | +17 s | none |
| Iliamna, Umbrella Glacier 2004-02-09 | AV.IVS, AV.INE, 5.8 km apart | +41 s | none |
| Iliamna, Lateral Glacier 2004-09-10 | AV.INE, AV.IVS, 5.8 km apart | +41 s | none |
| Iliamna 2013-02-02 | AV.IVE, AV.IVS, 3.7 km apart | +104 s | none |
| Askja Caldera 2014-07-21 | Z7.MOFO, Z7.ASK, 7.5 km apart | +23 s | +24 s |
| Iliamna, Red Glacier 2016-05-22 | AV.ILSW, AV.IVE, 7.8 km apart | +66 s | none |
| Iliamna, Red Glacier 2018-07-11 | AV.IVE, AV.ILW, 8.2 km apart | none | none |
| Iliamna, Red Glacier 2019-06-21 | AV.ILSW, AV.ILS, 5.0 km apart | -18 s | +12 s |
| Iliamna, Red Glacier 2023-06-06 | AV.ILNE, AV.IVE, 5.2 km apart | +89 s | +92 s |
| St Elias Mountains (USGS ak023brp07sr) 2023-09-13 | YG.SE9, YG.SE14, 4.3 km apart | +38 s | +39 s |

## Near earthquakes

**9 of 27 raised a false alarm**; 8 of these on a record with a flat top. Without such records: 1 of 19. 22 more had no usable record. Different stations can share an earthquake.

| Earthquake | km away, depth | Station | Alarm | Peak, um/s | Seconds in the broad top | Quake-shaped | Flat top |
|---|---|---|---|---|---|---|---|
| M5.5 2004-02-10 | 92, 66 | AV.IVS | **+45 s** | 2.5 | 40 | yes | 16% |
| M5.2 2002-09-10 | 11, 117 | AV.IVS | **-60 s** | 3.1e+03 | 24 | no | 10% |
| M5.0 2004-03-05 | 97, 62 | AV.IVS | **+46 s** | 3 | 40 | yes | 16% |
| M5.5 2004-02-10 | 96, 66 | AV.INE | **+46 s** | 5.3 | 40 | yes | 38% |
| M5.4 2005-05-19 | 21, 96 | AV.INE | **+43 s** | 5.3 | 40 | yes | 29% |
| M5.0 2004-03-05 | 93, 62 | AV.INE | **+45 s** | 5.6 | 39 | yes | 30% |
| M3.5 2006-08-07 | 60, 2 | XZ.KHIT | none | 15 | 8 | yes | 0% |
| M3.7 2011-11-27 | 32, 11 | AK.BCP | none | 1.5e+02 | 3 | yes | 0% |
| M5.0 2013-01-13 | 59, 134 | AV.IVE | **+49 s** | 6.1 | 40 | yes | 46% |
| M4.8 2013-08-01 | 15, 128 | AV.IVE | **+47 s** | 8.2 | 40 | yes | 59% |
| M4.8 2013-05-17 | 97, 56 | AV.IVE | **+48 s** | 8.6 | 36 | yes | 66% |
| M3.2 2014-03-14 | 73, 14 | UU.NOQ | none | 21 | 8 | yes | 0% |
| M3.47 2013-12-06 | 83, 19 | TA.B05D | none | 11 | 10 | yes | 0% |
| M3.37 2013-04-10 | 70, 53 | TA.B05D | none | 16 | 7 | yes | 0% |
| M3.23 2013-03-22 | 99, 41 | TA.B05D | none | 3.3 | 11 | yes | 0% |
| M4.0 2015-11-14 | 16, 13 | AK.RKAV | none | 4e+02 | 4 | yes | 0% |
| M5.6 2018-11-21 | 8, 143 | AV.ILSW | none | 2.6e+02 | 2 | yes | 0% |
| M4.8 2024-05-11 | 28, 99 | AV.ILNE | none | 1e+02 | 3 | yes | 0% |
| M4.7 2023-08-06 | 44, 108 | AV.ILNE | none | 25 | 3 | yes | 1% |
| M3.6 2026-01-12 | 98, 10 | CH.LAUCH | none | 4.3 | 20 | yes | 0% |
| M5.0 2022-09-29 | 84, 13 | YG.SE9 | none | 3.1e+02 | 10 | yes | 0% |
| M4.8 2023-01-11 | 73, 11 | YG.SE9 | none | 40 | 10 | yes | 0% |
| M3.9 2023-07-17 | 39, 4 | YG.SE9 | none | 34 | 10 | no | 0% |
| M5.2 2023-10-22 | 86, 26 | 21.UT60 | none | 1.5e+02 | 10 | yes | 0% |
| M4.6 2023-12-31 | 44, 22 | 21.UT60 | none | 24 | 17 | yes | 0% |
| M4.5 2024-01-07 | 79, 10 | 21.UT60 | none | 3.4 | 19 | yes | 0% |
| M4.1 2024-01-07 | 84, 10 | 21.UT60 | none | 3.3 | 16 | yes | 1% |

## False alarms on real noise

**379 alarms in 0.80 station-years: 476 for each station and year, 95 % interval 430 to 527.** 7 of them fit a listed earthquake in time, distance and rough size (at most: some fit by chance); without those 468 a year (421 to 518). No collapse is known to me for these days, but nobody has checked the rest: a real, harmless rockfall would be counted as false here. The interval assumes that alarms come independently; they cluster by station, so the true uncertainty is wider.

**The average hides the point: it is the place that counts.**

| Station | Months | Alarms | A year, 95 % interval |
|---|---|---|---|
| 21.UT57 | 2 | 147 | 937 (792 to 1102) |
| 21.UT59 | 1 | 222 | 2812 (2455 to 3208) |
| 21.UT60 | 3 | 7 | 29 (12 to 61) |
| AK.BCP | 1 | 0 | 0 (0 to 47) |
| AV.ILSW | 1 | 2 | 25 (3 to 90) |
| CH.BERNI | 1 | 0 | 0 (0 to 45) |
| CH.LAUCH | 1 | 1 | 12 (0 to 68) |

| Station | Start | Data | Alarms | Fit an earthquake | Usual noise, um/s | With shifted seconds | Whole station |
|---|---|---|---|---|---|---|---|
| 21.UT60 | 2023-07-02 | 100% | 3 | 0 | 0.027 | 3, 3, 3 | 3 |
| 21.UT60 | 2025-01-22 | 96% | 2 | 2 | 0.025 | 2, 1, 2 | 2 |
| 21.UT60 | 2025-08-17 | 94% | 2 | 1 | 0.027 | 2, 3, 3 | 2 |
| 21.UT57 | 2026-01-04 | 95% | 4 | 0 | 0.337 | 2, 4, 4 | 5 |
| 21.UT57 | 2022-11-17 | 96% | 143 | 0 | 0.109 | 147, 146, 150 | 136 |
| 21.UT59 | 2026-03-22 | 96% | 222 | 3 | 0.119 | 221, 215, 210 | 221 |
| CH.LAUCH | 2023-02-10 | 99% | 1 | 0 | 0.035 | 0, 1, 0 | 1 |
| CH.BERNI | 2025-02-27 | 100% | 0 | 0 | 0.023 | 0, 0, 0 | 0 |
| AV.ILSW | 2022-07-05 | 97% | 2 | 1 | 0.025 | 2, 2, 2 | 2 |
| AK.BCP | 2019-11-24 | 96% | 0 | 0 | 0.025 | 2, 1, 1 | 0 |

Start days passed over because more than 10 % of the data were missing: 26 (21.UT57 2023-10-23; 21.UT59 2024-07-23; 21.UT59 2025-09-05; 21.UT59 2024-01-01; XF.H0510 2004-08-21; XF.H0510 2004-04-25; XF.H0510 2003-10-07; XF.H0510 2005-04-06; XF.H0510 2003-10-12; XF.H0510 2004-09-13; XF.H0510 2005-03-01; XF.H0655 2004-11-15; XF.H0655 2005-02-12; XF.H0655 2003-07-08; XF.H0655 2003-10-17; XF.H0655 2004-04-20; XF.H0655 2004-12-01; XF.H0655 2003-07-16; XF.NNAMC 2004-03-20; XF.NNAMC 2003-09-29; XF.NNAMC 2004-08-19; XF.NNAMC 2004-12-25; XF.NNAMC 2003-04-09; XF.NNAMC 2003-12-24; XF.NNAMC 2003-06-26; CH.BERNI 2024-09-10).
**Planned but not run, because no planned start day had enough data:** XF.H0510, XF.H0655, XF.NNAMC. Spot checks of H0510 and H0655 found no open data at all.

21.UT57, 2022-11-17: 125 of 143 alarms came between 06:00 and 19:00 Nepal time. People, vehicles or machines are the likely cause (inferred, not checked). A list of them is in `results/background/`.

21.UT59, 2026-03-22: 207 of 222 alarms came between 06:00 and 19:00 Nepal time. People, vehicles or machines are the likely cause (inferred, not checked). A list of them is in `results/background/`.

Every alarm at the other stations, with the earthquake that fits it:

| Station | Day and time | Peak, um/s | Seconds in the broad top | Earthquake |
|---|---|---|---|---|
| 21.UT60 | 2023-07-21T19:27:32 | 1.8 | 30 | - |
| 21.UT60 | 2023-07-22T16:25:11 | 1.5 | 14 | - |
| 21.UT60 | 2023-07-29T08:36:31 | 1.1 | 30 | - |
| 21.UT60 | 2025-01-23T19:27:19 | 1.7 | 12 | M5 at 1024 km |
| 21.UT60 | 2025-02-09T15:24:06 | 2.1 | 30 | M4.3 at 167 km |
| 21.UT60 | 2025-08-31T19:20:59 | 0.87 | 18 | - |
| 21.UT60 | 2025-09-14T11:13:23 | 2.6 | 30 | M5.5 at 673 km |
| 21.UT57 | 2026-01-07T01:23:13 | 16 | 12 | - |
| 21.UT57 | 2026-01-10T21:42:20 | 6.4 | 18 | - |
| 21.UT57 | 2026-01-24T09:58:30 | 9.3 | 15 | - |
| 21.UT57 | 2026-01-25T05:25:24 | 14 | 13 | - |
| CH.LAUCH | 2023-02-16T09:50:00 | 1.6 | 12 | - |
| AV.ILSW | 2022-07-09T10:56:51 | 1.4 | 14 | - |
| AV.ILSW | 2022-07-12T02:59:32 | 2.5 | 30 | M4.4 at 234 km |

In the 53 days before the events above there were 46 further alarms. They are not in the rate, because days next to a collapse or on an active volcano are not ordinary days.

## Processor

```
alarm fully sent after the decision: mean 1749 ms, worst 4380 ms in 1000 trials, 0 never sent
164 checks, 0 failed
cppcheck: clean
program 11768 bytes, fixed memory 20688, deepest stack 612
with the allowance for the hardware layer (guess): program 52728 = 20%, memory 28468 = 43%; free 80% and 57%
emulated Cortex-M4 and PC agree: alarm at second 720, onset 704, peak 2028594, background 1798
cost: 136 instructions a sample on average, 12520 at most (end of a minute)
all headstation tests passed
```
