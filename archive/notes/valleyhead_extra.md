> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# valleyhead_extra: the three collapses the valley-head test could not reach

24 December 2026. Added after the verdict, with the test's frozen rules and settings unchanged (`code/gaps/valleyhead_extra.py`). Records from EarthScope, fetched signed in with a free account, 137 requests, about 31 MB in the scoring run. It was written down beforehand that the verdict could not change.

| Collapse | Station, distance | Loudest, times the usual noise | Loudness rule | Chosen rule |
|---|---|---|---|---|
| Askja, Iceland, 2014 (about 20 million m3) | Z7.MOFO, 3.5 km | 1,612 | **caught, 56 s** | **caught, 55 s** |
| the same | Z7.ASK, 4.7 km | 1,359 | caught, 57 s | caught, 56 s |
| the same | Z7.DNGA, 4.7 km | 1,335 | caught, 57 s | caught, 56 s |
| Mount Steller, Alaska, 2005 (about 50 million m3) | XZ.KHIT, 12.0 km | 20,170 | 139 s, too late | missed |
| Mount Haast, New Zealand, 2013 (about 2 million m3) | 9F.LABE, 5.5 km | 44 | missed | missed |

Seconds count from the first shaking the program can see. No usable record: AK.KHIT, 9F.COSA (no data for the day), Z7.OSKV (gaps). Two more stations for Mount Haast at 15 km also missed it.

- **With these, nearest healthy station each:** chosen rule 1 of 20, loudness alone 4 of 20. Still far under the 50 % mark.
- **Askja is the first catch by the chosen rule on a large collapse it was not tuned on.** One place, so it shows only that the rule can work.
- **Mount Steller shows how much the clock matters.** The program sees the first weak shaking 88 seconds before the listed time. Counted from the listed time the loudness alarm would have come after 51 seconds. The mark counts from the first shaking, so it stays a miss.
- **Mount Haast:** the shaking passed 40 times the usual noise for only 4 seconds. The rule needs a minute.
- The first run said "no data" for every station. That was our script, which had skipped the quiet-day samples, not the archive.
- **Not quite the same procedure:** rules and settings are the frozen ones, but this script looked only at the four nearest stations and left strong-motion sensors out (found by the review by Astra). So this is an addition, not part of the test.
