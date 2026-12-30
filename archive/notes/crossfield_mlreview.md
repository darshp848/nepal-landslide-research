> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Tools from other fields for track mlreview

## Bottlenecks, stated generally

**B1. Rare events, many units.** How do you certify a false-alarm rate when thousands of units are watched and about 1 in 10,000 fails yearly?

**B2. Cases chosen by outcome.** How do you test a warning sign using only failed units?

**B3. Unknown blind spots.** What does "nothing seen" mean when a gappy, noisy instrument may miss the signal?

## Kept, in rank order

Hours: my estimates. "None found": my searches only.

### 1. Drug safety: [Schuemie 2023](https://doi.org/10.1002/sim.9631) (B1, B2)
- **Does:** Runs the same analysis on dozens of comparisons with no true effect. Uses their spread to reset the threshold, allowing for repeated looks.
- **Carries over:** Unfailed creeping slopes fit. In one vaccine design, false alarms fell from 28% to 5.4% (target 5%).
- **Could break:** Controls must share the failing slopes' errors; [simulations](https://doi.org/10.1186/s12874-022-01687-6) found smaller gains with unsuitable ones.
- **Code:** [EmpiricalCalibration](https://cran.r-project.org/package=EmpiricalCalibration), Apache 2.0.
- **Smallest test:** Score Dahal's 416 slow slopes in LiCSAR (coverage unchecked). Calibrate on half; the rest should alarm near 5%. 24 hours.
- **Read in full:** yes. **Already used:** [control glaciers](https://doi.org/10.21203/rs.3.rs-11708481/v1), but no calibrated threshold found.

### 2. Epilepsy: [Andrzejak 2026](https://doi.org/10.1002/epi.70158) (B2)
- **Does:** Scores warnings by events caught against time spent in alarm. Compares them with several random forecasters.
- **Carries over:** It needs only alarm times and event dates.
- **Could break:** With one failure, a rule in alarm 20% of the time cannot beat p = 0.2. One random forecaster caught 79% of events in alarm 42% of the time.
- **Code:** [CORA archive](https://doi.org/10.34810/data2899), CC BY-NC 4.0 (catalogue record; archive page refused me).
- **Smallest test:** Replay one fixed rule on the open Achoma series; report alarm time. 12 hours.
- **Read in full:** yes. **Already used:** none found.

### 3. Exoplanets: [Thompson 2018](https://doi.org/10.3847/1538-4365/aab4f9) (B3, B1)
- **Does:** Plants fake signals in real data to measure misses. Flips and reorders real data to measure false finds.
- **Carries over:** Both need only our archive and a fixed detector.
- **Could break:** Flipped noise must resemble real noise; snow may not. Its hardest cases were 37% reliable (24–51% across noise sets).
- **Code:** [Robovetter](https://github.com/nasa/kepler-robovetter), NASA Open Source Agreement; copy the design only.
- **Smallest test:** Plant, flip and reorder 50 ISSLIDE interferograms. 40 hours.
- **Read in full:** no; method and reliability sections. **Already used:** partly, as [simulated radar noise](https://doi.org/10.1002/essoar.10509995.1) (not read in full); no flipping found.

### 4. Gravitational waves, neuroscience: [Liang 2025](https://doi.org/10.48550/arXiv.2512.17372), preprint (B1)
- **Does:** Slides one sensor's record against another's to count chance coincidences. Proves when to trust that count.
- **Carries over:** Seismic stations KKN and EVN form such a pair.
- **Could break:** It failed badly at the end of drifting records, where build-up alarms sit. Shared storms also hurt.
- **Code:** [notebooks](https://github.com/RuitingL/coincidence-detection), no licence found; rewrite it.
- **Smallest test:** Slide one quiet month by whole days, minus known earthquakes. 16 hours.
- **Read in full:** main text, not proofs. **Already used:** none found for collapses.

### 5. Sequential statistics: [Dandapanthula 2025](https://doi.org/10.48550/arXiv.2501.04130), preprint (B1)
- **Does:** Keeps a running evidence score per unit. Limits the false share of alarms, even across dependent units.
- **Carries over:** Same problem range-wide.
- **Could break:** Each score needs a valid "no change" model. [Ramdas 2026](https://doi.org/10.48550/arXiv.2612.19498) shows a long average false-alarm wait can mean nothing.
- **Code:** [Python](https://github.com/sanjitdp/multistream-change-detectors), MIT.
- **Smallest test:** Run it on test 1's slopes. 20 hours.
- **Read in full:** no; method, tests, discussion. **Already used:** none found on radar.
- **Computed here:** using motion direction alone, 4,775 units need 33 straight looks (13 months) at the paper's 1.5-fold evidence per look. At the 2-fold maximum: 20, but one contrary look resets it. Both allow 10% false discoveries over 30 looks.

## Nothing kept

- **Ecology:** slowing-down signals were [tried on a landslide](https://doi.org/10.1061/%28asce%29nh.1527-6996.0000179) (not read in full); [picking collapsed cases creates false ones](https://doi.org/10.1098/rspb.2012.2085).
- **Positive-unlabelled learning:** [already used](https://doi.org/10.21203/rs.3.rs-10786241/v1) (not read in full) for susceptibility; gives no alarm rate.
- **Finance:** its bubble model [already reached landslides](https://doi.org/10.1038/s43247-025-02369-z) (not read in full).
- **Nuclear-test monitoring, fraud, medical screening, disk failure:** abstracts only; nothing better.

**Start:** test 2, then 1.
