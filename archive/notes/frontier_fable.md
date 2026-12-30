> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Frontier, independent second opinion (Fable, 23 Dec 2026)

Labels: **M** measured or reported in our notes or a paper; **A** assumed by me; **I** inferred. Not a hazard assessment.

## 1. Assumptions that hold the field back
1. **Warning means predicting the day from displacement.** Veslemannen moved faster in a year it did not fall (M). Velocity is the wrong variable.
2. **Satellites are the sensor.** The useful change lasted hours (Tracy Arm, Langtang, Chamoli; M); NISAR data arrived 5-18 days late (M).
3. **Seismic networks are for earthquakes.** The centre logged M 4.4 and sent nothing (M). The collapse is its own loudest signal.
4. **One alarm, one action (evacuate).** That forces a near-zero false-alarm rate, which no method can meet (48 false per 0.4 true; M estimate).
5. **A human must approve.** 38 min to first SMS; the flow needed 7.7 min (M).
6. **Find the slope first.** People live in a few dozen valleys (A); slopes number thousands. Instrument the exposure, not the hazard.
7. **Success cases prove a precursor.** Nobody counts how often the same pattern leads to nothing.

## 2. Twenty-four ideas, nineteen killed
| # | Idea (source field) | Estimate | Fate |
|---|---|---|---|
| 1 | Phone accelerometers (crowd sensing) | Quake of M 4.4 at 20 km gives ~0.004 g (I); landslides radiate ~10x less high frequency (A) -> 0.0004 g, under phone noise ~0.001 g (A) | Dead |
| 2 | Infrasound array | 2.8 min to 58 km; seismic takes 10-20 s | Discriminator only |
| 3 | Geostationary dust images | 10 min scan + delivery >= 15 min; monsoon cloud | Dead |
| 4 | Commercial radar tasked on a cue | 12-48 h (A) against a 9 h run-up (M) | Dead |
| 5 | Sensors on every slope | 4,775 x $500 = $2.4M plus climbing, for 0.4 events/yr | Dead |
| 6 | Resonance tracking (bridge monitoring) | Reversible thermal swings of a few % equal the signal; needs on-slope sensor | Dead regionally |
| 7 | Ambient-noise velocity change | Seasonal 1-6 % (review) against a precursor of a few % | Dead regionally |
| 8 | Fibre sensing on the border cable | Interrogator >= $100k (A); cable is cut on arrival | Agency tool, not ours |
| 9 | Doppler radar per slope | >= $100k per site (A), slope unknown | Dead |
| 10 | Heat danger index (avalanche bulletins) | 40 dated events: a twofold lift gives p = 0.04, and no minutes; Chamoli fell in February | Dead |
| 11 | Animal tags | No controls, no animals at 5,000 m | Dead |
| 12 | Radio emission from cracking | Never detected at km range | Dead |
| 13 | Location-blind radar scanner with learning | 48 false per 0.4 true | Dead |
| 14 | Faster satellite revisit | Run-up is hours; delay is days | Dead as alarm |
| 15 | Inverse-velocity from space | Slope leaves the C-band window 9 days out; 26 needed (M) | Dead |
| 16 | Faster SMS | 679,295 messages at 100-500 per s (A) = 23-113 min; cell broadcast takes seconds, tested in Kathmandu 23 Nov 2026 (news) | Not research; lobby |
| 17 | Cameras at glacier snouts | Dark or cloud over half the time (A) | Dead as primary |
| 18 | Slope ranking from the catalogue | AUC 0.32 (M) | Dead |
| 19 | Watch after small nearby quakes | One case (ML 2.5, 17 min before) | Dead, log it |
| 20-24 | Survivors, below | | |

## 3. Has it been done? (18 DOIs verified in Scite, none retracted)
- **Detect and tell:** proposed, not operating. Cook 2021 (10.1126/science.abj1227) showed Chamoli could have been flagged within minutes; Alaska runs a three-minute prototype (10.1785/0320230044; 10.1029/2025jf008577); Taiwan's system is proposed for Tibet (10.64862/ajeg.2025.2sp.96.233); Adhikari 2026 asks for it in Nepal (10.26443/seismica.v5i2.3433). I found no false-alarm rate per year for Himalayan data. Confidence 75 %.
- **Last-hours seismic run-up:** seen afterwards at Nuugaatsiaq (10.1002/2017gl076730; found blind in 10.1038/s41467-020-17841-x), Blatten (10.1029/2025gl121175), Langtang (10.1785/0320260063), Chamoli (10.1038/s41598-022-07491-y). The confounder is published: glaciers produce week-long swarms of repeating events after snowfall, 150,000 events in a decade at Rainier (10.1002/2014jf003086; also 10.1029/2022jf006837). **Nobody has reported how often a run-up detector fires on control years.** Confidence 70 %; full texts not all read.
- **Open low-cost data in Nepal:** 22 school seismometers, public (10.3389/feart.2020.00073); a cluster near Kathmandu gave direction for both 2026 events (preprint 10.22541/essoar.15012693/v1).
- **Corridor warning chain:** documented (10.1002/jci3.70041); no two-key automatic design found. Confidence 50 %.

