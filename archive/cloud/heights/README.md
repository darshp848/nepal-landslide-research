> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# What is in this folder
- `heights.md`: the answer. `fig1` to `fig3`: its figures. `PROTOCOL.md`, `frozen.txt`: rules and hashes fixed before any case was looked at.
- `tables/cases.csv`: all 154 listed failures north of 54° N since June 2012 (lahars left out): strips, status, change, state. `tables/scores_all_footprints.csv`: every scar and like slope with its scores. `tables/summary.json`: counts, odds ratios, verdicts, by group.
- `tables/frozen_controls.csv`, `frozen_sites.csv`, `frozen_cases.json`: like slopes, pairs and outlines as frozen.
- `tables/proof_planted.csv`: the planted test by place. `tables/first_sign.csv`: when signs show (strips after the tested pair were not tried). `tables/langtang_coarse.csv`: the coarse maps. `tables/blind_scores.json`: scores on codes, written before the key was opened.
- `scripts/`: s01 to s09, in order. `s07b` is s07 with one more case let in; `s08`, `s09`, `run_proof.sh` and `run_cases.sh` were written at or after freezing. `chain.sh`, which only starts s01 to s03, ran before it and was not hashed. Paths at the top of `common.py` need changing to run elsewhere.

"Not measurable" is never counted as quiet. No standing slope is named as about to fall: like slopes are comparison ground only.

Inputs to fetch before running s01 (open, no login): USGS 10.5066/P90VGCSK (Events.csv, GIS_shapefiles.zip), 10.5066/P97JTGDH, 10.5066/P14MQPGO; Zenodo 10.5281/zenodo.6510034; RGI 6.2 (cluster.klima.uni-bremen.de/~oggm/rgi/rgi62.zip). Heights, Copernicus GLO-30 and ESA WorldCover are read directly from their open stores.
