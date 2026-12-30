> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# mlreview: can machine learning warn of large slope failures?

## Answer

No published system finds an unknown slope from satellite data and forecasts its collapse with a measured false-alarm rate. Machine learning is good at drawing outlines around slopes that already move. It has not been shown to tell a slope that will fail from one that creeps for centuries, because almost no study tests slopes that did not fail.

For Tsangbu Ri, controlled tests found nothing that singled out the slope. A small project should supply those controls, not another detector.

## Method

I searched Consensus, alphaXiv and the web, read the main papers in full-text passages, and checked every DOI. **Reported** numbers come from the cited work. **Computed here** marks my own arithmetic or server checks. Items seen only as abstracts say "(not read in full)".

## What exists

### Finding moving slopes

Detection works within a region. A neural network on raw Sentinel-1 interferograms found 109 of 117 labelled signals, but 37% of its boxes were wrong or misplaced ([Mondini 2026](https://doi.org/10.31223/x51b7t), preprint). Its test tiles were split at random within one area, so the score says little about new mountains. A classifier on Italian ground-motion data scored above 90% F1 for landslides, but only sorts areas already known to move ([Dong 2025](https://doi.org/10.1109/tgrs.2025.3635271)).

Real bulletins are noisier. In Valle d'Aosta, 2,724 of 3,324 yearly anomalies (82%) were noise or undetermined ([Confuorto 2021](https://doi.org/10.1016/j.jag.2021.102448)).

- **OPERA DISP-S1** updates within hours, but covers only North America ([Staniewicz 2026](https://doi.org/10.1109/tgrs.2026.3685947)). I found no landslide benchmark on it.
- **LiCSBAS and LiCSAR**: useful open tools; I found no tested slope-warning service built on them.
- **InFORM**, a self-supervised radar model, still lacks event-by-event validation ([Tiwari 2026](https://doi.org/10.48550/arxiv.2612.24040), preprint).
- **NISAR** kept coherence of 0.4–0.7 where Sentinel-1 had about 0.2 ([Sah 2026](https://doi.org/10.31223/x5qj8g), preprint). At Tsangbu Ri its pixel offsets showed 0.96 m in 24 days, yet no interval passed the 95th percentile of comparison areas ([Meena 2026](https://doi.org/10.5194/egusphere-2026-5462), preprint).

Method matters. Yearly Sentinel-1 anomaly maps reportedly showed the Blatten slope from 2021, while standard point-based processing missed it ([Manconi 2026](https://doi.org/10.1109/igarss60577.2026.11730605)) (not read in full).

### Forecasting failure

| Study | Cases | Result |
|---|---|---|
| [Zeng 2024](https://doi.org/10.1016/j.enggeo.2024.107771) (not read in full) | 30 failures, satellite | 11 accelerated visibly; 8 could be forecast |
| [Mohsenifard 2026](https://doi.org/10.1016/j.nhres.2026.11.011) (not read in full) | 110 failures, satellite | 77 detected; error about 25 days, 9–12 after ML; 2–4 of 14 test forecasts too late |
| [Leinauer 2023](https://doi.org/10.1038/s43247-023-00909-z) | 14 failures, mostly ground sensors | error −1 ± 17 h (sub-daily data), −1 ± 4 days (daily); false onset at 2 sites; 4% missed |
| [Sharifi 2024](https://doi.org/10.1007/s10346-024-02293-x) (not read in full) | 75 failures, replayed live | only 16% of inverse-velocity forecasts reached 50% accuracy, 4% reached 90% |
| [Tuladhar 2026](https://doi.org/10.1109/compsac69091.2026.00373) (not read in full) | Transformer and LSTM | R² 0.94 one step ahead, below zero at failure |

All but the last use slopes known to have failed. None of these five reports, in what I read, a false-alarm rate on stable slopes. [Zhou 2022](https://doi.org/10.1029/2021jb022957) claims to have located the Xinmo slope almost a year ahead without false alarms, after temporarily flagging four other spots. That is one landslide, not a rate.

![Published rates](../cloud/mlreview/fig1_published_rates.png)

### Seismic detection

Seismic networks detect a collapse; they do not predict it. Alaska's prototype reports slides about 3 minutes after onset. Of 28 detections since 2023, 7 were confirmed by imagery ([Karasözen 2025](https://doi.org/10.1029/2025gl115911)); the others are unconfirmed, not proven false. An Alpine classifier caught 60% of landslides at about 50% precision, or 90% at 28% ([Groult 2026](https://doi.org/10.1029/2024jf008208)). A Swiss replay gave three real and four false alarms ([Wenner 2021](https://doi.org/10.5194/nhess-21-339-2021)).

Precursor claims are weaker. Accelerating signals preceded Blatten by about 5 days, from one station and one event ([Esfahani 2026a](https://doi.org/10.1029/2025gl121175)). The "20 days" claim for Tsangbu Ri also uses one station, and its abstract reports no control period ([Esfahani 2026b](https://doi.org/10.1785/0320260063)) (not read in full).

### Systems running today

Working systems watch slopes already known to be dangerous, with ground sensors and people deciding.

- **Norway** requires at least [72 hours' warning](https://veiledere.nve.no/fjellskred/overvaking/kontinuerlig-overvaking/). Veslemannen had 16 red alerts and evacuations; 15 came without a collapse ([Kristensen 2021](https://doi.org/10.1007/s10346-020-01609-x)).
- **Brienz** was evacuated by 12 May 2023 and collapsed on 15 June ([Loew 2024](https://doi.org/10.1007/s10346-024-02380-z)). A later evacuation lasted [62 weeks](https://www.bluewin.ch/en/news/switzerland/after-62-weeks-brienz-can-be-entered-again-3066061.html).
- **Blatten** was [cleared](https://eos.org/thelandslideblog/blatten-1) nine days before the collapse.
- **Barry Arm** raises its level above 50 mm/day; its radar is analysed daily, [not in real time](https://dggs.alaska.gov/hazards/download/Barry_Arm_Tech_Ops_Plan_external_2026-04-29.pdf).
- **China** reports a 53-minute warning in Guizhou ([Fan 2019](https://doi.org/10.1007/s10346-019-01269-6)) (not read in full).
- **India and Nepal**: I found rainfall, lake and river warnings, but no running system for rock–ice collapse.

Costs are rarely published. At Preonzo, authors estimated CHF 100,000 per evacuation day ([Sättele 2015](https://doi.org/10.1007/s10346-015-0605-2)). `operating_systems.csv` has sensors, thresholds and delays.

### Tsangbu Ri

I saw no error estimate for [ICIMOD's 40 cm](https://www.icimod.org/what-we-do/gyirong-rasuwa-flood-2026/); its full report did not open. Sentinel-1 rates at the source ranked mid-range among 22 glaciers ([Ming 2026](https://doi.org/10.21203/rs.3.rs-11708481/v1), preprint). A two-site study found routine single 12-day pairs could not detect either collapse at its source ([Sah 2026](https://doi.org/10.31223/x58j72), preprint). Other groups do report acceleration, so this remains disputed.

### Foundation models

They help with mapping slides afterwards, but the gain depends on the inputs. Prithvi scored F1 60.7 against 59.7 for a plain U-Net on six bands, and 65.4 against 46.4 on fourteen, where the U-Net got worse ([Li 2025](https://doi.org/10.48550/arxiv.2511.04474), preprint). AlphaEarth scores are inflated by about 0.09 AUC when the event-year layer is used ([Du 2026](https://doi.org/10.31223/x5rb93), preprint). I found no evidence that any of these models helps warn before failure.

## The base-rate problem (computed here)

High Mountain Asia has 4,775 glacier units on [one screening list](https://doi.org/10.5281/zenodo.24216450). An [inventory](https://doi.org/10.5281/zenodo.10458200) gives 10 collapses of at least 10 million m³ without an earthquake trigger in 2000–2022: 0.43 a year (95% interval 0.21–0.80). A 1% yearly false-alarm rate would give 48 false alarms a year, so about 1 alarm in 300 would be real at Zeng's 37% catch rate. Satellites can rank slopes for inspection; they cannot justify evacuation alone.

![Base rate](../cloud/mlreview/fig2_base_rate.png)

## Ranked gaps

**1. Failing against creeping slopes, with controls.**
- *First experiment:* take 30 or more failures from 2016–2024, each matched to about 30 moving slopes in the same radar frame. Fix the rule on 10 failures, then test the rest.
- *Data:* LiCSAR, Zhong and Poggi inventories, Dahal's 416 slow-moving slopes.
- *Metric:* share caught at 1% false alarms per slope-year. Showing 1% needs about 300 clean slope-years; a useful 0.03% needs about 10,000.
- *Wrong if:* the share caught is no better than at random dates on the same slopes.

**2. A map of where radar could see motion at all.**
- *First experiment:* add known motion to real Sentinel-1 and NISAR pairs over 100 units, then all 4,775.
- *Data:* NISAR interferograms (free login), LiCSAR, Copernicus DEM.
- *Metric:* share of slopes where the motion is recovered 90% of the time, with lower and upper limits.
- *Wrong if:* NISAR adds under 10 percentage points to the best Sentinel-1 track.

**3. A placebo test of seismic build-up.**
- *First experiment:* rerun the published clustering on station NK.KKN for 100 random "failure dates".
- *Data:* open EarthScope waveforms; then Blatten and Chamoli if stations allow.
- *Metric:* rank of the real 24-day growth among placebo windows.
- *Wrong if:* 5% or more of the placebos grow as strongly.

**4. A Himalayan collapse alarm, replayed.**
- *First experiment:* replay known large collapses plus 12 ordinary months.
- *Data:* open stations within 1,500 km.
- *Metric:* delay and false alerts per month.
- *Wrong if:* the median delay exceeds 5 minutes, or false alerts exceed one a month.
- *Obstacle:* only 3 of the 14 nearest listed stations returned event data here. A Taiwanese team already [proposes a Tibet version](https://doi.org/10.64862/ajeg.2025.2sp.96.233) (not read in full). A 3–4 minute alert would have left about 4 minutes at the border port.

## Already done, or hopeless

- **Done:** YOLO or U-Net on velocity maps; post-event mapping; another inverse-velocity variant tested only on failures; another single-event look back at Tsangbu Ri.
- **Hopeless:** a failure date from 12-day radar alone; training a deep network on a few dozen failures; optical foundation models as precursors.

## Limits

- Several key papers were open only as abstracts, and many 2026 sources are preprints.
- LiCSAR's frames nearest the slope end between July 2024 and February 2025. NISAR and OPERA need a login, so I opened no 2026 interferograms.
- The collapse rate is approximate: 15 inventory entries lack a volume, and not every collapse came from the 4,775 units.
- Confuorto 2021 reached me as an automatic page summary; check its counts before reuse.
- I found no operating costs for Norway, China or Alaska.

## Next step

Build the matched failure-and-control list for gap 1 and publish the rule before looking at any test slope. Gap 3 is cheap and can run alongside.
