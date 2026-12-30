netalarm: does an alarm that needs several stations to agree work where one or two stations failed?

Read netalarm.md first. netalarm_cases.csv = the 55 sealed cases (columns a_ = up to eight stations, b_ = nearest three, n3..n8 = nearest 3 to 8; main_result = the 17 that count).
netalarm_quiet.csv = 550 network-days; false_level1.csv = every false alarm, for 3 to 8 stations; quake_runs.csv = earthquakes; control_seen.csv = the software's own table repeated here.
FROZEN.txt = hashes of the software, recipe and scripts, with times. recipe.txt = how stations, regions, days and causes were set. notes_after_freeze.txt = what changed later.
software/ = valleyalarm as it came, unchanged. rates.json, spacing.json = all counts with intervals. raw/quiet.jsonl = one line per quiet day; raw/networks.json = the 30 networks.

Order of the scripts (run from the folder that holds netalarm/ and notquake/ of the last job, with CS_WORKDIR set): na_cases, na_run, na_quiet (na_quiet_bulk = same days, faster download), na_quake, na_final,
na_spacing (chosen after the results were seen), na_figures. They use the station lists, sealed cases and earthquake list of track notquake. Seismic records are not included.
