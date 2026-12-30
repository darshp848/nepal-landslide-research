> **Historical project record.** AI-generated analysis or review, December 2026. The [project guide](../README.md) records later changes and limitations.

# Where mountain-collapse warning could advance

**My bet is that we can identify a destructive collapse, determine which valley it threatens and deliver a warning within two minutes of initiation.** Predicting collapse hours beforehand is the higher scientific prize, but I would fund it separately.

I used only the requested files. Prior-art comparisons below are from those notes and my existing knowledge. I have not independently searched the literature. None is a claim of novelty.

## 1. Two assumptions holding the field back

**Velocity is a sufficient description of instability.** A slope can accelerate because forcing increased, or because its remaining resistance decreased. Those are fundamentally different states. Veslemannen's unsuccessful 2018 acceleration exceeded its 2019 pre-failure velocity. I would measure changing mechanical response instead.

**The unit of warning is the slope.** For downstream populations, the natural unit is the drainage network. Thousands of potential sources converge into relatively few corridors. Instrumenting those corridors buys coverage of unknown sources, radar shadows and failures without detectable precursors.

## 2. Ten ideas, in investment order

Each experiment is a proposed four-week student project using open data or inexpensive equipment. Costs are estimates. Pass marks are proposed screening criteria.

### 1. Recognize a valley by its bends

A moving mass accelerating around bends changes the direction of force it applies to Earth. Generate predicted seismic force sequences from terrain before examining waveforms, then compete valleys against each other and against earthquake explanations.

- **Scale:** At 48 m/s, the mass travels 4.3 km in 90 seconds.
- **Closest:** Landslide single-force seismic inversion. High confidence in precedent, uncertain at short latency.
- **Kill test:** Replay open seismic records for Tsangbu Ri and Chamar against 50 neighbouring routes. Both correct corridors must rank first within 90 seconds, with zero triggers across 90 background days. Include earthquakes. **$0–200.**

### 2. Measure the advancing front directly

Place two vibration stations along a channel and estimate the passage time of the moving source. Reject simultaneous shaking and sources travelling upstream.

- **Scale:** Stations 1 km apart should see approximately 21 seconds of separation at 48 m/s.
- **Closest:** Debris-flow geophone networks, including Alpine systems. High confidence.
- **Kill test:** Build three synchronized nodes and replay recorded vibrations through ground-coupled actuators. Recover direction and speed within 25% in 90/100 blind trials, with fewer than two false triggers in 100 nuisance trials. **$900.**

### 3. Put the warning decision inside the village

Store authenticated trigger rules, local evacuation instructions and expiry times at each receiver. A tiny radio packet activates local warnings even after upstream infrastructure and internet connectivity fail.

- **Scale:** A 32-byte payload takes 0.26 seconds at 1 kb/s before overhead.
- **Closest:** Earthquake warning receivers and decentralized flood sirens. High confidence.
- **Kill test:** Build six receivers. Disconnect internet, remove one relay and randomly interrupt power. Require 99% delivery within 15 seconds across 1,000 simulated alerts, with zero stale activations. **$1,200.**

### 4. Detect fracture populations becoming organized

Search continuously for newly repeating seismic families without using the eventual collapse as a template. Require increasing repetition and consistent relative arrival times at multiple stations.

- **Scale:** Kakani reportedly recorded approximately 92 matches in the final nine hours.
- **Closest:** Esfahani, Adhikari and earthquake repeater detection. High confidence.
- **Kill test:** Blind chronological replay of KKN and EVN where available. Require ten minutes of advance warning and no more than one false watch per 90 days. Compare against event counts alone. **$0.**

### 5. Turn air and ground into a rangefinder

Measure seismic and infrasonic arrivals from the same impact. Their travel-time difference estimates distance, helping distinguish a progressing collapse from stationary machinery or distant earthquakes.

- **Scale:** At 5 km, assuming 3 km/s ground waves and 340 m/s sound, separation is approximately 13 seconds.
- **Closest:** Volcano seismo-acoustic monitoring and avalanche infrasound. High confidence.
- **Kill test:** Build two paired sensors and record permitted quarry blasts or other known impulsive sources. Require median distance error below 25% over 20 events. Mountain acoustic propagation may kill this. **$1,400.**

### 6. Instrument destruction itself

Deploy inexpensive sacrificial channel-crossing continuity loops with independently powered bank transmitters. Ordered breakage confirms passage even when vibration signatures are ambiguous.

- **Scale:** Three crossings spaced 500 m apart give approximately 21 seconds of progression.
- **Closest:** Debris-flow tripwires. High confidence.
- **Kill test:** Build a recirculating miniature channel with breakaway contacts. Detect 29/30 debris releases while rejecting 100 ordinary-flow, isolated-break and communications-loss trials. **$600.**

### 7. Measure failure to recover

