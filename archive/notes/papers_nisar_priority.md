> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# What is already published on NISAR at the Langtang Lirung (Tsangbu Ri) source

Written 23 Dec 2026, 19:09 CST (clock). Read in full: Kutoğlu et al. (with its supplement), Meena EGUsphere, and Meena's longer Research Square
version, which matters most to us. Page numbers are PDF pages. "Ours" means `notes/nisar.md` as saved 2026-12-23 19:03 CST.

## Bottom line for the other tracks
1. **A blind footprint-wide NISAR scan that recovers this source is already published** (Meena, Research Square, 22 Sep 2026). It found 101
   zones of downslope motion in 116,707 km2, 93 of them on glaciers, and the source did not stand out. We cannot claim the first blind scan.
2. Large motion away from the radar on 26 Jul-19 Aug is also published (Meena). Our +54 to +71 cm has the same sign and size.
3. Kutoğlu et al. publish **no measurable ascending motion at the detachment itself** (+0.37 mm against the ring). Their coherent cluster is
   1.39 km outside the detachment. Do not cite that paper as showing precursory motion of the failed slope.
4. I found none of these in either author's work: the phase flag on 14-26 Jul, publication times of the products before the collapse,
   the two-band (split-spectrum) range change, a rock/ice split inside the scar, and the layover finding for track 048.

## 1. Kutoğlu, Softa and Akgün 2026, Remote Sensing 18, 3727, doi 10.3390/rs18213727 (peer reviewed, 29 Oct 2026)
| Item | What the paper says |
|---|---|
| Product | Level-2 GUNW, 80 m, unwrapped phase and coherence (p. 3, 5). Product version/CRID and layer polarisation not stated in paper or supplement |
| Tracks | Ascending T98 frame 16; descending T48 frame 74 (p. 5) |
| Ascending pairs | 20 Jun-2 Jul, 2-14 Jul, 14-26 Jul, 26 Jul-19 Aug, 19-31 Aug, 31 Aug-12 Sep, 12-24 Sep (Table 1, p. 5) |
| Descending pairs | 29 Jun-11 Jul (used twice), 11-23 Jul, 23 Jul-16 Aug, 16-28 Aug, 28 Aug-9 Sep, 9-21 Sep (Table 1, p. 5) |
| Method | Phase to LOS, coherence >= 0.30 (asc) or 0.40 (desc), minus the median of a 3-5 km ring; east and up solved with north set to zero (p. 5-8) |
| Sign | Positive = **toward** the sensor (p. 5). Ours is the opposite: positive = away |
| Failed slope, asc, last pair | +36.55 mm raw, **+0.37 mm against the ring**, spatial IQR 35.37-37.26, n = 71 (Table 2, p. 12). After a plane fit +0.57 mm, 95 % -0.62 to +1.07 (supplement Table S9, p. 20) |
| Failed slope, east/up, last pair | +24.85 mm east, -19.03 mm up against the ring, from **28 pixels** (p. 10). No uncertainty is given for these two |
| Uncertainty | Atmospheric correction moves values by 18 mm (asc) and 21 mm (desc) at the 95th percentile for this pair (p. 17), as large as the detachment signal |
| Visible share of slope | Asc 28 % at coherence 0.30, 3 % at 0.70 (86 and 10 of 307 pixels); east/up 9 % (p. 8) |
| Outline used | UNOSAT "possible detachment", 1.957 km2 (p. 4), 2.6 times our 0.75 km2 scar |
| Rock or ice | Not separated |
| Headline feature | +63 mm cluster, 1.30 km2, coherence 0.80, **1.393 km from the detachment, no overlap** (p. 9) |
| Controls, false alarms | None. Only threshold, ring and block-bootstrap sensitivity tests at the same place (p. 7, 17) |
| Location known before? | Yes. It calls itself a post-event assessment (p. 1). No detection or warning claim is made |

My reading, not theirs: our two-band and offset results put 4 to 5 radar fringes (12.1 cm each) in the last pair, so unwrapped phase
at 80 m can read near zero there. A pixel spread under 2 mm across the detachment also looks like background, not like a failing slope.
The paper mentions layover only as something to map (p. 17) and states no layover mask. Our geometry puts the whole scar in layover on
track 048, so the east/up values in the detachment may describe ground outside the scar.

## 2. Meena 2026, two versions of one analysis (both preprints)
- **EGU**: EGUsphere, doi 10.5194/egusphere-2026-5462, 24 Sep 2026, `papers/Meena_2026_NISAR-offsets-Bhote-Koshi.pdf`.
- **RS**: Research Square, doi 10.21203/rs.3.rs-11022365/v1, 22 Sep 2026, `papers/event/meena_rs.pdf`. This one has the blind scan.

