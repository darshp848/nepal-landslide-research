> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# forecastsim: how much warning could sensors give, and at what false-alarm rate?

**Scope.** Conditional simulated warning probabilities for slopes that show Voight-type acceleration, under stated observation and non-failure assumptions; performance for the Himalaya is unknown. The priors rest on four failed slopes, none in High Mountain Asia. Everything below is *simulated here* unless marked.

## Summary
- **Satellites alone give little usable warning.** With at most 0.1 false alarms per slope and year, Sentinel-1 (6 d) plus NISAR (12 d) warned a week ahead for 11 % of failing slopes; chance gives 1.4 %. At 0.01 false alarms it is 1 %.
- **Allowing more false alarms mostly buys luck.** At up to 1 per year, Sentinel-1 every 12 days "warned" 13.5 %, but the same rule on slopes that never failed scored 10.1 %.
- **Ground sensors make the difference.** Satellite watch followed by a ground sensor gave 39 % a week ahead and 57 % a day ahead at 0.1. This needs sensors on most visible slopes: 0.69 installations per slope and year, instruments in place 65 % of the time. With at most 0.1 installations it falls to 9 %, below satellites alone.
- **The unknown that matters most is how often creeping slopes speed up and then stop.** With the rates seen at two monitored sites, the two-tier figure drops from 39 % to 20 %, and thresholds tuned on the base case give 0.29 false alarms a year, not 0.06.

## Method
`sim2.py` replaces `sim.py` (kept unchanged). All ten corrections in TASK.md are in. The main choices:
- Alarm: velocity over reference velocity ≥ K on two consecutive usable values at most 36 d apart. It lasts until 30 d pass without new evidence. One routine serves both populations; nothing reads the failure time.
- Warned ≥ L days ahead: an alarm **onset** between 90 and L days before failure. An alarm already standing earlier does not count, so very low thresholds lose warnings (falling right-hand side in figure a).
- Pairs that lose phase are rejected. Real noise is carried through 1, 2 and 4-pair spans.
- Two-tier: a watch closes 180 d after the last satellite exceedance; ground sensors are read hourly for both populations.
- Both populations have arrested accelerations.
- Thresholds were chosen on even-numbered slopes, results come from odd-numbered ones. Intervals (95 %) resample whole slopes and choose the threshold again. They cover sampling error only, **not** doubt about the priors.

**Tests:** 13 of 13 pass (`test_output.txt`). Three first failed through errors in the tests. A fourth failure was a real fault: ties between simultaneous deliveries depended on later data. It was fixed before the main run.

**Runs:** settings SHA-256 `905bbd21…b7500`, logged before the main run. The pilot (2,000 + 2,000 slopes) took 38 s; v1 took 96 s and 0.41 GB. After it, the threshold grids were extended downward and the slope count raised, both before any main result was read. The main run had 18 scenarios of 50,000 + 50,000 slopes, about 2.4 h on 2 cores.

## Results, base scenario
Probability of warning in % (95 % interval). "Target" is the most false alarms allowed per slope and year, "real" what the chosen threshold gave. Chance is the same rule on creeping slopes, 7 d. All sensor sets are in `forecastsim_summary.csv`.

