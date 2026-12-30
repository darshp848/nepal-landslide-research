> **Historical project record.** AI-generated analysis or review, December 2026. The [project guide](../README.md) records later changes and limitations.

**Drop the nationwide automated search for today if the first search also fails. Keep the historical-record project.** I would spend six hours testing whether people can reliably identify collapses at specified slopes.

### 1. Why it failed

The Saint Elias table reveals a stronger size effect than the summary suggests.

| Deposit class* | Change | Ranked | Accepted |
|---|---:|---:|---:|
| ≥0.5 km² | 58/59 | 46 | 33 |
| 0.1–0.5 km² | 76/85 | 40 | 30 |

*The survey actually measures source plus deposit.*

- `cands.py` explicitly says Glacier Bay supplied no bare-ground training events. Its substitute requires 222 pixels (0.20 km²), twice the requested minimum, plus five other cuts.
- `breaks.c` requires four bare observations before and three afterwards. `fetch_nepal.py` excludes February–mid-September, including the immediate aftermath of Seti and Langtang 2015.
- `reading_rule.md` rejects patches resembling previously exposed rubble. That risks rejecting repeat collapses at precisely the sites of interest.

Alaska is a useful engineering benchmark. It cannot establish Nepal sensitivity. Equally, the 44 unmatched candidates are unresolved, not 44 demonstrated false alarms.

### 2. Six-hour attempt

**Chugach is the best apparent untouched test.** I checked the actual shared ZIP. It contains only Glacier Bay and Saint Elias cases. `pastplaces_all/frozen/cases.csv` separately contains 118 Chugach events, 18 large. The [USGS inventory](https://doi.org/10.5066/P14MQPGO) supplies outlines and dates. Verify the running search has not independently used it.

1. **Hour 1:** Freeze a random sample of 40 Chugach events and 40 matched non-event intervals at comparable slopes. Hide locations, dates and answers.
2. **Hours 2–3:** Fetch registered Tier 1 Landsat crops across all seasons. Show source, entire runout and deposit, with Sentinel-2 where available.
3. **Hours 4–5:** Two independent blind readings. Require fresh scar or coherent downhill change. Delineate deposits separately.
4. **Hour 6:** Reveal answers. Report sensitivity by size, false positives and unobservable cases. This tests targeted reading only.

No named Nepal holdout is demonstrably untouched. `finish_list.py` confirms Nupchu and Saldim were examined. The other 21 Roback slides were not individually inspected by search two, but their types remain uncertain.

### 3. Smaller deliverable

Audit Langtang and Chamar’s 500 m and 2 km surroundings, 1988–2025. Publish confirmed earlier failures, date brackets and observable years. This could establish local recurrence. It cannot establish predictive advantage or national completeness.

### 4. Different dates

Mine the free [Himalayan Database](https://www.himalayandatabase.com/downloads.html) expedition accident narratives for dated icefalls and rockfalls. Verify deposit size independently. Expect climbing-route bias.

**Keep the original pass marks. Treat this as a separate experiment.**
