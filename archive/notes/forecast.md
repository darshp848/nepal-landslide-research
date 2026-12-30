> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# forecast track: what satellites and ground sensors can warn of

Status 23 Dec 2026. Steps 1, 2, 4 and 5 are done. **Step 3, the simulation, has not been run**: it is packaged for
the home cluster (`code/forecast/cluster/`) and awaits submission by the coordinator. Nothing below is a simulation
result. Labels: *measured* (our fit to published data), *reported* (a source says so), *assumed*, *inferred*.

## 1. Catalogue and schema
- `data/forecast/catalogue.csv` (flat) and `catalogue.json` (full): **73 records**. 46 catastrophic failures, 4 partial,
  23 slopes that crept or accelerated without failing (20 not failed, 2 mitigated, 1 still accelerating).
- Built by three helper agents from sources read this session. Basis per value: 833 full text, 159 abstract,
  122 secondary (news, agency pages, search summaries), 129 recalled from memory (mostly coordinates), 20 derived;
  see `field_basis` in each record. Unknown fields are empty: 31 records have a precursor duration, 32 a peak
  velocity, 9 a warning lead time.
- All 94 DOIs resolve on Crossref with matching first author and journal (`data/forecast/doi_check.json`). That
  confirms the citation, not that each number was read in it.
- Langtang Lirung 2026 is second-hand (event track notes, local preprint copies). The record keeps both ICIMOD's
  reported 40 cm of Sentinel-1 motion and Sah's null result, marked disputed.
- `data/forecast/schema.json`: a GeoJSON/STAC-style record. Each number carries provenance, uncertainty, detection
  limit and a status separating "below detection limit", "not observable" and "not examined". Separate arrays hold
  null observations, radar visibility per track and alerts with their outcome.

What the catalogue shows (reported, biased towards famous cases):
- Of 46 failures, the precursor was seen only in retrospect in 24, and looked for and not found in 3 (Marmolada 2022,
  Chamar 2026, Shuicheng 2019). So at least 3 of 42 examined failures (7 %) gave no usable precursor; that is a floor.
- A warning preceded 8 failures. Lead times: 0.5, 0.7, 2, 3, 5, 7, 9 and 33 days (median 4 days). In the records, each
  rests on ground instruments or direct observation, none on satellite radar.
- False alarms are documented where anyone kept count: Veslemannen had 16 evacuations, 15 without failure; Preonzo's
  first 2012 evacuation was lifted before the real one; La Clapière's forecast collapse never came; Brienz was
  evacuated for 62 weeks from November 2024.

## 2. Voight fits (measured)
54 series, 29 from failures and 25 from non-failed episodes, in `data/forecast/series/` (`index.json` gives the source
and method of each). Sources are open datasets (Preonzo, Veslemannen, Stampa, Barry Arm) and vector figures (Vajont,
La Clapière). `code/forecast/fit_voight.py` fits v = v_b + C·τ^(−p) with the failure time known, so α = 1 + 1/p.
Results in `data/forecast/fits.csv`, figure `figures/forecast_fits.png`.

| Slope | Sensors | α, median (range across sensors) | Acceleration timescale T* |
|---|---|---|---|
| Vajont 1963 | 4 | 1.91 (1.78 to 2.01) | not resolved, record starts inside the run-up |
| Preonzo 2012 | 10 | 1.92 (1.85 to 2.14; one at 2.99) | 280 to 630 days |
| Veslemannen 2019 | 8 | 2.05 (2.02 to 2.65; outliers 1.45, 4.58) | 14 to 62 days (one outlier point dropped) |
| Stampa 2023 | 7 | 2.02 (1.83 to 2.11) | 21 to 128 days where resolved |

Bootstrap 16 to 84 % intervals per sensor are about ±0.05 to ±0.2. Published hanging-glacier fits (Faillettaz et
al.) convert to α of 1.5 to 1.95 (`series/published_exponents.json`, derived). Four rock slopes is a thin basis: the
prior used is α = 2.0 ± 0.2 and T* log-normal, median 100 days, spread a factor of 3.7; the simulation varies both.
Stampa's time zero is data-defined and Vajont's is the authors' fitted critical time (±1.5 days).

## 3. The negative class on the same sensors (measured)
12-day mean velocity, failure run-up against earlier episodes that did not fail:
- Veslemannen radar point 1: the 2018 episode peaked at 243 mm/day. The 2019 failure run-up was at 83 mm/day seven
  days before and 117 mm/day one day before. The non-failed episode was the faster one. Points 3 and 6 overlap too.
- Preonzo extensometers: the 2010 episode peaked at 3.3 to 5.4 mm/day; the 2012 run-up passed 5 to 17 mm/day seven
  days before failure. Here a fixed threshold separates the two, with about 7 days of lead.
- Episodes that did not fail reached 3 to 48 times the background rate (Veslemannen 2015 to 2018, Preonzo 2010);
  La Clapière 1987 reached up to 17 times.

So velocity alone separates failure from non-failure at one site and not at the other.

