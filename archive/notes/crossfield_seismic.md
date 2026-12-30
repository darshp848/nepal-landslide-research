> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Methods from other fields: track seismic

**Top idea, tried here:** time slides from gravitational-wave searches. The result supports the two-station signal in the last hours.

## Bottlenecks in general terms

- **B1, one success:** a cluster of weak paired detections precedes one rare event. How often would it appear by chance, when background rates drift and the rule was chosen afterwards?
- **B2, drifting stream:** raise an alarm quickly at a promised false-alarm rate when neither background nor change can be modelled.
- **B3, poor geometry:** locate a faint source with a few sensors nearly on one line, some silently degraded.

## Ranked ideas

Full fields, including licences, are in `crossfield_seismic.csv`.

1. **Time slides (gravitational waves, B1).** [Wąs et al. 2010](https://doi.org/10.1088/0264-9381/27/1/015005). Shift one detector by impossible delays and count what still coincides: that is the chance background. *Could break:* rates that change faster than the shift. The paper also shows that adding slides stops helping. *Code:* PyCBC, GPL-3. *Effort:* 3 h, done. *Read:* main text.
2. **Several chance models (epilepsy forecasting, B1).** [Andrzejak et al. 2026](https://doi.org/10.1002/epi.70158). Test a forecast against many kinds of random forecaster, not one. A purely random one reached 79% sensitivity while alarming 42% of the time. *Could break:* one collapse gives almost no power. *Code:* none found. *Test:* count alerts in clustered random series, 6 h. *Read:* methods, main results, discussion.
3. **E-detectors (sequential statistics, B2).** [Shin et al. 2023](https://doi.org/10.51387/23-NEJSDS51). Accumulate evidence against "normal" and alarm at a fixed level. This guarantees the average time between false alarms. *Could break:* the true background exceeds the assumed limit. *Code:* R on GitHub, licence unconfirmed. *Test:* daily two-station counts, 10 h. *Read:* automatic summary only.
4. **Space–time permutation scan (disease surveillance, B1, B2).** [Kulldorff et al. 2005](https://doi.org/10.1371/journal.pmed.0020059). Find places with more than their share of cases by shuffling dates. No population data are needed. *Could break:* data gaps cause false alarms. *Code:* SaTScan, free, own licence. *Test:* locate 2026 events first, 25 h. *Read:* methods, discussion.
5. **Placebo-test design (political science, B1).** [Eggers et al. 2023](https://doi.org/10.1111/ajps.12818). Sort placebo tests by what is faked, and state when passing means anything. *Could break:* a weak placebo always passes. *Code:* Harvard Dataverse, licence unchecked. *Test:* state the power of each of our controls, 4 h. *Read:* automatic summary only.
6. **Burst-finder benchmark (neuroscience, B2).** [Cotterill et al. 2016](https://doi.org/10.1152/jn.00093.2016). Run eight burst finders on synthetic series, including drifting rates without bursts, where some invent them. *Could break:* neurons fire far more often than our events. *Code:* R on GitHub, no formal licence. *Test:* its fixed-threshold method on our event times, 5 h. *Read:* methods, part of results.

## Nothing useful

- **Underwater acoustics (B3):** the closest paper needs eight sensors and moving sources ([Pfenninger et al. 2026](https://doi.org/10.1121/10.0045549), abstract only). First-wave direction at one three-component station solved our case.
- **Low-cost sensor networks (B3):** drift checks need instruments that meet ([Delaine et al. 2022](https://doi.org/10.1109/TASE.2022.3182289), abstract only).

## Already used in our fields?

My searches were short, so "none found" is weak evidence.

- **1:** a relative exists. [Hardebeck et al. 2025](https://doi.org/10.1029/2025JB031566) shift event times to count false earthquake triggering (excerpt only). None found between stations for slope precursors.
- **3:** a relative was tried on [satellite data before earthquakes](https://doi.org/10.3390/s24113654) (excerpt only).
- **4:** yes, on [Italian landslides](https://doi.org/10.1080/17499518.2020.1861634) (record only).
- **2, 5, 6:** none found.

## Exploratory test T1: time slides

I wrote the plan before the run (`crossfield_plan.md`) and left the registered tests unchanged. EVN was shifted against KKN by 38 wrong delays of 60–600 s, and the last three hours were recounted.

| Events | True timing | Wrong timing, mean (maximum) |
|---|---|---|
| Strong (≥3×) | 9 | 2.1 (4) |
| All (≥2×) | 26 | 9.0 (15) |

- The true count beat every slide (p = 1/39 = 0.026, the smallest possible here), so both stations heard shared events.
- About a quarter of the summer's strong events are chance pairings, a weakness of the method in `seismic.md`.
- This does **not** show that the events came from this slope or foretold the collapse.
