> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# flownet: design and pass marks, written before any model run
Written 24 Dec 2026. No DEM routing, no travel-time run and no sensor selection had been done when this was written.
Honest limit: the packet (FINDINGS.md, event.md, event_timeline.csv) lists the 2026 arrival times and I had read them.
So the 2026 tests are "not used for fitting", not "blind". No parameter below is set from a 2026 number.

## 1 Region and data
Valley A: Bhote Koshi / Trishuli above Devghat. Valley B: Budhi Gandaki, same code and settings, to Devghat.
Copernicus DEM 30 m; WorldPop 2020 constrained, 100 m (Nepal and China); Overture Maps Dec 2026 (places, main roads, dams, plants);
GeoNames; open station lists (EarthScope, GEOFON). GHSL was down (JRC notice until 4 January), so WorldPop is the only population map.

## 2 Collapses (Monte Carlo, never placed on the 2026 scars on purpose)
Start cells: slope >= 35 deg and height >= 4000 m inside the valley, uniform by area. [Published: 86% of 60 High Mountain Asia
rock/ice avalanches on slopes > 30 deg, above 3000 m, Zhong 2024.] Variants: >= 5000 m; >= 30 deg and 3000 m.
Volume: power law, cumulative exponent b ~ U(0.4, 0.9) [Fei 2023 citing Corominas 2018], 1 to 200 million m3 [range assumed].
Half become long flows down the river [Zhong 2024: "almost half" cascade]; the rest stop at Scheidegger 1973 reach,
log10(H/L) = 0.62419 - 0.15666 log10 V. Training 3000 collapses, separate test set 3000, different seed.

## 3 Travel time (published form, fitted only to events before 2026)
Peak flow Q0 = 0.1 V^0.833 and speed v = 2.1 Q^(1/3) S^(1/3), Rickenmann 1999. Decay Q(x) = Q0 (1 + x/X)^-p with
X = X0 (V/27e6)^(1/3). River base flow is added. Speed cap 80 m/s. Fitted: one speed factor c, X0 and p.
Fit events: Chamoli 2021 (27 Mm3), Seti 2012 (22 Mm3), South Lhonak 2023 (lake burst, 50,000 m3/s given). Melamchi 2021 has no
clean start time and no timed arrivals in what I could read, so it is a plausibility check only, not a fit.
Uncertainty: lognormal event factor on speed; its sigma is the leave-one-event-out scatter, not below 0.25.
Flood height: from flow area Q/v and the DEM cross-section of each 1 km reach.

## 4 Detection (P = published, A = assumed)
| Type | Range | Delay to alarm | Chance to catch | Varied |
|---|---|---|---|---|
| Stream post (geophone + radar level) | 1 km up the river (A; 3 min 40 s ahead seen in Taiwan, Huang 2022) | 1 min (A) | 0.95 (P: 13/13 Illgraben 2020; all in 3 seasons Gadria) | 0-2 km, 0.5-5 min, 0.8-1 |
| Infrasound array | 5 km (P: >= 5 km Fuego; > 2 km Illgraben) | 2 min + sound (A) | 0.85 (A) | 2-10 km |
| Trip wire | 0 | 0.2 min (A) | 0.9 (A) | - |
| River gauge, 10-min reports | 0 | 0-10 min | 0.9 (A) | - |
| Distant seismic | 100 km x sqrt(V/27 Mm3) (P: 100 km Chamoli, Cook 2021; scaling A) and V >= 1 Mm3 (P: Taiwan > 1 Mm3; Alaska < 1) | 3 min (P: 3 min data window; +4 min notice in Alaska) | 0.9 (A) | 1, 3, 5, 7 min; 1, 5, 10, 27 Mm3 |
False alarms: published counts are zero in 3 seasons (Gadria), one season (Illgraben) and 26 days (infrasound). Zero in 3 seasons
still allows about 1 per year per site (rule of three). Report the network total and the minutes lost if two sensors must agree.

## 5 Score and selection
Useful minutes = arrival - alarm - delivery (2 min, A; varied 0.5, 5, 10), between 0 and 60 (cap A; varied 30, 120).
Score = expected people-minutes per collapse over people inside the modelled flood height. For each collapse the score depends on the
earliest alarm, so it is monotone submodular; greedy choice has the 1 - 1/e = 63% guarantee (Nemhauser 1978), on the training sample.
All numbers reported are from the separate test sample. 1 to 20 sensors. Sirens: chosen the same way, 1 km reach (A), given the sensors.

