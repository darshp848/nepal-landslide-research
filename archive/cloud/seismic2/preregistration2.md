> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Marks and rules for `seismic2`, written 2026-12-24T02:41:49Z, before any new data were fetched

Pass marks are copied from TASK.md and are not mine to change. Hashes of the unchanged code and of the earlier results are at the end.

## What counts as unseen
- Alert A was scored earlier on 1 Jul-15 Oct 2024 and 1 Jul-15 Oct 2026. Every other day with KKN and EVN data is unseen.
- Collapse rules were run on whole KKN days only for 25 May-15 Oct of 2021, 2022 and 2026. They were tuned on 27-min windows around 344 earthquakes (M4.5+, within 10 deg) in 2020-2025.
  All other KKN days are unseen. Alarms inside a tuning window are counted but marked.
- Disclosure: monthly noise levels and the precursor statistics of KKN for June-October 2020-2024 were seen, and I know both 2026 slides.

## A. Last-hours alert
Rule unchanged: `events()` in e1_two_station.py, lag 21.8+-4 s, score >= 3.0; ALERT when 7 events fall within 2 h; at most one alert per 6 h.
1. All unseen days, 2020-2026. Usable days = hours with both signal ratios defined / 24. Exact Poisson 95 % interval. **Pass: <= 1 alert per 30 usable days. Drop: > 2. Between: undecided.**
   Verdict on the point estimate; I also state whether the interval clears the mark. Each alert is checked against the USGS catalogue (M>=4 within 10 deg in the 24 h before; M>=6 worldwide) and the ISC bulletin.
2. Other slopes: Copernicus GLO-30 DEM averaged to about 90 m; 0.02-deg cells, 27.6-29.0 N, 84.0-87.6 E, with mean slope >= 35 deg and highest point >= 4500 m; visited in random order (seed 1),
   kept if >= 8 km from those already kept and >= 5 km from the failed slope. Delay = (distance to EVN - distance to KKN)/3.3 km/s, window +-4 s. Count slopes that alert on 26 Aug 2026 00:00-02:52:10.
   Reading fixed now: if more than 10 % alert, the alert means "something is happening nearby", not "this slope".
3. Same source? For each pair of the nine events: largest |correlation| of an 8-s S window (from 2 s before the S pick or KKN peak time) at 2-8 Hz, shifts +-2 s, at KKN and at EVN. "Same source" needs >= 0.6 at both stations.
   Comparison: the same number for the nine against random strong events of July-September 2026. Also S-P times, and strong events after the collapse to 14 September. Known small earthquakes: ISC and USGS within 30 km.
4. Repeats: events closer than 90 s to the previous kept one are merged (the first is kept). Count and alert time are restated, and the false-alert rate of the merged rule is given beside the unmerged one.
5. October slide: delay from distances of 28.5336 N, 84.9345 E at 3.3 km/s, +-4 s; same rule on the 24 h before 10 Oct 2026 22:38:49 (first KKN alarm time, minus 60 s). Reported whichever way it goes.

## B. Collapse alarm
Rules unchanged: SENSITIVE (A=5, B=3, R=-0.25, W=60 s) and W120 (A=20, B=3, R=-0.25, W=120 s), detector.py, station KKN.
False alarm = any alarm not within 10 min after a landslide in the USGS catalogue. Usable days = seconds with data and a background / 86400.
**Pass: both 2026 slides (26 Aug 02:52:10 and 10 Oct 22:38:58) caught within 3 min and <= 1 false alarm per 30 days on unseen data.** The second slide of 26 August is reported too, not scored.
One addition: a single automatic veto for large distant earthquakes. Designed only on KKN and SHL data of 2020-2023, frozen with a time stamp, then tested once on 2024-2025 and on the 2026 slides.
Curve: threshold A swept from 3 to 100; false alarms per 30 unseen days against the volume detected in 50 % and 80 % of 400 injections of the scaled 26 August signal.

## C. Files
latency_check.csv, alarm_times.csv and the p ranges in seismic.md are corrected and each change is noted.

## SHA-256
45204f4931e13cc30bd00bd08fbdc07ad12f4f9adcf92a3b4b9a05eefa9ff0b0  scripts/e1_two_station.py
dc3e71b7a209c3af48ee547497cb91de378e7b63e9b4f36d0635508b5d05de58  scripts/detector.py
756792058f56c6012407a04e4353d14b58e328b9173111f8d86f9bdf0c87c2a3  scripts/s4_features.py
408644ac4c3fcd69e8952bbf3769e5c1c829a8d4bb2f7d7fccc70429d4b21cd8  scripts/s5_run_detector.py
1242e059b1e465b7a1ef922b940588d5a60020abb774605e556a0f9a6af4a1f0  scripts/common.py
03e0265fdc924c7f1e8f23a574909f8c495372d9500e0b7d837e6c5bfed51e0b  seismic.md
9b1c79cd9a8465487b21a3f59572acc9f35c8ba44728f258d21c972679b7bc18  latency_check.csv
c60b7db4f516d3f901f83bbd17030ce5f5a5243fb9349e016ccf170900cee76f  alarm_times.csv
ca76cb75d1259cacf372136977e9103052606e4126da4f3eb2a61dcc7669cabc  detector_alarms.csv
978f320ac897a3dc6b03a72158a3ed43692243a054a3afc900e3c16babcb1ab5  final_hours_events.csv
ddf151c4ae8ec3c4261090df1b7542d356e0837baea57f115777c9da3e3e6284  two_station_daily_counts.csv
6ffaf135690840c928003d176b29527d0e199a13f258ab4547808cc78328574a  seismic_all.zip
44f6d23207ed62f1161eb6016081dceb47d3606c49f1ff561d531846768f4223  ./work/packet2/TASK.md
15761206cb3407e667da0df6d303b1d64d6615f7c87b96ac1beaa5c6392f126a  ./work/packet2/FINDINGS.md
