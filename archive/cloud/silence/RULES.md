> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Rules, fixed before any count

Written 24 December 2026, before any silence was counted. Settings live in `scripts/03_rules.py`; the hashes are in `frozen.txt`.

**Source.** NOAA MADIS hourly river files (providers HADS and AFWS). Each record has the time of the reading and the time it was received. Weeks from 1 October 2023 to 3 October 2026, fetched in a spread-out order, so that a stop before the end still covers all seasons and all three years.

**Second freeze.** The first list (59 rivers, `rivers_v1_superseded.csv`) was drawn on gauges listed in October 2023. From August 2024 the archive carries about half as many gauges, for good. The code check on the 20 pilot rivers of the first list, over five weeks and some storm days, had shown their rings; the 39 judged rivers had not been counted. The list was drawn again by the same recipe among gauges found at least once in each of the first five weeks fetched (October 2023, May 2024, December 2024, August 2025, March 2026). Rivers with a gauge from the old pilot list stay in the pilot. No setting of a rule was changed. The MADIS archive holds no satellite river gauges before 2021, so floods get a second source.

**Words.** *Arrival*: a record with a river level, at its time of receipt. *Expected interval I*: the median time between arrivals of that gauge in that week, rounded to 5, 10, 15, 20, 30, 60, 120, 180 or 240 minutes. *Silence*: no arrival for more than 2 I + 10 minutes. The alarm time is the last arrival + 2 I + 10 minutes. It ends with the next arrival. A silence that was already running when the record begins is not counted.

- **(a)** Either gauge of the pair falls silent. Rings that overlap on one river are one ring.
- **(b)** Both are silent at once, and the delay fits a front of 3 to 15 m/s. The front passes a gauge between its last reading and its next expected arrival. So the possible delay runs from (last reading below − next expected above) to (next expected below − last reading above). It must overlap [distance/15 m/s, distance/3 m/s]. Alarm when the second one becomes silent under the rule.
- **(c)** As (b), and at least 3 other gauges within 150 km had an arrival in the 75 minutes before the alarm.
- **(d)** As (c), and at the upper gauge the last reading was at least 0.02 m above the reading nearest to 60 minutes earlier (30 to 180 minutes allowed).

**Ordinary time.** All hours outside the storm windows of `storms.csv`; for simplicity the windows are left out for every river. A ring of (b), (c) or (d) in ordinary time where both gauges had risen 1.0 m or more above their lowest level of the 72 hours before is a possible true ring: listed apart, not counted as false. For (a) the same with the silent gauge.

**Exposure.** River-hours in which both gauges had an arrival in the 72 hours before.

**Causes**, first that fits: *network* (25 % or more of the gauges within 150 km that had reported in the last 24 hours had no arrival in the last 75 minutes); *storm* (20 mm rain or 60 km/h gusts that UTC day or the day before); *frost* (daily mean below −2 °C); *maintenance possible* (starts on a weekday, 8 to 16 h local solar time, shorter than 24 h); *unknown*. Power failure cannot be told from these data.

**Flood sources.** (1) MADIS, with true times of receipt, from August 2021. (2) The Iowa archive, which has no time of receipt: the arrival is taken as the gauge's next scheduled satellite slot after the reading, plus 3 minutes. Where a river is in both, MADIS is used. Weather for the causes: NOAA GHCN-Daily stations (the first choice, Open-Meteo, stopped serving us at its daily limit).

**Real floods.** All candidate pairs (not only the chosen rivers) in the states of each storm. A gauge was *silenced by the flood* if a silence of at least 6 hours began in the window and its last reading was at least 1.0 m above its lowest reading of the 72 hours before (or since the window began). A *flood that silenced two or more gauges* is one river in one storm with two neighbouring gauges silenced. A river where two gauges rose 1.0 m or more and fewer than two were silenced is counted apart, not as a miss. Lead time: from the alarm to the crest or the silence, whichever came first, at the next gauge down.

**No tuning.** A third of the rivers, picked by hash, is a pilot to check that the code runs. The verdict uses the other two thirds. No setting changes after the freeze; a coding error may be mended, and is then listed in the report.

**Reporting interval.** By calculation. Silences are split into isolated lost packets and lasting outages from the measured lengths, then recomputed for reports every 1, 5, 10 and 60 minutes under two bounds: (i) only lasting outages matter, with lengths below the measured limit extended by the fitted curve; (ii) each packet also has the measured chance of being lost.

**Pass marks.** Those of `TASK.md`, unchanged, on rules (b) and (c), judged rivers. Intervals: 95 %, by resampling rivers and, separately, weeks (or storms).
