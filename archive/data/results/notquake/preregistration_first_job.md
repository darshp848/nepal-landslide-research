> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Frozen rules and tests, track `seismic`

Written 2026-12-24T01:44:01 UTC, before any waveform, amplitude or detection of 26 Aug 2026 was looked at.
Disclosure: for that day only the number of samples per station had been counted. The facts in BRIEF_CLOUD.md (time, place, Ms 5.2,
a second slide about 3 h later) and the USGS catalogue entries (26 Aug 06:00:35 Ms 4.2; 10 Oct 2026 22:38:58 Ms 3.8 landslide, 28.532N 84.942E) were known.

## A. Landslide detector (single vertical broadband station, causal, 1 value per second)
- LP = trailing 30-s RMS of ground velocity, 0.02-0.05 Hz; SP = trailing 10-s RMS, 1-5 Hz (causal 2nd-order Butterworth sections).
- Background of each = median over the samples 60 s to 30 min old.
- First arrival: SP reaches B x background after 300 s in which SP stayed below B and LP below A/2 x background.
- ALARM when, within W seconds of a first arrival, LP >= A x background and log10(peak LP / peak SP since the arrival) >= R. 30 min dead time.
- PRIMARY rule: A=20, B=3, R=-0.25, W=60 s. SENSITIVE rule: A=5, B=3, R=-0.25, W=60 s.
- Tuned only on NK.KKN: 25 May-30 Jun 2026 background (36.8 days) and 344 earthquakes M>=4.5 within 10 deg, 2020-2025.
  Target: at most 1 alarm in the background and at most 1 % of earthquakes. Primary gave 1 and 2; sensitive gave 3 and 2 (misses the background target,
  kept as a "watch" level). The first version lacked the first-arrival condition and gave 5-19 background alarms at every setting; it was dropped.
  W=30 s with R=-0.5 also met the target; W=60 s was preferred because the 20-50 s filter itself delays the signal by some 20-30 s.
- Tests: (1) 26 Aug 2026 02:52:10; success = alarm within 10 min. (2) 1 Jul-15 Oct 2026 without 26 Aug: every alarm not matched to a listed landslide is
  false. (3) all 2026 earthquakes M4.5-6 within 10 deg with KKN data. (4) landslides of 26 Aug 06:00:35 and 10 Oct 22:38:58.
  (5) the same rule, not retuned, on IO.EVN. (6) two-station rule: KKN and EVN alarms within 180 s.
- Alarm time = first second at which the rule is true, plus the measured archive/stream delay reported separately.

## B. Precursor tests on NK.KKN, T0 = 2026-08-26 02:52:10, data end at T0-60 s
Levels are RMS velocity per 10 s in 0.1-1, 1-5, 5-10, 10-20 Hz; events are STA/LTA (1 s/30 s, 2-10 Hz, on 4, off 1.5) detections.
Hours (20 one-sided tests, "higher than usual"):
- 12: median level over the last 1, 3, 6 h in each band, divided by the median of the same clock window on the previous 7 days.
- 4: event count over the last 1, 3, 6, 24 h, (n+0.5)/(mean of same clock window over previous 7 days+0.5).
- 1: tremor: highest 10-min median 1-5 Hz level in the last 6 h over the median of the previous 24 h.
- 2: Spearman trend of 10-min median level over the last 3 h, 1-5 and 5-10 Hz.
- 1: templates: every STA/LTA event of the last 6 h (at most 20 largest) is a 6-s template (2-8 Hz) matched (|CC|>=0.7) over the last 7 days; statistic =
  matches per hour in the last 24 h over matches per hour in the 6 days before (+0.05 each), self-matches removed.
Weeks (10 one-sided tests): night only (16:00-22:00 UTC, 21:45-03:45 local): median level of the last 20 days over the 20 days before, and of the last 7 days
over the 20 days before, four bands each; the same two for event counts.
Controls: the identical statistic at "pseudo-failures" at the same clock time on every other day with >=80 % data, June-mid October 2020-2024 and 2026,
leaving out any window that touches 26 Aug-2 Sep 2026 (hours: 26-27 Aug only for the current window).
Decision: p=(1+number of controls at least as high)/(1+number of controls). A single test is "unusual" at p<0.01; a precursor is CLAIMED only if p<0.05/30=0.0017,
or, where controls are too few to reach that, if the value exceeds every control AND the same change is absent at a distant station (IN.SHL, 697 km).
False-positive rate = share of pseudo-failures at which at least one of the 20 (or 10) tests has p<0.01.
Rain (daily totals, reanalysis) is compared with levels; a level rise that follows rain is not counted as a precursor.

## C. Smallest detectable failure
LP amplitude of the 26 Aug slide at KKN is scaled linearly with volume (100 million m3) and with distance as r^-0.5 (range r^-1); noise = measured LP at UT60 (25 km),
UT55 (48 km), KKN (59 km), EVN (131 km). Threshold = A x median and A x 95th percentile background. Checked against the two smaller slides.
