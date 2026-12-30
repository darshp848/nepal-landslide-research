> **Historical project record.** AI-generated analysis or review, December 2026. The [project guide](../README.md) records later changes and limitations.

## 1. Safety-critical corrections

- **“With the catch rate that our own detection program reached, about 3 % (1 to 8).”** I checked this in `claims.md`, correction at 06:44. The program had **five minutes** to detect collapses. Only 3/17 were detected within one minute. The claimed one-minute benefit remains unproved. The model used 4,027 deaths, with only 48% assigned to a warning step (`lastmile.md`).
- **“A slope needs its own quiet record before anybody can set an alarm for it.”** I think this could dangerously delay monitoring. No experiment established that requirement or demonstrated that individual calibration solves the problem. `sixfold/cases.csv` shows 11/17 cases used an alternative baseline without sufficient seasonal history.
- **“False alarm, false start: the alarm rings and nothing falls.”** I checked this in `ownrecord.md`. It means no major collapse within 90 days. Smaller dangerous falls can occur.
- **“First ‘there is a problem’, then ‘run’.”** I checked `video/transcript.txt` at 27:18. The first message already tells people to get out. Waiting for the second could be fatal. [Flood safety guidance](https://www.weather.gov/mhx/severeprep) supports immediate action.

## 2. Part 3 overstates the evidence

- **“Satellites, then ground sensors on suspicious slopes” — 39%.** I checked `grid_result.csv`, `recheck.md` and `forecast_check.csv`. Ground instruments were present 65% of the time. Comparable blind placement gave **41.1% versus 38.5%**. The report resurrects an explicitly withdrawn interpretation. The two-step system also reads ground sensors hourly, while the universal system reads daily.
- **“At most once in ten years per slope.”** I checked `grid_result.csv`. This was a target. Three configurations exceeded it, reaching 0.1044 annually.
- **“Our first guess ... 11 %, 39 %, 64 %.”** Those match `r0.3_x3`. The actual `base` row rounds to **11%, 38%, 65%**. `settings_sim2.json` shows different assumed variation in speed-up size.
- **“With a realistic error of 5 mm it was 31 %.”** I checked `satellite_summary.csv` and `methods.md`. Filling gaps using later observations raises the result from **14.6% to 30.6%**, and exact measurements from 31.9% to 50.5%. The assumed 70% visible motion and simplified signal losses are unvalidated. The 36% and 29% include requests for inspection, sometimes without measurable speed. Delivery delays were omitted.
- **“Usual speed is only 5 to 8 mm a year.”** `cases.csv` shows two of three soil slides had zero median speed, replaced by an assumed measurement minimum of 5.22 mm/year.
- **“17 collapses it had never seen.”** `sixfold.md` records earlier tests on two. Excluding them gives **7/15**.

## 3. Earlier corrections still missing

I checked `codex_15_report.md` against the underlying files.

- `fits.csv` — Original multipliers were 5.90 and 6.32. Explain the filtered weekly speed, two-year history, 90-day window and seven of ten false starts at Preonzo.
- `summary.json` — 77% includes previously searched units. Newly searched alone give 407/525. Coverage includes flags and limits ≤10 cm/year.
- `episodes.csv` — Aru-1’s speed was modelled.
- `nisar.md` — 828 alerts lacked follow-up. Kutoğlu measured approximately zero at the source.

## 4. Papers and glossary

I checked `papers.md` and `references.csv`. Mud Creek measured relative radar similarity, requiring a known outline. Alaska's ninefold figure compares against mean speed. The Alpine review establishes association, not causation.

I think the glossary needs **coherence, optical imagery, measurement noise, detection limit, independent validation, confidence interval, baseline, radar shadow,** and **selection bias**.
