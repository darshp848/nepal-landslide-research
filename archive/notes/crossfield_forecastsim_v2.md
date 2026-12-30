> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Methods from other fields for forecastsim

## Bottlenecks as general problems
- **B1.** Warn of a terminal event at a very low false-alarm rate when many healthy units show temporary run-ups that look the same until they stop.
- **B2.** The sensor drops out because the quantity changes fast, so silence is ambiguous.
- **B3.** Set thresholds and state uncertainty from a handful of failures, chosen because they failed.

## Ranked ideas
**1. Medical statistics (rare diseases).** Friede et al. (2017), [10.1002/jrsm.1217](https://doi.org/10.1002/jrsm.1217). Pools three to ten noisy studies while admitting that they truly differ, using a weak prior on how much they differ. Simulations show ordinary intervals are too narrow with so few studies. *Helps B3.* *Could break:* Assumes exchangeable units. *Effort:* 3 h (done).

**2. Epilepsy (seizure forecasting).** Abbasi et al. (2026, preprint), [10.48550/arXiv.2612.08439](https://doi.org/10.48550/arXiv.2612.08439). Gives chance levels for a device that can say warning, low risk or 'I don't know'. A test shifts the device's timeline against the events and showed that part of the apparent skill came from the clock alone. *Helps B2, B1.* *Could break:* Needs many events per patient. *Effort:* 4 h.

**3. Control engineering (tracking).** Loumponias and Tsaklidis (2020, preprint), [10.48550/arXiv.2002.08597](https://doi.org/10.48550/arXiv.2002.08597). When a sensor saturates, the filter uses the fact that the value lies beyond the limit instead of dropping it. It beat a standard filter clearly in simulation, slightly on video. *Helps B2.* *Could break:* Phase is also lost for harmless reasons (snow, plants), so a loss is not proof of speed. *Effort:* 8 h.

**4. Machine learning (risk control).** Angelopoulos et al. (2025), [10.1214/24-AOAS1998](https://doi.org/10.1214/24-AOAS1998). Tests each candidate threshold on held-out data and keeps only those whose error rate is proven below a limit at a chosen confidence. *Helps B3, B1.* *Could break:* Held-out units must resemble future ones. *Effort:* 2 h.

**5. Sequential statistics (change detection).** Chen et al. (2024, preprint), [10.48550/arXiv.2405.00842](https://doi.org/10.48550/arXiv.2405.00842). Runs two running scores, one for 'something changed' and one for 'it is the bad change'. It alarms only when both are high, and shows when a single score must fail. *Helps B1.* *Could break:* Needs the two changes to differ statistically. *Effort:* 10 h.

**6. Ecology (tipping points).** Boettiger and Hastings (2012), [10.1098/rspb.2012.2085](https://doi.org/10.1098/rspb.2012.2085). Simulates systems that collapse purely by chance and shows that picking collapsed cases afterwards makes warning signs look real. *Helps B3.* *Could break:* Their collapses are random. *Effort:* 3 h.

The CSV adds why each should carry over, code and licence, the smallest test and how much I read. My searches found none of ideas 1 to 5 in use on landslides, apart from ordinary Kalman filters; I did not search for idea 6.

## Exploratory test of idea 1 (separate from the frozen run)
The plan and pass rule were written first (`explore_plan.md`). I pooled the four failed slopes, drew 40 plausible exponent and time-scale sets, and reran the base case (6,000 + 6,000 slopes each).

| Warned ≥ 7 d, at most 0.1 false alarms a year | Main run, 95 % | Four-slope uncertainty, 95 % |
|---|---|---|
| Satellite only | 10.9–11.7 % | 4.6–20.4 % |
| Two-tier | 38.1–39.4 % | 20.8–58.1 % |

**It passes:** the range is 20 to 29 times wider than the main interval, against a required 2. Doubling the prior on spread changes little. Each slope lies inside the range predicted from the others, a weak check with four slopes. The time scale rests on three slopes, because Vajont's is unresolved. The arrested run-up rate is still not varied.

## Fields with nothing directly useful
- **Bearings and batteries:** the methods found assume wear has begun and many units were run to failure.
- **Creep rupture and acoustic emission:** same acceleration law as here; the closest new paper ([2603.16419](https://arxiv.org/abs/2603.16419)) needs acoustic data we lack.
- **Survival and joint models:** a good fit in principle (JMbayes2 is public) but need far more than four failures.
- **Intensive-care alarms:** same event-based scoring as ours; training needs thousands of events.
- **Finance:** the crash model is already applied to Preonzo, Veslemannen and Stampa in a [2026 preprint](https://doi.org/10.5194/egusphere-2026-2565).
- **Reliability engineering:** I looked only at rare-event simulation, which was not needed.

Judged from search results, not full papers.
