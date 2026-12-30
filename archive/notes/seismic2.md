> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# seismic2: do the two alarms survive years they have never seen?

**Both claims fall.** The last-hours alert gave 4.6 false alerts per 30 days on unseen data, so by the fixed mark it is dropped. It also does not point to one slope. The collapse alarm fails its mark too: 3.8 to 4.1 false alarms per 30 days unchanged, and 1.9 with one added filter, against a limit of 1.

What survives:
- With the filter, the 120 s collapse alarm caught both 2026 slides. In 2024 it gave 0.6 false alarms per 30 days. It failed because of 2025, when the station was breaking down.
- Nine small shocks in the two hours before the collapse remain unusual, but their cause is open.

Marks, rules and hashes were fixed before new data were fetched (`preregistration2.md`), and the filter before its one test (`preregistration2_veto.md`).

## A. Last-hours alert (figure 6)

![Last-hours alert](../cloud/seismic2/fig6_last_hours_alert.png)

**1. Unseen days, unchanged.**

| Data | Usable days | Alerts | Per 30 days (95%) | Verdict |
|---|---|---|---|---|
| All unseen, 2021-2026 | 977 | 149 | **4.6** (3.9-5.4) | Drop |
| Without 2025 (post hoc) | 853 | 63 | 2.2 (1.7-2.8) | Still above 2 |
| Repeats merged | 977 | 52 | 1.6 (1.2-2.1) | Undecided |
| Control: delay reversed | 977 | 184 | 5.7 (4.9-6.5) | |

- The first report's 0.3 per 30 days came from 106 unusually quiet days.
- Likely causes (inferred): 81 in the aftershock months of the M7.1 Tingri earthquake (January 2025), 18 large distant earthquakes, 12 single long shaking episodes counted repeatedly, 11 other M4+ earthquakes within 3°, 5 a failing sensor, 22 unexplained.
- The control shows that the delay prevents no false alerts.

**2. Aimed at other slopes.** 33 of 106 other steep slopes (31%) would also have alerted on 26 August before 02:52, up to 139 km away. My limit was 10%. **The alert says "something is happening nearby", not "this slope".**

**3. Slope or small earthquakes?** Not settled.
- *Each other:* no sign of one repeating source. None of 36 pairs reaches a correlation of 0.6 at both stations (median 0.3).
- *Known earthquakes:* the bulletin lists one of mb 3.7 on 18 April 2026, 4 km from the slope. Its waves reached EVN about 20 s before KKN, so that location is wrong. The next nearest is 24 km away.
- *Size:* 100 to 500 times weaker at KKN than an mb 3.5 earthquake 24 km from the slope. That suggests magnitude 1 to 1.5 (inferred), too small for any catalogue.
- *After the collapse:* 4.6 strong events a day to 14 September, against 5.5 before.
- **Settled:** real shocks, seen at both stations, from the area. **Cannot be settled with these data:** cracking slope or small earthquakes. Location errors are 16-44 km; stations within about 10 km would be needed.

Nine in two hours happens 0.07% of the time outside 2025, and 0.4% with it. The coincidence is still striking, but the rule was chosen after seeing it.

**4. Double counting.** Possible. Merging events less than 90 s apart leaves seven of the nine. The alert then comes at 02:35:31, **16.6 minutes** before the collapse instead of 24. Merging also cuts false alerts threefold. Outside 2025 it gives 0.46 per 30 days (0.24-0.78): a lead, not a pass, because I left out 2025 after seeing it. Even so, 31 of 106 other slopes still alert.

**5. The 10 October slide: no alert.** The delay from geometry is 32.4 s. The final 24 hours held one strong event, not seven. EVN has no data for the last four hours, so the hours that mattered were not tested. KKN alone counted 3.7 times its normal events in the last hour (p = 0.03, exploratory, one of 19 measures). In August it was 4.6 times (p = 0.016).

## B. Collapse alarm (figure 7)

![Collapse alarm](../cloud/seismic2/fig7_collapse_alarm.png)

**Unchanged, 1,752 unseen days at KKN**

| Rule | False alarms | Per 30 days (95%) | 26 Aug | 10 Oct |
|---|---|---|---|---|
| Sensitive | 223 | 3.8 (3.3-4.4) | +32 s | missed |
| 120 s window | 238 | 4.1 (3.6-4.6) | +39 s | caught |

About half were distant earthquakes; most others have no listed source. Some could be unlisted slides; I did not check.

**The one addition.** An alarm stands only if 5-10 Hz shaking at KKN also rose at least 10 times. Distant earthquakes lose those frequencies. I chose 10 on 2020-2023, where it removed 93% of distant-earthquake alarms and kept 98% of 53 nearby earthquakes.

| Tested once | Days | False alarms | Per 30 days (95%) |
|---|---|---|---|
| **2024-2025, 120 s rule** | 500 | 32 | **1.9** (1.3-2.7): fails |
| 2024 alone | 345 | 7 | 0.6 (0.2-1.3) |
| 2025 alone | 155 | 25 | 4.8 (3.1-7.1) |
| 2026, unseen days | 202 | 6 | 0.9 (0.3-1.9) |

- The sensitive rule also gave 1.9 and still misses October.
- Both slides stand with a 20- to 21-fold rise. The October alarm came 9 s *before* the listed time: KKN was already shaking about 80 s earlier. I count it as caught.
- 22 of the 32 failures fall on 11-14 July 2025, when KKN's noise rose about 50-fold.
- **Exploratory:** ignoring the station while its noise is above five times normal gives 0.6 (0.3-1.1) for 2024-2025, but 1.2 for unseen 2026.
- I left out arrival order at SHL, which has no data for much of 2023-2024.

**False alarms against size** (120 s rule; full sweep in `b4_curve.csv`)

| Threshold | Unchanged | With filter | Caught 8 in 10, healthy KKN | Faulty KKN |
|---|---|---|---|---|
| 10 | 4.6 | 1.2 | 7 million m³ | 76 |
| 20 (as fixed) | 4.1 | 1.1 | 6 | 94 |
| 100 | 2.0 | 0.6 | 8 | 375 |

Without the filter, no setting reaches 1. Rates cover all unseen days, including those used to design the filter. Volumes assume that signal grows in proportion to volume.

**Stations really live: 2.** Of 24 that recorded that morning, only KKN (5-23 s behind) and SHL (1-3 s, 697 km away) were under a minute. Fourteen Raspberry Shakes are 30 minutes behind in the open archive. EVN is 60-66 hours behind. So a collapse alarm rests on one station; a last-hours alert could not run live.

## C. Files repaired (old versions in `original_files/`)

- **`latency_check.csv`:** a background script with a missing import finished late and overwrote the good table. Now remeasured in three rounds.
- **`alarm_times.csv`:** the report was right, the file wrong. It used only 4 hours of data, which changed how gaps were filled. EVN is missed as registered and +55 s once gaps are bridged.
- **p values:** both ranges were right: 0.10-0.70 is the "weeks" tests, 0.11-0.71 the "hours" tests. `seismic.md` now says which.

## Next step

Repair or duplicate KKN and get EVN live. Then register the merged alert and the health check, and score both on 2027 data.
