> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# farflow2: files

- `farflow2.md` the report; `fig1_widths.png`, `fig2_rules.png`
- `frozen.txt` hashes and times of each step; `protocol2.md`, `rules.json` the rules, fixed first
- `tables/cases_frozen.csv` the 46 cases with sources, start points, outcome, how far each was checked (empty = the source gives a dam or a mapped area as the end, not a length); `tables/cases_scored.csv` the same with measures and calls
- `tables/left_out.csv` every candidate left out, one reason each; `tables/dois.csv` every DOI in both tables with the title behind it; `tables/aspect.csv` slope direction, from the sources
- `tables/scores_new.csv` scores and all splits; `within_region_new.csv`; `gate.json`; `pooled.csv` (POOLED, not a test); `events_2026_last.csv`
- `paths/` predicted paths and measures; `after/` re-run of three long paths, made after the scores and counted nowhere
- `scripts/` numbered in the order they were run. 03 is the first run's script; only its region list was extended. 14 and 15 were written after the scores.

Volumes marked R are reported; volumes from a mapped area (4 New Zealand cases) are guessed with the first run's formula. Widths, falls and ice shares are measured here.

## Choices made without asking
- Short needs a stated or mapped end. A landslide dam that a list says never failed counts as an end.
- Dams that failed later, or with no flood distance given, are "cannot tell" and left out.
- Start points up to 1 arc minute off were allowed. None was moved after heights were opened.
- Pida Lake: the longitude labels on the paper's map are 15 minutes too low. I corrected them with named places (GeoNames).
- Ontake 1984 (about 12-13 km in all, about 4 km beyond its main deposit) counts as short, marked borderline.
- Vajont's 20 km run is my reading from the towns named.
- Many papers were read only as abstracts or tables, among them those for Salkantay, Mount Munday, Brenva and Bawakaraeng.

## Sites that refused or limited me; I stopped there
- Springer: 503, so one list of 188 landslides was not seen.
- Zenodo: 403 after several downloads. DesignSafe: 403.
- University of Zurich archive: connection closed, so a century-long list of Alpine rock slope failures was not seen.
- Wikimedia: 429. Crossref: 429 part-way; the other 16 DOI titles came from Scite.
- OpenStreetMap search (Nominatim) and Overpass: errors.
- ScienceDirect, MDPI, Wiley, Dryad and SSRN: 403. Nature and NGU: 503.
