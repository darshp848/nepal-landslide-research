> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

crackbase, 24 December 2026
- docs/notes/crackbase.md: the note. Start here.
- figures/: two figures. tables/: all counts, every tile's scores, availability, sensitivity checks.
- frozen/: protocol, case list, controls, scoring passes, and frozen.txt with SHA-256 and times.
- scripts/recount.py recounts the main table from the scores. scripts/crackbase_all_cells.ipynb holds every cell as it was run (not a clean pipeline; needs network, rasterio, pyproj, OpenCV).
- example_tiles/: four 400 px samples. Source: Federal Office of Topography swisstopo.
- positions_and_key_not_for_publication/: tile key and exact positions of standing slopes, only so the hashes can be checked. Please do not publish this folder.

Corrected after a check, same day: the per-1,000 numbers now average steepness over whole 400 m squares (before: within 100 m of the centre); matched odds ratios with the frozen case-set bootstrap replace pooled ones; the note says that a sign needs both passes; growth counts 17 and 36 comparable pairs. Scores, frozen files and verdict are unchanged.
