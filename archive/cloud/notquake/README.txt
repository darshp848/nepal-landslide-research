notquake: does the "not an earthquake" alarm work on collapses it has never seen?

Read notquake.md first. cases.csv = all 97 collapses; summary.csv = all rules against the marks.
Frozen before any collapse record was fetched: rules_frozen.json, protocol.txt, scripts/t1_detector.py, scripts/nq_features.py (hashes in FROZEN.txt),
cases_sealed.csv (hash in FROZEN_cases.txt). Choices and repairs after that: notes_after_freeze.txt.
rulec/ = the other chat's seven files, unchanged; hashes and judging rules in addendum_rulec.txt.

Order of the scripts (run from the folder that holds notquake/, with CS_WORKDIR set to a work folder; records are fetched from open data centres and cached there):
nq_stations, nq_fetch, nq_cases, nq_control, nq_score, nq_causes; nq_days, nq_quakes, nq_delay; nq_rulec, nq_rulec_misses, nq_days_c; nq_rates, nq_final, nq_figures.
nq_figures.py uses a figure-style helper if present and runs without it.

Tables: cases_scored, case_scores (case_scores_first_run = before the Sikkim repair), rulec_cases, rulec_misses, days, false_alarms, quakes, list_delay, station_health, rates.json.
raw/ = one line per station-day, for my rules (days.jsonl) and for Rule C (days_c.jsonl). The seismic records themselves are not included.
