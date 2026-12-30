> **Historical project record.** AI-generated analysis or review, December 2026. The [project guide](../../README.md) records later changes and limitations.

# Registered test: do slopes lose Sentinel-1 coherence in the last 6 to 24 days before they fail?

Track s1slc. Rule A was written and hashed before `notes/s1_recheck_main.md` was opened and before any radar image of the cases below was ordered or
opened. Times are from `date` (CST). Hashes: end of this file and `data/s1slc/hashes.txt`.

## Question
Does a slope lose coherence in its last 6 to 24 days more than similar slopes do, and more than it usually does itself?
Langtang Lirung (26 Aug 2026) is the discovery case. It was used to fix the numbers and does not count.

## Cases (written rule)
Frame 1: every catastrophic failure since 2016 in `data/forecast/catalogue.csv` (made earlier for another purpose) that is a rock-slope or rock-ice failure of
about 1 million m3 or more. Left out by type: glacier detachments and hanging-glacier falls, open pits, volcano flanks, earthflows, valley fill and loose debris.
Frame 2: every rock avalanche since 2017 in two USGS inventories with published polygons (10.5066/P14MQPGO, 10.5066/P97JTGDH), mapped area at least 0.40 km2,
presence class A where given, date known exactly or bracketed within 8 days. Of two within 2 km only the larger is kept.
Outline tiers: **A** published GIS polygon or published elevation-change grid. **B** traced by me from a published map. **C** rectangle from a published centre and
size. Tiers A and B count for the marks; C is reported apart. No outline is drawn from radar data. Built by `49_outlines.py` into `cases.json`.
Where the published polygon mixes scar and path, the scar is its part above zmax - 0.40 (zmax - zmin) on GLO-30.
Not testable, kept in the table with the reason: Fluchthorn 2023 and Piz Scerscen 2024 (no open published outline found), Joffre Peak 2019 (scar 300 m wide and 190 m
high on a near-vertical wall, too few pixels), Shuicheng 2019 (no open outline found), Lamplugh 2016 (only one earlier Sentinel-1 summer).

That gives 23 cases with an outline: 12 from frame 1 (Chamar is the only tier C) and 11 from frame 2, listed in `cases.json`. The image catalogue alone (`50_search.py`, no image opened) shows:
- 15 cases have at least one track with two or more earlier years: Blatten, Elliot Creek, Chamoli, Brienz, Cengalo, Sedongpu, Karrat, Dickson, Tracy Arm, Chamar, pws_88, pws_63,
  pws_72, pws_53, stelias_216. These can count.
- 4 have a single earlier year: Baige, pws_114, pws_69, pws_62. They are run with that one year and reported apart. They do not count.
- 4 cannot be run: Xinmo, pws_48, stelias_204 (no earlier year with images), pws_117 (no 12 or 24 day pair).

## Data
HyP3 INSAR_ISCE_BURST, 5x1 looks, 20 m, layer `corr`. Same burst for all pairs of a case and track, 12-day pairs (24 days if no 12-day pair exists).
Event pair: the pair that ends with the last pass before the failure. For bracketed dates the failure counts as the last image that shows the slope intact, for a known
day as 00:00 UTC. The last pass must lie within 13 days before that. Partner pairs: the same length, nearest in season (mid-dates within 12 days), in up to four
most recent **earlier** years; at least two. Later years are not used because the ground has changed.

## Rule A (mine): raw drop, ranked among similar places
1. Value = mean coherence over the visible pixels of the scar. Visible = no layover or shadow (GLO-30, mean look direction) and at least 0.3 m of slant range per metre of slope.
2. Usual = median over the partner pairs. Drop = usual - event value. Nothing is adjusted for weather or season.
3. Similar places = the same outline moved over the scene in 100 m steps, more than 1.5 km away, with mean height within 300 m, slope within 8 deg, aspect within 45 deg,
   ice share within 0.2, visible share within 0.3 and usual coherence within 0.10. If fewer than 100: 500 m, 8 deg, 90 deg, 0.2, 0.3, 0.15.
4. p = (similar places that drop as much or more + 1) / (similar places + 1). **Hit: p <= 0.01 and drop >= 0.10.**
   The places overlap. On Langtang about 200 places were only 35 independent ones, so p is not a true probability; the ordinary years measure the real rate. The 0.10 was added
   after the pipeline test on Langtang, where drops of 0.006 ranked first in ordinary years. With it Langtang gives 2 hits in 24 ordinary 12-day pairs (drops 0.105 and 0.125),
   more than the 2 % allowed below, and hits in the last pair of both tracks (0.26 and 0.27).
5. Usable, decided from earlier years only: at least 100 visible pixels, visible share at least 0.40, usual coherence at least 0.45, at least 100 similar places.
   The 0.45 comes from Langtang: ground that has completely changed reads 0.31 to 0.32 (10-90 %: 0.28 to 0.35).
6. One track per case counts: the usable one whose last pass is nearest the failure. The others are reported.

## Rule B (the main session's, copied unchanged after Rule A was hashed at 22:19:12 CST)
Source: `notes/s1_recheck_main.md`, SHA-256 5e2c76ae71bc64336b01670610bf8a26b472e4c4f623eaf67bf83fc82b5822bf, opened 22:19:15 CST. Its text:

> Alarm in a 12-day pair when both hold:
> 1. mean coherence of the slope is at least 0.40 below the median of its own other 12-day pairs from the same two months, all years available (at least 6 pairs);
> 2. fewer than 1 % of similar places (slope +-8 deg, height +-500 m, ice-free, visible, same scene) dropped by 0.30 or more in that pair.