## 6 Simple rules (same stream post, same number)
R1 largest riverside towns; R2 evenly spaced on the main river; R3 border crossing first, then its neighbours;
R4 mouths of the side valleys that hold most start area (an expert's guess); R5 random river sites (200 draws).

## 7 Tests and pass marks
T0 Known answer: on a cut-down candidate list, greedy must reach >= 95% of the brute-force best for 3 sensors.
T1 Fit events, leave one event out: median absolute error of arrival <= 35% and >= 80% of points in the 90% range.
T2 August 2026 (100 Mm3, 28.288 N 85.527 E): >= 5 of 6 arrivals (port, Syabrubesi, Betrawati, Devighat, Galchhi, Devghat; bracket
   counts if it overlaps) in the 90% range, and median bias within +/-30%.
T3 Chamar (6-21 Mm3): modelled 90% range at Salleri overlaps 7-17 min, and median between 7 and 17 min. Side check: river in about 3 min.
T4 "Clearly better" = greedy beats the best of R1-R4 by >= 10% at both 5 and 10 sensors, 95% bootstrap range above 0.
   If distant seismic already works, repeat T4 on what the local sensors add, and on the total.
T5 Valley B, unchanged: T4 gives the same verdict.
T6 On the two 2026 events: minutes the chosen network would have given, against the simple rules and against all simulated collapses.
   Two events cannot prove a siting method; reported as a description, no pass mark.
T7 Robustness: worst single-sensor loss keeps >= 80% of the score at 10 sensors; score re-computed with mobile network blocked (sirens
   only), speeds x0.67 and x1.5, two-sensor rule, Nepal-only sites. A network chosen with the wrong speed should keep >= 90% of the
   score of one chosen with the right speed.
T8 Walking: Tobler speed on the DEM (off-road factor 0.6), 3 min to react (A; varied 1, 5, 10), to ground above the modelled flood.
"Never in time" = useful minutes smaller than reaction + walking even with a perfect alarm 1 min after collapse.
Any later change or extra check goes in the "changes" list below.

## 8 Changes after this point

Before the 2026 tests and before any sensor run (24 Dec 2026):
1. The 30 m DEM cannot show slot gorges. Mapped rivers (Overture/OSM) are carved into the DEM for routing only.
2. Seti 2012: the traced path wandered in the unresolved gorge, so its length was set from the published 26-29 km to Kharapani.
3. South Lhonak is timed from the ITBP camp, not from the first slide, because the breach took minutes to grow (not so for a collapse).
   Before changes 1-3 the fit had a leave-one-out scatter of 0.67 (median error 25%); after them 0.26 (median 14%). T1 passes both ways.
4. Peak flow is poorly known (fitted values miss by up to x3), so flood height gets its own lognormal factor on flow, sigma 0.9.
Frozen: c = 0.93, X0 = 1210 m, p = 0.89, speed sigma 0.26.

After T2 (passed) and T3 (failed: Salleri modelled 27 min, reported 7-17), before any sensor run. The travel-time model was NOT refitted.
5. Walking: safe ground is the next of 10, 20, 30, 50, 80 or 120 m above the river that clears the flood by 2 m. Big rivers
   (>= 100 km2) cannot be crossed. On slopes up to 45 deg a scramble of 540 m climb per hour is allowed where Tobler would be slower (A).

After a trial run of valley A with 300 collapses (code check), before the full runs:
6. Added, secondary: the same score for only the people whom the flow reaches within 60 min of the collapse ("near people").
   Reason: most people-minutes come from far downstream, where time is plentiful, so the main score can hide the hard part.
   The main score and the T4 mark stay as written; the near score is reported beside them and labelled as added.

After the full runs (24 Dec 2026):
7. Added check: flood height. The counted people sit inside a modelled flood that rises >= 1 m; variants with >= 3 m and with half the
   flood height test whether far-downstream people are over-counted. Modelled rise is compared with the reported gauge rise.
8. T6 uses the REPORTED 2026 arrival times (interpolated along the river) for both the sensors and the places, not modelled ones.

9. FAULT FOUND after the full runs: WorldPop 2020 constrained has no people at all in Samagaun, Namrung, Salleri, Jagat, Machha Khola,
   Soti Khola and Langtang, where buildings are mapped. The population map was replaced by mapped buildings >= 15 m2 (Overture, Dec 2026)
   times 4.18 people (WorldPop total / building count, Nepal part of the grid), on both sides of the border, and every step was rerun
   with unchanged settings and marks. The first run is kept (folder first_run_worldpop) and its verdicts are reported beside the new ones.

10. Added check: the assumed seismic range would miss an 11 Mm3 collapse 88 km away, yet the 11 October 2026 collapse was recorded
    seismically (reported). So the seismic range is also run x2 and x4, and seismic stations inside the valley are tried as a sensor type.

11. Added: seismic stations at Nepal-only and at random river sites, and a table of who can walk out under five alarm systems.
Results of the marks: T0 pass (100% and 98.9%). T1 pass. T2 pass. T3 FAIL. T4 valley A pass on buildings, FAIL on WorldPop; valley B
FAIL on both. T5 FAIL (verdicts differ). T7 pass (95% and 98% kept after the worst loss; >= 99.6% with wrong speed).
