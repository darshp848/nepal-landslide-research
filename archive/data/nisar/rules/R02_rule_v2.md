> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# R02. Phase rule version 2

Version 1 (`code/nisar/rule.py`, `run_rule.py`, results in `flagged_clusters.csv`) stays as it is. Version 2 is `code/nisar/rule2.py`: the same
thresholds (coherence 0.35, floor 2 cm per 12 days, 4 x scatter, 0.10 km2, slope 25 deg, glacier label at 50 %, ring 500-1500 m, 25 % ring cover,
30 % persistence) with five coding faults fixed, F1 to F5, listed at the top of the file. No threshold was changed or re-tuned, so nothing was
fitted to the scar. Because I know version 1 flagged the scar with 18 cells against a minimum of 16, a small change in coverage can remove or keep
the flag; the result is reported whichever way it goes.

Known limits kept on purpose, not fixed: a rate threshold (cm per 12 days) doubles the displacement needed in a 24-day pair; the acceleration
standard error is not a calibrated one, so acceleration is dropped from version 2 rather than repaired.