## 4. Top five
People per place are **assumed**: border 500, Syabrubesi 1,500, Betrawati 3,000, Galchhi 5,000.

**S1. Blind last-hours seismic watch, with a counted false-alarm rate.** Small repeating slips speed up before failure; snow-triggered swarms start fast and decay (M, Rainier). Rule: alert when the rate of similar events rises for three consecutive hours. Gain: ~3 h x 10,000 people = 1.8 million person-minutes, and the only option that reaches the border. Chance 15 %. Kill test: replay 12 months of open data. Pass: alert >= 1 h ahead on >= 2 of 4 open cases (Langtang, Nuugaatsiaq, Blatten, Tracy Arm) and <= 12 alerts a year per station. Weeks: 1 fetch four events plus a control year each; 2 template-free clustering, rule frozen and committed before control data are opened; 3 replay controls, plant scaled copies of the Langtang run-up to measure misses; 4 count, write up either way. Cost $0-400 (one sensor to learn the instrument).

**S2. Detect-and-tell replay.** A long, emergent signal with weak high frequencies is not an earthquake. Alarm at +3 min gives 5 / 10-20 / 40-50 / 100-110 min (M arithmetic) = 0.68 million person-minutes. Chance 70 % technical, 30 % adopted. Pass: both 2026 events flagged within 180 s on school-network data, <= 2 false alarms in a year containing every catalogued M >= 4 earthquake. Weeks: 1 data; 2 three-feature classifier (duration, spectral ratio, onset sharpness); 3 one-year replay; 4 size from the first 90 s: can it separate 6-21 from 100 million m3? Cost $0.

**S3. Two-key automatic siren.** Seismic trigger plus loss of heartbeat from a gauge, cell tower or hydropower intake upstream (from railway interlocking). Two independent keys allow a siren with no human. Gain: saves the 35 min approval gap below Syabrubesi. Chance 40 %. Pass: in the 26 Aug timeline, the second key closes before +10 min, and a year of outage logs gives <= 1 coincidence with a seismic trigger. Weeks: outage timeline from published reports; coincidence arithmetic; LoRa siren bench demo ($300); latency measurement.

**S4. Graded-action table with arrival lookup (tsunami centres, cost-loss).** Each alert level maps to a pre-agreed action with its own tolerable false rate. A $5,000 port closure protecting 50 people is worth it above a 0.05 % chance (A); 12 false alerts a year still give 1.6 % (I). Gain: makes S1 usable. Chance 60 %. Pass: decision curves show net benefit over "never act" for at least one action at S1's measured rate. Weeks: actions and costs from reports; lookup table from published arrival times; curves; one-page protocol. Cost $0.

**S5. Cued near-source node.** A satellite flag does not warn; it says where to place a $400-800 seismometer. Moving from 58 km to 8 km raises amplitude 11-22 times at 2-5 Hz (I, Q = 200 assumed). Chance 30 %. Pass: among the Langtang run-up events at the nearest school station, signal-to-noise scales with distance as predicted within a factor of 2. Weeks: amplitude-distance fit; noise survey; siting rule; one node built and logged for a week ($800).

By expected person-minutes S2 leads (0.48 against 0.27 million, before adoption). S1 is ranked first because it alone reaches the border and is untested.

## 5. The bet, and what to stop
**Bet: S1,** run with S2 on the same data and code. S2 is the safe product; S1 is the only route to hours and to the first 22 km.
**Drop S1 if** the frozen rule fires more than 24 times a year on control data, or catches fewer than 2 of 4 cases an hour ahead. Then publish the false-alarm rate, itself new, and continue S2.

| Effort | Verdict |
|---|---|
| Valley alarm software | Keep; rebuild around S2 trigger, S3 keys, S4 table |
| Cheap valley sensor | Keep, as a seismic node (S5) |
| Sensor placement | Fold into S5; stop as a separate study |
| Fast-mover radar detector | Finish the equal-freedom control test, then freeze; it is a cue, never an alarm |
| Machine-learning scanner | Stop |
| Slope catalogue | Stop growing it; keep only episodes with controls |
| Fell-versus-creeping study | Stop the displacement version; S1 is its seismic replacement |
