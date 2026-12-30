> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Pass marks, written before the first result

Committed together with `settings.json`, the detector (C and Python) and the list of recordings to replay (`replay/plan.json`), before any recording was run through the detector. Later changes are listed at the bottom, with the reason.

## Marks from the task

| No. | Mark | How it is judged here |
|---|---|---|
| M1 | C and Python give the same alarm decision on every recording, and times within 1 s | Same number of alarms, and each pair at most 1 s apart, on every collapse, earthquake and background recording that is replayed. The same converter codes go into both |
| M2 | Thirty simulated days of real background noise without a crash, a stuck state or a lost sign of life | The whole station firmware on every 30-day background record, with memory and overflow checks on for at least one of them. **Crash:** the program stops or a check fires. **Stuck:** an episode longer than 900 s, or no decision for 3 s although samples arrive. **Lost sign of life:** more than 600 s + 5 s between two of them leaving the radio. The unit's clock passes its 49-day overflow during the run |
| M3 | The radio message leaves within 5 s of the decision | The frame has **completely left** the antenna 5 s after the detector's decision, in every one of 1,000 trials with other radio traffic keeping the channel busy 20 % of the time, and in every replayed alarm |
| M4 | Fits the processor with at least 20 % of program and working memory free | STM32WLE5CC: 256 kB program, 64 kB working memory, so at most 204.8 kB and 51.2 kB. A linked program for the Cortex-M4 with stack from the compiler's own figures, plus a stated allowance for the hardware layer that is not written |
| M5 | Fourteen days without sun at -20 C by calculation | The battery chosen lasts at least 14 days at -20 C, aged, without any charge, with one earthquake false start a day |

## Reported whatever it is, no mark

- Collapses caught and earthquakes that raise an alarm. **This checks the code, not the idea:** the wide test is the job of the study `valleyhead`.
- False alarms per station and year on the background, with a 95 % interval (Poisson, exact). Alarms that fit a listed earthquake are counted apart **and** in the total.
- Seconds from the first loud second to the decision.

## How the recordings are chosen

Fixed in `replay/plan.json` by `replay/make_plan.py`, from station lists and catalogues only, without looking at a waveform:

- **Collapses:** every case of the table `notquake/cases_scored.csv` (24 December 2026) with a known time and an open vertical velocity channel of at least 40 samples a second within 20 km. Broadband first, then short-period, nearest first. The first that delivers a usable record is taken; a second site 1 to 10 km from the first is taken for the test with two stations.
- **Earthquakes:** at the same stations, the three largest of magnitude 3 or more within 100 km and two years, from the USGS list; and the six largest of magnitude 4 or more within 100 km of station 21.UT60 in Nepal.
- **Background:** 30-day stretches at mountain stations, start days drawn with a fixed random seed.

A recording counts as unusable if more than 10 % of the 24 h before the event, or anything from 60 s before to 300 s after it, is missing. Unusable ones are listed.

## What a replay is

The recording is turned into ground speed, passed through the response of a 4.5 Hz geophone, given the converter's own noise, cut off at its range and brought to 175 samples a second. The detector gets **24 hours before the event instead of 30 days**, so its "usual noise" is one day old.

## Changes after this page was committed

1. **Sensor constants, 24 December, after two collapses had been tried** (case 16 and Blatten, both caught) and before the rest. The first version gave the 4.5 Hz geophone the river unit's 1 kohm resistor. With the data sheet's coil and a moving mass of about 11 g that would damp it to about 1.5 instead of 0.6. Now: no resistor, 28.8 V/(m/s), damping 0.56, coil 375 ohm. `sensor` and the two coil limits in `care` changed; no threshold of the detector did. All recordings were run again from the start.
2. **Station archived under two networks, 24 December, after the first full replay.** KHIT is listed under AK but its data sit under XZ. The replay now tries both. That brings Mount Steller back in; no other choice changed.
3. **Self test exactly one second long, 24 December, after the first background month.** In that month the whole station and the bare detector disagreed about faint alarms, because the daily coil test moved the place where each second begins. The test now takes one whole second. The replay also runs the detector with its seconds shifted by a quarter, a half and three quarters, to show how many decisions hang on that.
4. **After the skeptical review, 24 December.** The review ran the code and found real faults, all in what surrounds the detector: a second collapse within 10 min was sent with the old onset, or not at all after CANCEL; a self test during shaking could make the station deaf for a day; a partner that talks but cannot feel blocked `FLOW`; battery limits belonged to the other cells; the 1,000 trials of M3 bypassed the decision. All fixed, with tests, and everything run again. In the count of events, a second in which the rule is met now counts even if an alarm shortly before keeps it from being a *new* alarm; times are 1 s later because the decision falls at the end of a second. Pairs of real records now go through two linked stations.

**No threshold of the detector was changed after any result.**
