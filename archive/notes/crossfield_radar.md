> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Methods from other fields for the radar track

**The top idea was tried and failed its own usefulness rule.** Number 2 is the best next step; it needs no new data. The CSV has more detail.

## Bottlenecks in general terms
- **B1.** Several imperfect observers with known blind spots all report nothing. How sure is "nothing there"?
- **B2.** One unit may have changed slightly in its last few readings, and its comparison units drift. What change can be claimed at an honest false-alarm rate?
- **B3.** Surfaces hide each other. Which few viewpoints show the most?

## Ranked papers

**1. Economics, B2:** [Chernozhukov 2021](https://doi.org/10.1080/01621459.2021.1920957). It predicts one unit from a weighted mix of others, assuming no change. It then shuffles time blocks of the leftovers to get a p value.
- *Carries over:* one slope, many controls, few late passes.
- *Could break:* drift the controls do not share; false alarms then soar in its own simulations.
- *Code:* `scinference`, GPL-3.0. *Test:* X1 below, 3 h. *Read:* all but some proofs.

**2. Search theory, B1:** [Stone 2014](https://doi.org/10.1214/13-STS420). It maps where a lost aircraft may lie. Each failed search lowers a place's chance by how well that search could have seen it.
- *Carries over:* our blind-spot map supplies "could have seen it".
- *Could break:* overrated detection; beacons that had probably failed misled this search.
- *Code:* none found. *Test:* merge the three orbits' nulls into one probability per pixel, 6 h. *Read:* in full.

**3. Astronomy, B1 and B2:** [Christiansen 2020](https://doi.org/10.3847/1538-3881/abab0b). It adds 146,295 artificial planet signals to raw telescope pixels. The share recovered gives a detection curve.
- *Carries over:* noise differs by slope and orbit, as by star.
- *Could break:* artificial signals unlike real failures.
- *Code:* `KeplerPORTs`, NASA Open Source Agreement. *Test:* add slow changes to control pixels, 8 h. *Read:* nearly all.

**4. Neuroimaging, B2:** [Eklund 2016](https://doi.org/10.1073/pnas.1602413113). It runs standard brain-scan tests on people doing nothing and counts false findings. Tests assuming smooth noise fail badly; shuffling mostly holds.
- *Carries over:* range-wide scans have many correlated neighbours.
- *Could break:* slopes are not freely interchangeable.
- *Code:* public scripts, licence not checked. *Test:* count alarmed clusters in 2017-2025, 10 h. *Read:* most of the authors' preprint, not the journal version.

**5. Biosecurity, B1:** [Barnes 2021](https://doi.org/10.1111/2041-210X.13697). It gives the chance that a pest is gone after repeated empty surveys. It allows for growth between surveys.
- *Carries over:* passes are repeated surveys.
- *Could break:* passes share one blind spot, so they are not independent. [Welsh 2013](https://doi.org/10.1371/journal.pone.0052015) (not read in full) shows related models can mislead badly.
- *Code:* R, on Zenodo; licence page would not open. *Test:* compare 1, 5 and 10 empty passes, 3 h. *Read:* in full.

**6. Robotics, B3:** [Lauri 2020](https://doi.org/10.1109/LRA.2020.3007445). It picks camera views one at a time, rewarding only what is newly seen. This is proven to reach at least half the best score.
- *Carries over:* layover and shadow are the same hiding problem.
- *Could break:* orbits are few and fixed.
- *Code:* none found. *Test:* rank added viewing directions, 4 h. *Read:* in full.

## Already used on landslides or radar?
Short searches only; linked papers not read in full.
- **1:** on [optical images](https://doi.org/10.1002/eap.2264); no landslide or radar use found.
- **2:** none found.
- **3:** [simulated signals](https://doi.org/10.1029/2019GL084993) in volcano radar.
- **4:** shuffling in [radar change detection](https://doi.org/10.1109/TGRS.2024.3407574).
- **5:** related models in a [landslide preprint](https://doi.org/10.48550/arXiv.2611.12437).
- **6:** [radar visibility planning](https://doi.org/10.1109/TGRS.2024.3487050) exists.

## Nothing better found
Genomics' [control-gene correction](https://doi.org/10.1093/biostatistics/kxr034) (not read in full) resembles our control median. Hospital-alarm work concerned staffing and devices.

## Exploratory test X1
Registered tests are unchanged. X1 had to cut the change needed for 95 % detection by 20 % in every series.

| Series | Registered (dB) | X1 (dB) |
|---|---|---|
| 19D VV | 1.30 | 1.17 |
| 19D VH | 1.17 | 1.22 |
| 121D VV | 3.99 | 1.27 |
| 121D VH | 2.75 | 1.38 |

It failed on 19D. False alarms were 3 to 7 % (5 % intended), and the slope did not alarm. The 121D gain deserves a registered test elsewhere.
