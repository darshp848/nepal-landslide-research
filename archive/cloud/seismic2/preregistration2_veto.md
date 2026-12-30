> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# The one addition: a high-frequency veto. Frozen 2026-12-24T03:48:44Z, before any 2024-2026 alarm was measured with it

**Rule.** A KKN alarm stands only if 5-10 Hz shaking also rose by at least **k = 10** times: largest 10-s RMS from onset to max(alarm, onset + 40 s) over the median 10-s RMS of the 300 s ending 10 s before onset. Otherwise it is dropped. An alarm that cannot be measured stands. The alarm is issued no earlier than 40 s after onset.

**Why.** Rocks absorb high frequencies over distance, so large far earthquakes arrive without them.

**How k was chosen (2020-2023 only, `b3_design_table.csv`).** Smallest value that left both rules at or below 0.8 false alarms per 30 days (a margin under the mark of 1) and kept at least 95 % of 53 catalogued earthquakes within 2.5 deg. k = 8 left 0.94 for the 120 s rule; k = 10 left 0.43 and 0.74 and kept 98 %.

**Considered and not used.** Arrival order at SHL: 95 % of distant-earthquake alarms with SHL data showed long waves at SHL within 60 s of KKN, but SHL has no data for much of 2023-2024 and only one addition is allowed. EVN is not live. Duration would delay the alarm.

**Known risk, written before the test.** The stand-ins for nearby sources are earthquakes, which are richer in high frequencies than landslides. I have not looked at this measure for any 2026 slide.

**Test, once.** 2024-2025 for the false-alarm mark; the slides of 26 August (02:52:10) and 10 October 2026 (22:38:58) must both stand within 180 s. Unseen 2026 days are reported beside it.

SHA-256 of scripts/b3_veto.py: 4b0aa5713f5a50606701f4cef90771635d9e54fdc930d2fa664eb472b55ba19d
SHA-256 of b1_alarms.csv: 73b505e97c44c75ef39eb5acdeccc25e157c1e13008308d24ad8c6542cdba63f
