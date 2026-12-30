> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Seismic track: how fast could an alarm have come, and was there a precursor?

> **Corrected 24 December 2026** (track `seismic2`; old versions in `seismic2/original_files/`).
> 1. `latency_check.csv` held "NameError" in every row: a background script with a missing import finished late and overwrote the good table. Measured again in three rounds.
> 2. `alarm_times.csv` had EVN reversed. It was computed from 4 hours of data, which changed the value used to fill gaps. Recomputed from the whole day, as in the registered run: missed as registered, +55 s once gaps are bridged. The text here was right.
> 3. Both p ranges were right but unlabelled: 0.10-0.70 is the 10 "weeks" tests, 0.11-0.71 the "hours" tests other than event counts. Section 4 now says so.
> 4. **Superseded by `seismic2.md`:** the false-alert rate of 0.3 per 30 days (now 4.6 on unseen days) and the false-alarm rates of the collapse rules (now about 4).

## Answer

- **Alarm after failure: yes, in about 1 minute.** The more sensitive of two rules fixed beforehand fired at station NK.KKN (59 km) at 02:52:42, 32 s after the catalogue time. The open stream runs about 20 s behind, so an alarm was possible by about 02:53:05. That is 6.8 minutes before the flow reached the border (7.7 min) and 37 minutes before the first public SMS. The stricter, primary rule **missed** the collapse at KKN.
- **It would also cry wolf.** At KKN that rule gave 2.3 false alarms per 30 days (95% range 1.0–4.5).
- **Weeks before: no precursor found.** None of 10 registered tests was unusual (the 10 "weeks" tests, p = 0.10–0.70), so the "20 days" claim is not supported.
- **Last hours: suggestive, not proven.** The registered tests did not reach their claim limit. A follow-up designed after seeing the data found nine small events in the last two hours with the delay expected from the slope. The three clearest locate near it. No other 2-hour window from July to mid-September had more than six.
- **Nobody could have used that signal live.** The second station it needs (IO.EVN) was 60 to 66 hours behind in the open archive when I checked.

## 1. Which stations recorded (measured)

24 of 108 listed stations returned data for 26 August (`stations_event_day.csv`).

| Station | Distance | Rate | Newest open sample, 24 Dec 2026 |
|---|---|---|---|
| AM.R3B1E (Raspberry Shake) | 51 km | 100/s | 30 min old |
| NK.KKN | 59 km | 50/s | 20 s old |
| NQ.KTNP2, NQ.KNSET (strong-motion) | 67, 74 km | 200/s | 23–30 days old |
| IO.EVN | 131 km | 100/s | 60–66 h old, with gaps |
| IN.SHL | 697 km | 100/s | 1–3 s old |

- The seven 21.UT stations (24–48 km) have nothing in the archive after about 20 May 2026. Their owners may still hold it. IC.LSA also has no data for that day.
- **KKN was impaired.** Its 20–50 s noise was 16 times higher in July–August 2026 than in summer 2022 (92 against 5.6 nm/s) and normal again in October. Its east component was dead on 26 August.

## 2. The two slides (figure 1)

![Record section](../../seismic/fig1_record_section.png)

- Shaking rose at KKN within seconds of the catalogue time. The main burst left the slope at 02:52:45 ± 4 s, some 35 s after sliding began. Inferred: the mass hitting the valley floor.
- My location from 18 stations is 28.28 N, 85.54 E, 2–10 km from the scar depending on wave speed (standard deviation 15 km north–south, 21 km east–west). It agrees with the published place and time.
- Long-period waves were twice as strong at EVN (28 µm/s) as at KKN (13 µm/s), though EVN is twice as far. Inferred: the force pointed west, and KKN lies side-on to it.
- **Second slide:** waves were strong at EVN 46 s *before* the catalogue time of 06:00:35, so it began at least 70 s earlier than listed, near 05:59:10. Its long-period waves were 33–43 times smaller, which suggests 2–3 million m³ if amplitude scales with volume.

## 3. Detector (figure 2)

![Detector](../../seismic/fig2_detector.png)

The rules and their time stamp are in `preregistration.md`. An alarm needs a first arrival at 1–5 Hz and then, within 60 s, strong 20–50 s waves relative to 1–5 Hz. "Primary" needs 20 times the background and "sensitive" needs 5 times. I tuned on 37 days of May–June 2026 and 344 earthquakes from 2020–2025.

| Test | Primary | Sensitive |
|---|---|---|
| Collapse, KKN | missed | **+32 s** |
| Collapse, EVN | missed (+55 s after a data-gap fix) | missed (+55 s after fix) |
| Collapse, SHL (697 km, live) | +182 s; false-alarm rate not measured | missed |
| KKN false alarms, 104.8 days | 6 (1.7 per 30 days) | 8 (2.3) |
| EVN false alarms, 64 days | 6 (2.8) | 9 (4.2) |
| Earthquakes M4.5–6 within 10°, 2026 | 0 of 81 | 0 of 81 |
| Second slide | EVN only | missed |
| 10 October slide (Ms 3.8), KKN | missed | missed |