|Target|Sensors|Real|≥ 1 d|≥ 3 d|≥ 7 d|≥ 14 d|Chance|
|---|---|---|---|---|---|---|---|
|1|Sentinel-1, 12 d|0.491|14.1 (13.7–14.5)|13.9 (13.5–14.3)|13.5 (13.0–13.9)|12.4 (12.0–12.9)|10.1|
|1|Sentinel-1, 6 d|0.724|22.5 (22.0–23.0)|21.9 (21.4–22.4)|20.8 (20.3–21.3)|19.0 (18.6–19.5)|15.1|
|1|NISAR 12 d, delay 2 d|0.859|29.0 (28.4–29.6)|28.2 (27.6–28.8)|26.7 (26.2–27.3)|24.5 (24.0–25.1)|17.2|
|1|NISAR 12 d, delay 5 d|0.859|28.4 (27.9–29.1)|27.7 (27.2–28.3)|26.3 (25.9–27.0)|24.2 (23.7–24.8)|17.2|
|1|NISAR 12 d, delay 18 d|0.859|26.9 (26.4–27.5)|26.4 (25.8–27.0)|25.3 (24.8–25.9)|23.3 (22.8–23.8)|17.2|
|1|S1 6 d + NISAR 12 d (5 d)|0.702|28.6 (28.0–29.2)|27.8 (27.3–28.5)|26.3 (25.8–27.0)|23.8 (23.3–24.4)|14.1|
|1|Two-tier (that pair, ground after 14 d)|0.062|56.8 (55.0–57.4)|49.0 (48.1–49.6)|38.7 (38.1–39.4)|27.9 (27.3–29.0)|1.4|
|1|Ground sensor on every slope|0.124|80.8 (80.3–81.3)|75.9 (75.4–76.4)|67.2 (66.5–67.7)|54.3 (53.6–54.8)|2.6|
|0.1|Sentinel-1, 12 d|0.038|3.3 (3.1–3.5)|3.2 (3.0–3.5)|3.1 (2.9–3.3)|2.9 (2.7–3.1)|0.8|
|0.1|Sentinel-1, 6 d|0.088|10.1 (9.7–10.5)|9.8 (9.4–10.1)|9.2 (8.9–9.6)|8.2 (7.9–8.6)|1.8|
|0.1|NISAR 12 d, delay 2 d|0.044|9.6 (9.2–10.0)|9.3 (8.9–9.7)|8.6 (8.3–9.0)|7.4 (7.1–7.8)|0.8|
|0.1|NISAR 12 d, delay 5 d|0.044|9.3 (8.9–9.6)|8.9 (8.6–9.3)|8.2 (7.9–8.6)|7.0 (6.8–7.3)|0.8|
|0.1|NISAR 12 d, delay 18 d|0.044|7.5 (7.2–7.8)|7.2 (6.9–7.6)|6.7 (6.4–7.0)|5.7 (5.4–5.9)|0.9|
|0.1|S1 6 d + NISAR 12 d (5 d)|0.068|12.4 (12.1–12.9)|12.1 (11.7–12.5)|11.2 (10.9–11.7)|9.9 (9.6–10.3)|1.4|
|0.1|Two-tier (that pair, ground after 14 d)|0.062|56.8 (55.0–57.4)|49.0 (48.1–49.6)|38.7 (38.1–39.4)|27.9 (27.3–29.0)|1.4|
|0.1|Ground sensor on every slope|0.090|82.3 (81.9–82.8)|76.1 (75.5–76.6)|64.8 (64.2–65.4)|49.1 (48.5–49.7)|2.0|
|0.01|Sentinel-1, 12 d|0.003|0.6 (0.5–1.3)|0.5 (0.5–1.3)|0.5 (0.4–1.3)|0.4 (0.3–1.1)|0.1|
|0.01|Sentinel-1, 6 d|0.005|1.3 (1.1–1.4)|1.2 (1.1–1.4)|1.1 (1.0–1.2)|0.9 (0.8–1.0)|0.1|
|0.01|NISAR 12 d, delay 2 d|0.008|1.9 (1.8–2.1)|1.9 (1.7–2.0)|1.7 (1.6–1.9)|1.5 (1.3–1.6)|0.2|
|0.01|NISAR 12 d, delay 5 d|0.008|1.9 (1.7–2.0)|1.8 (1.6–1.9)|1.6 (1.5–1.8)|1.4 (1.3–1.5)|0.2|
|0.01|NISAR 12 d, delay 18 d|0.008|1.4 (1.3–1.6)|1.3 (1.2–1.5)|1.2 (1.1–1.4)|1.0 (0.9–1.1)|0.2|
|0.01|S1 6 d + NISAR 12 d (5 d)|0.005|1.1 (1.0–1.2)|1.0 (0.9–1.1)|0.9 (0.8–1.1)|0.8 (0.7–0.9)|0.1|
|0.01|Two-tier (that pair, ground after 14 d)|0.008|44.6 (43.9–45.3)|30.0 (29.4–30.7)|17.4 (16.9–17.9)|8.8 (8.4–9.2)|0.2|
|0.01|Ground sensor on every slope|0.007|42.9 (42.4–49.9)|28.3 (27.8–34.8)|14.2 (13.8–18.7)|5.4 (5.2–7.8)|0.2|

