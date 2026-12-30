> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Choices and departures

Rules fixed beforehand: `code/rules.md`. Hashes: `frozen.txt` (14:44:08 UTC, 24 December 2026).

1. **Known before the freeze.** Slope at patch centres was needed for matching, so slope was seen before the freeze. A dry run of the test code with random numbers in place of the new score also printed the true results of lists (1) and (3) in test B, which do not use the new score. The sentence in `code/rules.md` that no list score had been computed is therefore wrong for lists (1) and (3); that file is left as hashed. After the dry run and before the freeze, one rule was added: Copernicus heights for Langtang Lirung and Chamar, because the shuttle map has gaps there. The Alaskan cases, like slopes, decoys, split and tests were not changed after the dry run.
2. **Like-slope windows changed once, before the freeze.** The first set left collapses 1.2 degrees steeper than their like slopes. The narrower set left 0.5 degrees. This remaining difference favours the collapses.
3. **Decoys sit a little high.** Their median rank is 58 %, not 50 %; the decoys are 0.3 degrees steeper than their own like slopes. So the pipeline leans slightly towards "stands out", and the collapses still do not. Collapses rank below decoys (Mann-Whitney p = 0.0005, seen after the result, treats decoys as independent, which they are not quite).
4. **"Later source" for Copernicus fills.** ASTER, SRTM and AW3D30 fills were measured before 2015, so they are kept. With TanDEM-X cells alone only 9 of 61 used cases north of 60 degrees keep 80 % of their patch: too few for the test. Which sources ASTER itself used for its own gaps is not passed on by Copernicus.
5. **NASADEM** was not used: its source layer needs a login. SRTM version 2.1 keeps its original gaps, so no later fill can slip in. It came from a public mirror (srtm.kurviger.de) of the USGS release, checked on one Glacier Bay tile against the later NASA release (version 3, ESA server): 100.0 % of measured cells are identical.
6. **Date rule.** The window in which a collapse happened had to open after the last height measurement (16 January 2015 for TanDEM-X). Two listed Asian events of 2000 have no day in the packet and were left out.
7. **Ice at the foot** is a whole-glacier mean for 2000 to 2010. Like sets held a median of 8 different glaciers, so ties are common and few slopes can stand out.
8. **Rock class** is not matched in Asia: no open file at hand.
9. **Asian like slopes** come from fresh random steep ground near ice, since `ground.parquet` covers Alaska only.
10. **Intervals.** The mark uses redrawn 10 km blocks: 0 to 5.4 %. The exact binomial interval is 0.3 to 8.4 %. Both end far below 25 %.
11. **Checks.** The score was recomputed for 18 cases with separate code (largest difference under 0.001 m) and the count of 2 in 83 was recounted. Made-up hills and valley walls gave the expected values.
12. **Other angles (exploratory):** 30, 35 and 45 degrees each gave 2 of 83.
13. **Slope alone**, against slopes matched on rock and ice only: 11 of 83 stand out (13 %), so the set-up does react to steepness.
14. **Databases:** every file used downloaded without refusal. Two servers did not answer a first look (OpenTopography's store: refused; the LP DAAC site: unavailable) and were not used. One mirror listed Glacier Bay tiles under broken names; the correct names were used.

To rerun: `l0_fetch`, `l0b_fetch_canada` (added after the freeze; fetches the Canadian shuttle tiles), `l1_prep`, `l2_freeze`, `l2b_freeze_asia`, `l3_measure`, `l4_tests`, `l5_asia`, `l6_explore`, `l7_check`, `l8_figures`. The earthquake lists `eq_ak.csv` and `eq_hma.csv` are in `inputs/`.