- The primary rule failed because a small event 24 s before the collapse started its 60 s clock too early.
- Several false alarms were large distant earthquakes, such as the M7.8 of 14 August. That one fooled KKN and EVN together, so requiring both does not remove them all.
- Exploratory: a 120 s window catches the collapse (+39 s) and the October slide, at 2.6 false alarms per 30 days.
- Farther downstream the lead is longer: at the same average speed (48 m/s) the flow would need about 14 minutes to reach 40 km (inferred).

## 4. Precursors

![Registered tests](../../seismic/fig4_registered_tests.png)

**Registered tests, KKN only (figure 4).** I compared 26 August with the same clock time on up to 749 other days, June–October 2020–2024 and 2026.

- "Hours" tests of loudness in four bands, tremor, trends and repeating events: nothing unusual (p = 0.11–0.71, `precursor_hours.csv`). The 10 "weeks" tests gave p = 0.10–0.70 (`precursor_weeks.csv`).
- Event count in the last 3 hours: 4.4 times normal, p = 0.005. That is unusual, but the claim limit was 0.0017. The distant station SHL showed no rise (0.92 times normal).
- **False-positive rate:** 10.5% of ordinary days have at least one test at p < 0.01, and 4.3% have one as extreme as this.
- Rain raises the 5–20 Hz level (rank correlation 0.2–0.6) but not event counts. The last 20 days were drier than the 20 before (346 against 479 mm).

![Final hours](../../seismic/fig3_final_hours.png)

**Exploratory two-station test (figure 3).** I counted events reaching EVN 21.8 ± 4 s after KKN, as waves from the slope should.

- Last 2 hours: 9 strong events. In 839 other windows the mean was 0.4 and the maximum 6.
- Three events with clear P and S waves fit a source 6–11 km from the slope (95% limits 16–44 km). A mirror position south of Kathmandu fits the timing too, but the wave direction at EVN (297–310°) favours the slope (286°) over the mirror (243°).
- Shifting one station in time on purpose leaves 0–4 of the 9 strong events (mean 2.1), so most are real shared events.
- An alert at "7 strong events in 2 hours" would have fired at 02:28, **24 minutes before the collapse**. On 105.6 days not used to design it, it fired once: 0.3 false alerts per 30 days (95% range 0.01–1.6).
- The daily rate did not climb over the last 20 days (5.8 against 5.7 per day).

This is one success, with a rule chosen after seeing it. The events could be cracking rock or ice, or an unrelated small earthquake cluster nearby.

## 5. Smallest detectable slide (figure 5)

![Smallest slide](../../seismic/fig5_smallest_slide.png)

Volumes in million m³ that meet the primary amplitude limits. Each range covers the calibration and distance-decay choices.

| Distance | Typical minute | Noisy minute (95th percentile) |
|---|---|---|
| 25 km (UT60 noise) | 0.1–0.8 | 0.6–4.4 |
| 50 km, healthy KKN | 0.2–0.8 | 0.8–3.8 |
| 50 km, KKN as it was in 2026 | 2.5–13 | 6–31 |
| 100 km, healthy KKN | 0.3–1.5 | 1.5–7 |

- These are best cases. Adding scaled copies of the collapse to real KKN noise gave 80% detection only from about 5 million m³ (healthy) or 20 million m³ (2026).
- **What a denser network adds:** stations 5–10 km away would save at most about 15–20 s of travel time. The real gains are size (roughly 10–20 times smaller slides than KKN could see in 2026), location, and hearing small events before failure.
- Repairing KKN alone gained a factor of about 16.

## Limits

- One collapse and two smaller slides are the only positives.
- Volume scaling is linear and untested below a few million m³. The UT sensors' gain is missing from the open metadata, so I estimated it from one distant earthquake (about ±50%, my judgement).
- Control windows for the "weeks" tests overlap, so there are far fewer than 501 independent ones.
- The repeating-event test used every fourth control day to save computing time.
- EVN's registered result is "missed"; its data-gap fix came afterwards.

## Next step

Ask the owners of the 21.UT stations for June–August 2026 data, 24–48 km from the slope. Run the two-station rule, unchanged, there and at EVN over 2023–2026. That would show whether the last-hours events came from this slope.

## Sources and files

Data: EarthScope, GEOFON and Raspberry Shake FDSN services; networks NK, IO, NQ, IN, 21, AM. Catalogue: USGS (us7000tbwb, us7000tc90, us6000u1j7). Rain: Open-Meteo reanalysis. Border and SMS times are as reported in the brief. No Sentinel data were used. Everything else was measured here unless marked inferred.
