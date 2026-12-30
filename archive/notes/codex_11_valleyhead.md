> **Historical project record.** AI-generated analysis or review, December 2026. The [project guide](../README.md) records later changes and limitations.

**Verdict: the published counts hold up, but the test is harsher on rule b than it appears.** Dropping these particular rules is justified. Dismissing near-source detection generally would go beyond the evidence.

### B. Problems with the blind test, worst first

1. **Rule b can reject an entire collapse after one premature decision.** `rules.py:10–20,38–39` selects the first qualifying second, then checks shape. Even a rejected candidate consumes the episode. Another chance requires both a gap exceeding 120 s and over 600 s since the previous candidate. A signal developing the right shape later gets no second chance.

2. **The clock is uncertain.** `rules.py:44–54` searches for the strongest peak from −60 to +240 s, then walks backwards to three quiet seconds, stopping at −120 s. Earlier unrelated shaking can start the clock too soon. Conversely, the search limit can underestimate delay. Three cases hit that limit (`cases.csv:103,128,166`). The 90 s comparison itself is correct and inclusive (`evaluate.py:23–25,36`), but 54 loud seconds out of 60 leave little time for gradual growth.

3. **One guaranteed rule-b miss.** E149’s estimated onset is 00:01:56 UTC (`cases.csv:137`). Rule b requires over 300 prior noise samples, unavailable before its deadline because processing restarts at midnight (`rules.py:26–27,35–37`; `evaluate.py:27–33`).

4. **The early catches are unproven.** −411 and −61 s are legitimate under the frozen −600/+90 window (`protocol.md:15`; `cases.csv:116,138`). Neither establishes detection of the collapse. Precursors and accidents cannot be distinguished here. Only one recorded catch follows onset (+49 s). Earlier alarms can also suppress subsequent genuine alarms.

5. **Noise and health.** The baseline is a median of sampled half-hour medians, accepting as few as six of sixteen samples (`vh.py:119–133`). Seasonal changes can distort thresholds. E75’s radio-link noise passed the health test and counted as a miss (`cases.csv:133`), contrary to the task’s broken-record instruction (`TASK_valleyhead.md:22`).

### A. Independent recount

| Claim | Finding |
|---|---|
| 17 large sealed cases, seven places | **Matches** (`cases.csv:102–171`) |
| a 3/17, b 0/17 | **Matches**, two places and zero respectively |
| Annual false alarms | **Matches**. 474 and 35 over 1,025.5 station-days give 168.82 and 12.47 (`quiet_time.csv:14–30`) |
| 8/17 within 150 s | **Matches** including early alarms. Six are post-onset. |
| Nine by catalogue time | **Matches** for recorded alarms using −600/+90. Only five follow catalogue time. |
| Near earthquakes | **Matches** 163 sampled, a 94, b 2 (`near_earthquake_test.csv:118–280`). The 2,813 denominator **cannot be told from CSVs**. Notebook lines 2672–2689,6592 support it after excluding IV.BRMO. |

Four sealed stations fell below 60 healthy days.

### C. Extra collapses and credentials

**Station selection differs.** `valleyhead_extra.py:108–110,121–133` limits selection to four stations, excludes strong-motion candidates and reports multiple results without choosing the frozen nearest healthy station (`protocol.md:12`).

**Channel order differs** from `vh.py:13`. Extra line 86 prefers HHZ before SHZ and omits fallbacks. Noise calculation and sampling times match. Lines 83–96 concatenate separate half-hour downloads instead of reading full AWS days or one combined request (`vh.py:48–56`). Partial responses can change available samples.


**Ran** isolated Python CSV recount and local text inspection. **Read only** detector, notebook, wrapper and relevant installed source. **Did not check** waveforms, live authentication, servers or credential files.
