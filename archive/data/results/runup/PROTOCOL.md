> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# runup protocol (written before any scored waveform was opened, plotted or counted)
Scored data are being downloaded while this is written; the download prints only day counts.

## Sites
Primary station = nearest open vertical seismometer that returned data in the final 3 days AND in each of the 3 previous years in the probe table
(`availability_probe.csv`), and whose server can deliver whole years.
| Case | Failure (UTC) | Primary station, km | Role |
|---|---|---|---|
| Langtang | 2026-08-26 02:52:10 | NK.KKN, 59 | scored |
| Nuugaatsiaq | 2017-06-17 23:39 | DK.NUUG, 32 | scored |
| Blatten | 2025-05-28 13:24 | CH.LAUCH, 5 | scored |
| Tracy Arm | 2025-08-10 13:26 | AK.R32K, 95 | scored |
| Tracy Arm, second station | same | AK.S32K, 96 | reported, not counted |
| Piz Cengalo | 2017-08-23 07:30 | CH.VDL, 24 | extra, not counted |
| Chamar | 2026-10-10 22:37:40 | NK.KKN, 88 | extra, not counted |
Control years: the three 365-day blocks ending 1, 2 and 3 years before the failure day. Case block: 45 days before failure (Chamar: from 27 Aug 2026).

## Tuning data (never scored)
TA.O20K (Alaska, 26 km from Iliamna) Jul 2017-Jun 2018; IO.EVN (Everest) one year before 2026; AK.KNK (Knik Glacier) 2022; CH.MMK (Mattmark) 2022.
Iliamna avalanches of May 2016 and June 2019 at O20K are looked at only as a sanity check.
Planted run-ups: 24 per station and strength, 15 days apart, each 100 copies of one real local event over 12 h, rate proportional to 1/(time left + 0.5 h),
amplitude scatter 0.3 (log), peak = 3, 5 or 10 times the background rms.

## Detector (all causal)
2-8 Hz, 20 samples/s, vertical. Trigger: power ratio of 0.8 s to the previous 60 s >= TON; at least 5 s apart; none across gaps.
Each new event (10 s window) is correlated (lag +-1 s) with every event of the previous 4 h. Its matches (cc >= CC) are counted by hour before it.
Alert if matches rise for K hours running (n1>n2>...>=1), n1 >= NMIN, and n1 > FAC x the largest n1 seen in the previous D days (last 6 h excluded).
An alert is valid 24 h; no new alert is issued during that time. Success: issued 1 h to 24 h before failure.
Comparators: same rule on plain event counts; and hourly median shaking rising for K hours, >= X times the 7-day median and above the D-day maximum.

## Choice of settings
Largest mean share of planted run-ups caught (over stations and strengths), subject to: mean alert rate over tuning stations <= 8/yr and no tuning station above 12/yr.
Ties: fewer alerts, then larger NMIN. Grid in `tune.py`. Each comparator is chosen the same way.

## Pass mark (from TASK.md, unchanged)
Alert >= 1 h before failure in >= 2 of 4 cases AND <= 12 alerts/yr per station in control years (I read this as every primary station).
Drop if the mean over primary stations is > 24/yr or fewer than 2 of 4 are caught. In between: neither pass nor drop.
Rates use days with data. Exact Poisson and Clopper-Pearson 95 % intervals.

## Placebo
1,000 random failure times per station from control years, with >= 90 % data in the previous 24 h: share that would count as success.
Rank: score = largest n1 among events with matches rising for K hours, 24 h to 1 h before the time; rank of the real case among the 1,000.

## After the freeze
Plant the same run-ups in one control year at each primary station to measure misses. Label false alerts using the USGS catalogue, hour and weekday,
season, nearby data gaps, duration of the family, and waveforms. Any analysis thought of later is marked "after looking".