## 4. What radar can follow (arithmetic, `data/forecast/baserate.txt` part A; sensor noise is assumed)
One interferogram loses phase when line-of-sight motion per revisit passes a quarter wavelength across a sharp boundary.
- Sentinel-1, 12-day pairs: usable from about 0.17 mm/day (48-day stack, 4 mm noise) to 1.16 mm/day. Offset tracking
  takes over near 42 mm/day. In between it is blind.
- NISAR, 12-day pairs: about 0.42 to 4.96 mm/day, then blind to about 58 mm/day.
- Halving the revisit doubles the upper limit.
- Reported Langtang rates (8.3 and 12.5 mm/day) are 100 and 150 mm per 12-day pair, against limits of 13.9 mm (C) and
  59.5 mm (L). Inferred: C-band at 12 days could not follow that motion, which fits Sah's "bounded at both ends"
  window; NISAR could only if the displacement gradient was smooth.
- Inferred from the model: a slope creeping at 0.1 mm/day with T* = 100 days and α = 2 leaves the Sentinel-1 phase
  window about 9 days before failure. Two pairs plus two days of latency need 26. Twelve-day C-band can raise a
  "watch" weeks ahead and cannot supply the "run".

## 5. Warning probability
**Idealised limit only** (perfect continuous sensor, no noise; closed form, `baserate.txt` part B). Lead time is
T*/(K−1)^(1/p) for ratio threshold K; false alarms are episodes whose peak exceeds K.

| Prior (assumed episode statistics) | False alarms per slope-year | P(warning ≥ 1 / 3 / 7 / 14 days) |
|---|---|---|
| base | 0.1 | 0.99 / 0.92 / 0.78 / 0.60 |
| base | 0.01 | 0.81 / 0.56 / 0.33 / 0.18 |
| short run-ups (T* median 30 days) | 0.01 | 0.53 / 0.25 / 0.10 / 0.04 |
| episodes as at the monitored sites | 0.01 | 0.55 / 0.28 / 0.13 / 0.06 |

These are upper bounds for any real sensor and exclude failures with no precursor (multiply by at most 0.93). The
answer moves by a factor of 2 to 5 with the prior, mostly with the episode statistics of the creeping population,
the least known input.

**Simulation package** (not run): `code/forecast/cluster/` (`sim.py`, `prior.json`, `README.md`, `requirements.txt`,
`smoke_test.py`). It samples analytic displacement histories at each sensor's acquisition times with noise,
aliasing, offset-tracking fallback, snow and monsoon dropouts, layover, latency and two-pair persistence. It covers
C and L band at 12, 6, 3 and 1 day, Sentinel-1 alone, NISAR alone, both, ground sensors everywhere and four
satellite-cue-then-ground variants, over 12 prior scenarios. Only the smoke test ran locally (60 + 60 slopes, 3.7 s;
its analytic lead-time check agrees to 0.05 day). Estimates, extrapolated and not measured: 1 core and under 2 GB
per job, 15 to 40 minutes per scenario at 10,000 + 10,000 slopes.

## 6. Base rate (`baserate.txt` part C)
False alarms per true one = fa·(1−q)/(sens·q), independent of N. With 10,000 moving slopes:
- q = 10⁻³ failures per slope-year, sensitivity 0.8, false-alarm probability 0.01 per slope-year: 8 true and 100 false
  alerts a year, 12.5 false per true. At q = 10⁻⁴: 125 per true.
- One false per true at q = 10⁻³ needs one false "run" per 1,250 slope-years.
- Two tiers (watch 0.9 / 0.2, then run 0.9 / 0.01): about 2,000 slopes on watch, 8.1 true and 20 false runs, 2.5 per
  true if the tiers err independently. If the slopes that trip "watch" are five times likelier to trip "run", 12 per
  true. The second tier helps only as far as it measures something the first did not.
q for High Mountain Asia is not known; these are scenarios, not estimates.

## 7. Machine learning
The catalogue cannot support a ranking model, and the test says so (`code/forecast/ml_baseline.py`, leave-one-out
logistic regression): peak velocity AUC 0.32 (95 % 0.14 to 0.51, n = 32), background velocity 0.61 (0.37 to 0.83,
n = 28), volume 0.15, ice or permafrost 0.41. Failures enter because they failed and non-failures because they move
fast, so the labels encode selection. The smallest model worth building works on episodes, not slopes: logistic
regression or small boosted trees on about six features per acceleration episode (velocity ratio at two window
lengths, persistence of acceleration, straightness of inverse velocity, season, coherence loss, visibility),
validated by leaving whole slopes out. It needs hundreds of labelled episodes; we have about ten.

## Limits
- No simulation results until the cluster run.
- Much of the catalogue is abstract-level or second-hand; no second reader has checked it.
- Fits come from four ground-monitored European slopes. No High Mountain Asia series.
- Sensor noise, dropout and visibility fractions are assumed.

## Next
1. Run the cluster package; replace section 5 with its `summary.csv`.
2. Download Leinauer's 14-failure collection by hand (doi:10.14459/2023mp1688868, bot check) and refit.
3. Collect non-failed episodes systematically (NVE, Swiss cantonal archives).
4. Put the radar and insar tracks' measured visibility and noise into `prior.json`.
