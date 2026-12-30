> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Exploratory tests (not registered; designed after seeing the final-hours events)

E1, written 2026-12-24T02:03:04 UTC after seeing the KKN event list and envelopes of 26 Aug 00:00-02:52, before it was run on any other day.
Idea: a source on the failed slope reaches EVN (131.4 km) (131.4-59.3)/3.3 = 21.8 s after KKN (59.3 km) in S/Lg waves.
Rule: 2-8 Hz envelope (0.5 s, 3-s mean) over its trailing 10-min median at both stations; score = max over lags 21.8+-4 s of min(KKN(t), EVN(t+lag));
event = local maximum of score >= 2.0, at least 20 s apart; events whose KKN envelope stays above 2.0 for more than 60 s are dropped (regional earthquakes).
Negative control: same count at mirror lag -21.8+-4 s. Statistic: events in the 3 h ending 60 s before failure.
Controls: every non-overlapping 3-h window with >=80 % data at both stations, 1 Jul-14 Sep 2026, except 26 Aug 00:00-27 Aug 24:00.

E2, written 2026-12-24T02:05:40 UTC after E1 was scored on Jul-Sep 2026 (target 9 events with score >= 3 in 2 h, highest control 6).
Rule: ALERT when at least 7 E1 events with score >= 3.0 fall within 2 h. New, unseen test data: 1 Jul-15 Oct 2024 and 15 Sep-15 Oct 2026, wherever KKN and EVN
both have data. Reported: number of alerts per month of usable time, whichever way it goes.
