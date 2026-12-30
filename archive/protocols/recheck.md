> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# recheck: try to break the numbers the final report rests on

You did not do this work. Assume it contains mistakes and look for them. Use only public data. Fix nothing silently: report every difference.

## Numbers to redo, most important first
1. **Valley alarm software** (branch `claude/stoic-sagan-trnazt`, folder `valleyalarm/`, open pull request 2). Its false-alarm counts were never rerun: two stations 8 in 7.2 station-months; two eight-station networks 2 in 32 station-months, which is about
   4 network-months; 0 of 60 earthquakes; 5 of 8 held-out landslides found; Langtang alarm 50 s after the collapse. Rerun them from freshly downloaded data with the frozen rule. Then draw **new** quiet days at random (seed written down first), at least 4 more
   network-months, and count again. Do not change the rule and do not push to that branch.
2. **HEAT01** (`data/gaps/HEAT01.md`, `code/gaps/heat01.py`, `data/gaps/heat01.csv`): unusual heat is no warning sign in 53 cold-mountain collapses (mean rank 0.51). Write your own version from the rule text, without reading the script first. Also count each place once
   (one volcano, Iliamna, appears many times) and say whether the answer changes.
3. **One- and two-station rules on 32 past collapses** (`docs/notes/notquake.md`, `data/results/notquake/`): 7, 9, 26 and 5 caught. Recompute from the scored table, then rerun at least eight cases from raw records, half of them misses.
4. **Orbits** (`docs/notes/orbits.md`, `code/orbits/`): 20.6 % of steep high ground unseen by Sentinel-1 and NISAR, 1 to 2 % left with one more group. Rebuild with Copernicus DEM GLO-30 and today's public orbits. Check the angle ranges of Capella, Umbra, StriX and iQPS against their
   makers' documents; they were typed from memory.
5. **Forecast simulation** (`docs/notes/forecastsim.md`): read the design and look for choices that favour the headline (11 % against 39 %). Rerun only what fits in an hour.

## For each number say
*holds*, *holds with a change* (give the new value) or *fails*, with your value, a 95 % interval and the cause of any difference. Then list the three claims in `docs/FINDINGS.md` that you would trust least, and why.

## Deliver
`docs/notes/recheck.md` (at most 900 words, a table first), your scripts in `code/recheck/`, and result tables. A finished check of items 1 to 3 beats a shallow look at all five.