Treat rainfall, melting and shaking as repeated mechanical loading experiments. Estimate whether velocity returns progressively less completely to baseline after equivalent forcing ends.

- **Scale:** Your non-failing episodes reached 3–48 times background speed, providing substantial excitation.
- **Closest:** Hydromechanical response modelling and critical slowing down. Medium confidence.
- **Kill test:** Use open Veslemannen and Preonzo histories with meteorological records. Require recovery metrics to outperform velocity at equal alarm duration on held-out sites, detecting both failures at least an hour early. **$0.**

### 8. Listen for disappearing stiffness

Track a rock mass's resonant frequencies relative to adjacent stable rock using ambient vibrations. Persistent softening could reveal deteriorating connections before displacement becomes exceptional.

- **Scale:** Since frequency scales approximately with square-root stiffness, a 10% stiffness loss implies a 5% frequency decrease at constant mass.
- **Closest:** Ambient seismic monitoring of unstable rock columns. High confidence.
- **Kill test:** Instrument a progressively loosened rock-block analogue through temperature and wetting cycles. Detect 10% stiffness changes in 90% of blind trials with under 5% false positives. **$800.** Scaling remains uncertain.

### 9. Use radar to allocate attention dynamically

Convert uncertain fast-motion detections into temporary changes in seismic processing sensitivity for the corresponding catchments. Automatically expire the heightened watch unless independent evidence accumulates.

- **Scale:** Your strongest NISAR pair became public 26 hours before collapse, potentially enough for automatic reconfiguration.
- **Closest:** Two-stage warning systems and adaptive surveillance. Medium confidence.
- **Kill test:** Replay actual publication timestamps and archived seismic noise. Require twice the injected-event recovery at unchanged network-wide false-alarm rate versus uniform sensitivity. **$0.**

### 10. Detect the loss of internal independence

Measure whether previously independent parts of an accelerating slope begin moving together. A growing mechanically coupled region might distinguish impending bulk release from localized seasonal sliding.

- **Scale:** Eight instruments provide 28 pairwise relationships, although these are dependent.
- **Closest:** Structural modal analysis and spatial failure localization. Medium confidence.
- **Kill test:** Test residual synchronization after removing common weather forcing on your multisensor histories. Require improvement over acceleration alone on both held-out failure sites without additional false episodes. **$0.**

## 3. Expected warning value

My illustrative weights assume 100 exposed people each at the port, Syabrubesi and Betrawati, midpoint arrivals of 7.7, 18 and 48 minutes, three minutes to escape, and baseline receipt at +38 minutes.

Score = **additional usable warning minutes × people reached × probability of operational success**, summed across towns.

| Rank | Idea | Receipt, min | Reach per town | Success | Expected person-min |
|---|---|---:|---:|---:|---:|
| 1 | Valley bends | +2 | 80 | 42% | 1,737 |
| 2 | Advancing front | +4 | 80 | 42% | 1,536 |
| 3 | Local receivers | +3 | 55 | 55% | 1,473 |
| 4 | Fracture families | −10 | 80 | 16% | 1,123 |
| 5 | Air–ground ranging | +3 | 70 | 30% | 1,023 |
| 6 | Sacrificial loops | +6 | 65 | 30% | 800 |
| 7 | Recovery | −60 | 60 | 5% | 713 |
| 8 | Stiffness | −120 | 50 | 3% | 627 |
| 9 | Radar allocation | +2 | 80 | 13% | 538 |
| 10 | Synchronization | −30 | 60 | 5% | 443 |

Negative times precede failure. **All probabilities, reach and proposed receipt times are subjective assumptions.** Scores overlap and cannot be added. False-alarm acceptability is included in success probability. None of these experiments can certify operational reliability in four weeks.

## 4. The bet

**Fund valley recognition first.** Existing seismic infrastructure could cover many unknown sources without installing instruments above every settlement.

Its advantage disappears below 37% success probability. Drop it if terrain-constrained inversion cannot beat a simpler seismic energy-and-duration detector at equal false-alarm rates, or if the decisive bends occur too late. Then fund paired channel sensors.

## 5. What I would stop

| Effort | Decision |
|---|---|
| Valley alarm software | Continue. Measure end-to-end delivery latency. |
| Cheap valley sensor | Continue. Prioritize direction and progression. |
| Sensor placement | Continue. Optimize expected usable person-minutes under outages. |
| Fast-mover radar detector | Finish the blinded equal-search controls. Then restrict to surveillance. |
| Machine-learning scanner | **Stop.** Selection bias and insufficient independent failures dominate. |
| Slope catalogue | **Stop expanding famous cases.** Collect continuous non-failure exposure instead. |
| Fell-versus-creeping study | Continue. Highest-value precursor science. Test recovery and coupling. |

The harshest conclusion is that **another convincing retrospective precursor will change very little**. A detector that survives a year of ordinary Himalayan disturbances and reliably reaches people within minutes would change the field.
