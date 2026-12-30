> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# Sixfold retrospective test

Read [the answer](sixfold.md) and lead-time chart *(original reference outside this export)* first. The primary verdict uses only panel **new** for hits and **control** for false starts, variant **primary**, level **6**. All percentages are retrospective. No live monitoring or current hazard assessment was conducted.

## Repeat offline

The included tracks and metadata allow a full offline replay. Extract the ZIP. In the extracted directory with Python 3.12 and the packages in requirements.txt, run these commands.

```sh
python reproduce.py --verify
python reproduce.py --check
python reproduce.py
```

The first checks the delivered files with the standard library. The second checks the decision and simulation ledgers plus constructed edge cases. The third regenerates numerical outputs and figure in place, then tests them. Use a copy to retain the original hashes. Image bytes may vary with fonts or library version. Testing used Linux and Python 3.12.14. The code never needs network access for these commands. SHA-256 covers every file apart from the checksum list itself. freeze.sha256 is the earlier and separate commitment. implementation_notes.md describes the numerical audit.

## Data guide

| File | How to read it |
|---|---|
| rules.txt, selection.tsv | Locked choices and thresholds with site-level exceptions. Nominal cadence controls classification and gap caps. Actual dates determine observed step lengths. Unit conversions on excluded short clips are placeholders and unused. |
| sources.md, access.jsonl, search_hits.csv, records.csv | Sources, permissions, query results and inventory. Multiple series and duplicated leads do not create votes. Span is elapsed time, often including gaps. Median step can be subdaily. Packet times can be relative to a stated origin. |
| tracks.npz, tracks.json, metadata.csv | Analysis paths before alarm scoring. Row i in tracks.json gives place, channel, mode, nominal interval and resolution. Array keys append t for dates, x for observations and e for glacier error to the zero-based row number. Displacement is in mm and glacier speed in mm/day. Never enable pickle. metadata extends the locked selection to each comparison site. |
| cases.csv | One row for each candidate or comparison unit in the numerical cohorts, including short clips. Blank = unavailable. 0 = assessed miss or zero count. warn7 and warn1 use [7,90] and [1,90] days respectively. lead is the first qualifying start for that window. standing_in records an earlier run. max_last_H is the highest guarded slope ratio from H days out through the eve, at_H uses exactly day −H and max90_to_H scans from −90 through −H. A trailing maximum alone does not imply a fresh start. |
| eligibility.csv, decisions.csv | Sensor support and one row per valid site decision. The controlling point is the second highest where two must agree. v is ordinary speed, g guarded speed, f resolution floor and base the unfloored history. All are in mm/day. wt is the sensor's interval. support is used in the slope exposure. Unknown days have no row. |
| scores.csv, starts.csv, annual.csv | All levels and checks, actual start ledger at each level, and calendar year attribution by decision date. Annual support is allocated to the year of the interval end. Empty years carry no weight. For failing sites these rates use only dates more than 90 days before collapse. First_high flags a start on the first valid decision. |
| summary.csv, splits.csv | Equal slope means and pooled time rates, counts by kind, volume and speed-up proxy, and Wilson 95% intervals. slopes counts positive exposure for rates. judged counts eligible failures. Neither sparse phases nor extra points add failures. |
| satellite.csv, phases.csv | Per-case and per-phase results for all 22 judged or comparison events. Main permits limited interpolation on coarse paths, dates requires observed dates. Phase 0 starts at the earliest pre-event track date. p7 and p1 are S6 warning fractions. mean_lead is conditional on a warning. query is a separate two-loss referral. either is their union. sigma is per image in mm. Band none applies no clipping. |
| satellite_summary.csv, satellite_splits.csv | Equal-case means after equal phase averaging. evaluable is the fraction of case-phases with a week-window decision. The native_warning split measures retention among the original nine hits versus new crossings on the eight misses. |
| visibility.csv | Noise-only scale calculations in mm/year for usual ground speed. Physical definitions are in methods.md. |
| galter_metres.csv, leave_one_out.csv | Extra checks of one ambiguous sensor unit and influence of individual controls. No role in selecting the rule. |

The reference columns give the controlling channel at first week-ahead warning, otherwise the last valid week-window observation or last control decision. median_mm_d is before the floor, usual_mm_d and usual_mm_yr after. floored applies there, any_floor across the decision history, share_floor to the fraction of decisions with a floor in the leading channels. method is at reference_day and methods lists all methods seen. The first valid decision can be high after missing data, which limits the precision of the onset date.

Counts lost, images and absent are channel-images summed over phases, independent of noise draws. usable counts valid slope decisions across the entire sampled paths. n_scenes counts scheduled epochs. false_mean and query_false are mean counts before the warning window per phase, not rates. early_days sums represented earlier decision days within each phase before averaging. Dates-only miss fractions include lack of data. Simulation repeats do not increase the statistical sample of collapses.

## Rebuild from original files if needed

The full input archives were deliberately omitted. inputs.sha256 names each source. For a separate from-source rebuild, work from the parent of a directory called sixfold, put the supplied ZIP under attachments/ and extract it into packet/ so packet/earlier exists. Use the public files identified by retrieval key in access.jsonl with the hashes in inputs.sha256 under cache/. The 109 archive is a duplicate check. The source extraction also requires openpyxl, netCDF4, cftime, libarchive-c and system libarchive. For the inventory only, keep the cached search lists using their access keys and install requests and beautifulsoup4. Public indexes change and exact search snapshots cannot be guaranteed. The access log preserves the actual URLs and hashes. The optional web utilities record fresh accesses separately and are not part of replay.

```sh
export PYTHONPATH="$PWD/sixfold/code"
export REBUILD=1
python -m extract
python -m archive_paths
python -m native
python -m inventory
```

The final inventory step requires the saved metadata responses to recover the search hits. Do not run downloaded MATLAB, Python or notebook contents. The analysis does not depend on them. Component attribution and restrictions, including Preonzo noncommercial terms, are in sources.md.