| Item | What the paper says |
|---|---|
| Product | Level-2 GOFF pixel offsets, T98 ascending, L-band HH, layer 2, 80 m, SNR >= 5, over 10 m discarded (EGU p. 2; RS p. 15). Granule IDs are said to be in supplements I could not fetch; processing flags N_F and one F_F (2-14 Jul) (RS p. 15) |
| Pairs | 20 Jun-2 Jul, 2-14 Jul, 14-26 Jul, 26 Jul-19 Aug, 19-31 Aug (EGU p. 2). No descending data |
| Sign | Positive slant range = **away** from the sensor (EGU p. 2), as ours. Horizontal vectors, vertical set to zero |
| Displacement of the "crown", last pair | Median 0.96 m in 24 days; mean vector 1.72 m toward 278 deg, 18 deg off the fall line (EGU p. 2, 4) |
| Other pairs | 0.99 m on 20 Jun-2 Jul; about 0.54 and 0.30 m on the July pairs (read from Fig. 2g, EGU p. 5; range given in RS p. 9) |
| Uncertainty | Single-pixel noise 0.06-0.13 m as a median, but 90th percentile 0.57-0.78 m; 6-8 % of reference pixels equal or exceed the crown median (EGU p. 3). Zero-vertical assumption adds roughly 48 % (RS p. 14) |
| Area used | Box 85.5245-85.5400 E, 28.2847-28.2970 N, 2.07 km2; 298 valid pixels, 202 after failure (RS p. 8, 17) |
| Rock or ice | Called a glacier crown; not separated |
| Local control test | 857-996 random same-size regions in a 6 km box. Displacement percentiles 94.9, 87.5, 81.0, 94.7; direction-coherence percentiles 77, 23, 40, 85. **None reaches 95** (RS p. 7) |
| Blind scan | Whole frame, 47 % usable; 106 candidates, 101 validated by downslope direction, one per 269 km2 of steep high terrain (RS p. 10-11). The source zone: 0.19 km2, flagged in 3 of 5 pairs, 4.4 m residual motion toward 276 deg, against a population median of 4.10 m (RS p. 12) |
| Acceleration | None shown. Same displacement in 12 and 24 days; last 7 days unobserved (EGU p. 7) |
| Location known before? | Site series: yes. Scan: run without the location, but designed after the event and its persistence test includes the 19-31 Aug pair that spans the failure (RS p. 10, 15). So it is spatially blind, not a forecast |
| Own warning | Using only two of the pairs first gave a false "tightening precursor" (EGU p. 7) |

## 3. Our result against theirs
| Point | Ours | Published | Same or different |
|---|---|---|---|
| 26 Jul-19 Aug, offsets | GOFF scar median +64/+71/+59 cm range (away) | Meena mean vector 1.72 m, which I project to about 1.0 m slant range away; median 0.96 m, at most 0.61 m slant range | Agree in sign and order. Same granule, so not independent |
| 26 Jul-19 Aug, phase | Two-band +54 ± 7 cm (away), coherent patch | Kutoğlu +0.04 cm (toward) against the ring | **Disagree: 54 cm against about zero.** Likely phase ambiguity (inferred); needs one direct check |
| 14-26 Jul | Blind phase rule flags 0.12 km2, +6.2 cm away, fragile | Kutoğlu: no anomaly reported (joint east/up +0.4 and +0.3 cm against the ring, 8 pixels, suppl. p. 10). Meena: 81st percentile | Ours is new and unconfirmed |
| Change between July and August | Scar offsets +7 to +13 cm in 12 days, then +59 to +71 cm in 24 days (30 to 36 cm per 12 days), about 3 to 5 times faster; an unexplained 10-15 cm bias is still open | Meena: no acceleration | Different areas: 77 % of Meena's box is outside our scar and 71 % of it is inside RGI 7 glacier outlines. 64 % of our scar is in the box |
| Descending track 048 | All of the scar in layover | Kutoğlu: 74 of 301 pixels used | Conflict; explained if those pixels lie outside our scar |
| False alarms | 42 phase clusters in 7 pairs; offsets 113 clusters, scar rank 3 | Meena: 101 zones, source ordinary | Same lesson: motion is common |

## 4. What we may claim
- Safe: a phase rule tuned with the source blanked flagged part of the scar in a product public 301 h before failure; it was fragile.
- Safe: our offset and two-band numbers agree with Meena's direction and size in the last pair. Same radar passes, so this checks the
  processing, not the ground.
- Not safe: "first", "nobody published pre-event NISAR motion", "the source stood out", or "accelerating" without the glacier-ice caveat.
- Also published earlier: ICIMOD's synthesis reports up to about 30 cm NISAR LOS motion on 26 Jul-19 Aug (PDF p. 16),
  credited to Quinn Brencher (LinkedIn). It also lists an unpublished 2026 talk by a group including Brencher and Shugar arguing for a
  bedrock failure that carried the glacier with it (p. 34). That is the only 2026 Langtang output with Shugar's data work I found so far.

## 5. Suggested checks
1. Read Kutoğlu's cells: GUNW unwrapped phase and connected-component label in our coherent patch for 26 Jul-19 Aug, against our two-band value.
2. Overlap Meena's 0.19 km2 zone with our scar. Files: doi 10.5281/zenodo.22730419 (183 MB zip, CC BY 4.0). If it is on the ice above the scar,
   his blind recovery is of the glacier, not of the rock that failed.
3. Cite Meena RS for the blind-scan idea and test ours against his 101 zones.
