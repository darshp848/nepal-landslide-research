> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Recount of findings_current.md

## Corrections that affect warning claims

**L42–43. Loudness caught 1/17 within 90 seconds.** Three rows say “caught”, but Iliamna cases E55 and E352 rang 411 and 61 seconds *before* first shaking. Only E20 (+49 seconds) qualifies. The chosen rule caught 0/17. Adding the nearest usable record for each later case gives 2/20 and 1/20 respectively. Askja accounts for both additions. The paired rule remains **undecided** under the latest correction. Its 12 trials span three places, including one radio failure with blank outcomes. The one-station analysis counts that failure as an operational miss. Two other large sealed events lack usable records. Repairs after opening changed the original sample from 15 to 17.

**L39–45. A five-minute catch rate cannot establish one-minute benefits.** Only 3/17 alarms met one minute by catalogue clocks, each uncertain by 60 seconds. Seven more new large collapses lacked three stations. The 6/17 five-minute result becomes 6/13 without the Taiwan storm. Four nearby storm events share one resampling unit. Butangbunasi and Taoyuan have different times, so I retained both. I counted Tracy Arm once across stations and treated Chamar’s October 10 UTC and October 11 local dates as one event.

The network gave 25.1 false alarms per live year, excluding 39 days with zero live hours. Filtering leaves 7.9 (exact 3.9–14.1, network bootstrap 2.2–15.1), still compatible with exceeding 12. By minute 28, 135/150 earthquakes had appeared but only 126 had reached the filter magnitude. Slow waves gave 24 timely catches, 23 after filtering, with 561 and 222 false alarms respectively. Two early alarms explain the withdrawn 26.

**L61.** The place table says Syabrubesi last reported at 08:40 and was silent at 08:50. The page says it reported at 08:50. No telemetry resolves this. The 20–30 minutes assume immediate recognition of silence. Betrawati’s gauge interval starts at 42.8 minutes and ends at 52.8.

## Selection and fragile results

- **L24–25.** Only the old rank (83/5,662) is reproducible. Grid offsets exist. The corrected footprint rows are missing. Of 87 screen candidates, 20 have exclusion reasons and one lacks a precise location. Keep 59 unreadable cases separate. The sole visible hit, Matai’an, also flagged one and two years earlier. Its 18 controls matched size but averaged 34° versus 41°, 2,048 versus 1,880 m and 51% versus 77% coverage. One flip erases the advantage.
- **L26–27.** Of 78 processed height cases, 36 were unreadable and three lacked enough controls. Two of three hits share a location and the Iceland outcome was known. Recovery on usable cases was 388/566 for planted five-metre changes. Among nine usable photo cases, removing Elliot Creek’s below-limit hit changes the one-sided chance probability from .008 to .071. Even with all three hits, the site bootstrap spans 0–67%, including 5% where the exact interval excludes it. Matai’an appears here too.
- **L30–33.** Four regions support a planted gain under resampling, but even four wins give one-sided sign p=.0625. Losing 14 tree hits can erase bootstrap separation. The interval for real movers already includes zero. Region-specific thresholds used reversed images, so the true false-alarm rate remains unknown. Alaska history gives 71/161 after retaining the first site within 500 m by year then ID and requiring 30° for a hit. Spatial resampling widens 36–52% to 32–55%. The equal-area comparison lacks maps. The second search found 33/59. The first lacks event links.

## How easily tests fail

At true performance exactly on each mark, independent trials miss the count threshold 50% of the time for 9/17, 43% for 16/32, 31% for 2/4, 55% for 5/44 rock screens and 51% for 36/59 searches. Yet zero of 17 at 50% has probability .0000076, rising to .0078 for seven perfectly correlated places. Heights need 16/39 at 40%. Missing that mark costs 49%, but three or fewer occurs with probability .0000068. The tremor rule needed two of four catches. Three of 1,152 settings met both marks only after looking. Tremor alerts exceeded 12/year at two stations. At both boundaries the combined test fails 96% under independence. A rule barred by baseline conditions cannot pass. No raw coherence rows establish that premise.

## Scope

CSV lines refer to findings_current.md, including repeats and withdrawals. Dates and times are single values. Matches use displayed precision. Input agreement cannot verify events. Intervals are 95% Clopper–Pearson or Garwood. Blocks resample whole places, storms, networks or stations 40,000 times, using 10 km connected groups where unnamed. Zero-only bootstraps conceal uncertainty. I used 365.25 days/year and supplied runup year fractions. The CSV gives thresholds, flip criteria and assumptions.

I could not verify original imagery, waveforms, external accounts, preregistration, NISAR exposure, coherence, delivery logs, river links or simulation trials. Conditional calculations from page counts or summaries remain unverified. I used study descriptions for rules and corrections, never as observations.