Choices the text leaves open, fixed here before any case image was ordered (`rule_b.py`):
- Coherence of the slope = mean over the visible, ice-free pixels of the same outline, as in `recheck_main.py`.
- "Same two months" = the four pairs before the date of the failure, in the failure year and in up to four earlier years (48 days, partners shifted by at most 12 days).
- At least 100 visible ice-free pixels and 100 similar places, as in Rule A. Same cases and same counting track as Rule A. Rule B has no lower limit for usual coherence.
- Fully changed ground still reads about 0.31, so Rule B cannot fire where usual coherence is below 0.71. Such cases stay in the count, because the rule as written has no such
  condition; the count without them is given beside it.

## False alarms in ordinary years (both rules)
On the scars: share of ordinary pairs that hit. Over the scene: each rule applied to copies of the outline every 400 m in ordinary years; alarms closer than one outline length are
one. Given per 1,000 km2 of usable slope and per year of usable 12-day pairs.

## Marks (set by the coordinator, not changed)
**Pass:** hit in at least half of the usable cases, with at least 5 usable. **Drop:** hit in fewer than a quarter. Between them: undecided. Fewer than 5 usable: not decided.
**Ordinary years:** the same rule on the last pair and the three pairs before it in every earlier year (with the other earlier years as usual, at least two): at most 2 % hits.
Two rules are tested on the same cases. Each is judged alone, and chance levels are doubled.

## Reported besides
Drop and p for the three earlier pairs of the failure year; p with the outline moved 100 m in eight directions; days between last pass and failure; the share of the
year in which usual coherence is too low to use the sign; every unusable case.

## Amendment 1, 23 Dec 23:17 CST: more cases
*When and why.* At 23:03 the newest earlier year of 36 case-tracks had been read (never the failure year). Most scars read 0.30 to 0.35, i.e. they have no usual coherence to lose, and
fewer than five cases looked usable. No failure-year pair had been ordered. The rules, numbers and marks stay as they are; only the case list grows, by a rule that does not look at
coherence:
- Frame 3: every failure since 2017 with a source-area polygon ("Area_source") of at least 0.04 km2 in the USGS release 10.5066/P90VGCSK ver. 4.0 of October 2026, type containing
  "rock", natural slope, not yet in the list. The polygon is the source area itself, so no upper part is taken. `62_frame3.py`. This brings in Fluchthorn, for which I had found no outline.
- Then, only if fewer than five cases are usable: failures of at least 1 million m3 with "rock" or "landslide" in the same catalogue but without a polygon there, on natural slopes in rock, if an open
  published outline can be found. Decided before any failure-year image is ordered.
- I know nothing about the coherence of these cases. I know from the catalogue that Red Glacier (Iliamna) fails every few years.

*Second part, 23:45 CST.* After all earlier years of the first list only 2 cases are usable (Dickson, pws_88), and frame 3 can add 4 at most (Villa Santa Lucia, Lamplugh 2022 and Iliamna 2023
have no suitable image pairs). `64_frame3c.py` therefore adds the large failures of the same catalogue whose outline is published elsewhere:
- **Peters Dome 2023** (tier A, USGS 10.5066/P13WIS6X) and **Matai'an 2025** (tier B, 10.1007/s10346-026-02767-0).
- **Hitardalur (Fagraskogarfjall), Iceland, 7 July 2018** (tier B, 10.3390/app10175848). **While looking for its outline I read that the Icelandic Met Office had published the answer:** in the Sentinel-1
  pair 23 June to 5 July 2018 the source is the only part of the slope that lost coherence. The rule that brings it in was written before I knew this (23:17), so it stays, but **it is not a blind
  case**. The count is given with and without it.
- Not added: Pedersen Lagoon 2024 (USGS map page did not load, no outline found), Joffre (as above), Iliamna 2019 (no outline), Sikkim 2023 (moraine), Coepler (heap of mined ore), Anak Krakatau
  (volcano flank), Assapaat 2021 and Chaos Canyon 2022 (loose debris).

## Amendment 2, 24 Dec 00:15 CST: exploratory Rule E for the near misses (never counted for the marks)
*When and why.* Failure-year pairs of Dickson and pws_88 were ordered at 23:57:52 on 23 Dec and have not been opened; none was ordered for any other case. Several scars are seen and have some
coherence, but miss a limit of Rule A (too few similar places, or usual coherence of 0.37 to 0.45). Rule E looks at them so the work done on them is not lost. It is looser, so it proves less.
- Case-tracks: seen, not usable under Rule A, usual coherence of at least 0.37 (0.06 above fully changed ground), at least two earlier years.
- Similar places: the two steps of Rule A, then a third: height 700 m, slope 12 deg, any aspect, ice share 0.3, visible share 0.4, usual coherence 0.20. At least 20 places.
- **Sign present:** drop of at least 0.10, larger than every drop of the same scar in its ordinary years (same four weeks), and at most 5 % of the similar places drop as much.
- Rule E is also run on the cases usable under Rule A and on their ordinary years, to show how the two compare. Script `67_rule_e.py`.

## What I knew
- Langtang numbers (`notes/s1slc.md`). The coordinator told me their result for it (drops of 0.41 and 0.47) and the gist of Rule B. I read the source of `recheck_main.py`
  while checking my own work, but not its output or notes before this freeze.
- Chamar: Sah (10.31223/x5qj8g) reports that the ascending pair 21 Sep to 3 Oct 2026 kept 0.59 on one candidate face, so no loss is expected there.
- Blatten and Brienz were moving by metres per day and were evacuated; a hit there shows sensitivity, not foresight. Baige had moved tens of metres in the decade before.
- For the other cases I knew no coherence result. Scars in frame 2 are smaller than Langtang (whole avalanches of 0.4 to 2 km2).
- Outline positions are good to about 20 m (tier A), 50 to 150 m (tier B) and 300 m east-west at Karrat.
