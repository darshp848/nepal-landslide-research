> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Two advisers, asked separately on 24 December 2026

## Adviser A (numbers checked against the table)
- The change step marked 88 to 100 % in every size class. The ranking passed 31 % of events of 0.1 to 0.25 km2 against 77 to 80 % above 0.5 km2. The readers then dropped a third of what passed; above 1 km2 only 53 % were kept.
- Events with more than 60 days between the images before and after: 0 of 7 found. Image years are not the cause (40 % found for 1999 to 2012, 49 % from 2013).
- The rule looked for clean ice turning dark; that does not fit Nepal. Unlisted but real events were punished.
- Advice: give readers a wider view and a difference picture; read every clear image near chosen slopes; use unopened events for the test, Chugach among them. Drop the complete record.
- Other sources of dates, not checked: Sentinel-1 brightness change since 2014; long-period seismic detections; debris carried by moving glaciers; height change on glaciers 2000 to 2019; the disaster loss database of Nepal; expedition reports.

## Adviser B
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