The best two-tier threshold already lies below 0.1, so its rows for 1 and 0.1 are the same.

![Warning probability against false-alarm rate](../cloud/forecastsim/forecastsim_fig_a_curves.png)

Figure a. Each marker is one threshold; grey is chance.

**Two-tier against satellite only.** Gain at 7 d: +27 points at 0.1 and +16 at 0.01. At 0.01 it is as good as a ground sensor on every slope; at 0.1 it is not (39 against 65 %). Installing after 3 d instead of 30 d adds only 1 point.

**Shorter revisit against shorter delay** (7 d, NISAR, compared at exactly 0.1 false alarms; this interpolation was added after the run because the threshold grid is coarse):

|Change|Gain, points|
|---|---|
|Revisit 12 → 6 d|+3.7 (3.2–4.1)|
|Revisit 12 → 3 d|+4.0 (3.4–4.5)|
|Revisit 12 → 1 d|+0.7 (0.1–1.2)|
|Delay 18 → 5 d, 12 d revisit|+1.9 (1.7–2.1)|
|Delay 18 → 5 d, 3 d revisit|+3.8 (3.5–4.0)|
|Sentinel-1 revisit 12 → 6 d|+4.0 (3.7–4.4)|
|Sentinel-1 delay 2 → 1 d|0.0 (0.0–0.1)|

Halving the revisit is worth about twice as much as cutting NISAR's delay from 18 to 5 days; with frequent passes the delay matters as much. Daily passes gain little here because the rule averages at most four pairs, a limit of the rule and not of daily data. NISAR delays of 5 and 18 d were *measured by the coordinator* on two Langtang pairs; 2 d is assumed. ESA *states* that Sentinel-1 products appear [within 24 h](https://sentinel.esa.int/web/sentinel/missions/sentinel-1/data-distribution-schedule); one day of processing was added.

**What the corrections changed** (v1 → v2, 7 d): Sentinel-1 6 d + NISAR, 46 → 27 % at 1 and 14 → 12 % at 0.1; two-tier 75 → 39 % at 1, 53 → 39 % at 0.1, 17 → 17 % at 0.01. v1 used 2,000 slopes, chose thresholds on the slopes it scored and counted standing alarms, so this is a change of definition as well as of faults.

## Which assumption matters most
![Sensitivity](../cloud/forecastsim/forecastsim_fig_b_sensitivity.png)

Figure b. Left: warning a week ahead with thresholds re-tuned to 0.1. Right: real false alarms if the base thresholds are kept.

1. **Behaviour of slopes that do not fail.** Arrested accelerations as at monitored sites: satellites 11 → 3 %, two-tier 39 → 20 %. The stress case (monsoon pulses with worse data, steps, 10 % fast ice) gives 6 and 21 %, and 0.45 false alarms a year with base thresholds. **Its frequencies are invented; the true ones are unknown.**
2. Background creep rate and run-up length: two-tier 25–44 %.
3. Satellites only: smooth motion (20 %) or no snow gaps (19 %) raise the 11 % most. Reading lost phase as slow motion lowers it to 9 % and more than doubles false alarms at fixed thresholds.

**Exploratory, outside the frozen run:** letting the exponent and time scale vary as far as four slopes allow widens the 7 d results at 0.1 to 5–20 % (satellites) and 21–58 % (two-tier). See `crossfield_forecastsim.md`.

## What cannot be concluded
- Nothing about Tsangbu Ri itself, or how many Himalayan slopes would be caught.
- Slopes that fail without acceleration are not simulated. In the project's catalogue at least 3 of 42 examined failures gave no usable precursor, so multiply by at most 0.93.
- Sensor noise, dropout and radar visibility are assumed. Ground noise is white; drift and lost instruments are ignored.
- No seismic sensors or rainfall data are modelled.
- At 0.01 the threshold depends on rare arrested accelerations, the least known part of the model.

## Added after seeing results
The equal-rate comparison and the installation cap. The cap was needed because the planned rule always chose the loosest watch.

## Next step
Count arrested accelerations on creeping slopes in archives (Norway, Switzerland, or Sentinel-1 stacks over Langtang) and replace the assumed rate.
