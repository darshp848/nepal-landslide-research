> **Archive · December 2026.** AI-generated working note. Later tests can supersede these interpretations. See the [project guide](../README.md) for corrections and data limits.

# Separate check of the Sentinel-1 signal loss (main session, 23 Dec 2026)

Code: `code/s1slc/recheck_main.py`. Same HyP3 coherence grids as the `s1slc` track, none of its statistics. Each place is compared with itself: median coherence of its other 12-day July-August pairs (2018, 2024, 2025, 2026)
minus coherence in the pair. Places: the source outline shifted over ice-free, visible ground with similar slope (+-8 deg) and height (+-500 m), in the same scene.

| Last pair before the collapse | Source coherence | Drop at the source | Typical drop | Similar places with a drop as big |
|---|---|---|---|---|
| Track 121, 7-19 Aug 2026 | 0.38 | 0.41 | 0.03 | 0 of 1,608 |
| Track 19, 12-24 Aug 2026 | 0.36 | 0.47 | 0.02 | 0 of 1,259 |

- The pair before on track 19 (31 Jul-12 Aug) was also first: drop 0.15, 0 of 1,259 as big.
- **Being first is not enough.** The source was also first in an ordinary year (track 121, 25 Jul-6 Aug 2018, drop 0.15) and 4th in 18-30 Jul 2018. The size is what is unusual.
- **Drops of 0.40 or more elsewhere:** none in 31 of 33 pairs. In the other two (3-15 Aug 2024, 17-29 Aug 2025) many separate places dropped together (10 and 35), which looks like weather. Cause not checked.
- Places overlap, so 1,259 and 1,608 are far fewer independent slopes. One scene, one collapse, and the 0.40 was chosen after seeing the result. **Exploratory.**
- Signal loss does not say why. Motion too fast to follow, rockfall, or fresh debris would all do it. The last image was 50.6 h before the collapse; when it became public was not checked.

## Rule B, frozen here for testing on other collapses
Alarm in a 12-day pair when both hold:
1. mean coherence of the slope is at least 0.40 below the median of its own other 12-day pairs from the same two months, all years available (at least 6 pairs);
2. fewer than 1 % of similar places (slope +-8 deg, height +-500 m, ice-free, visible, same scene) dropped by 0.30 or more in that pair.
