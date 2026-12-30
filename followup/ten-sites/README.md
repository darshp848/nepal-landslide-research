# Could other sensors confirm ten radar candidates?

[Project overview](../../README.md) · [All follow-up studies](../) · [Illustrated report](findings.html)

**Result.** All ten remain unresolved. The test asks whether later observations support the earlier estimate of steady downhill movement. It cannot establish that any slope is safe or stationary.

## Why this test

A signal can repeat because of the radar system, local weather or terrain. A second radar mission and optical imagery offer different ways to check it. The AI selected ten candidates before measuring their new displacements. Only P602 has its center in Nepal. The other nine are in southern Tibet. This sample cannot represent all 195 candidates.

## What the AI did

For each site, the analysis calculated how much of the earlier estimated movement NISAR should see from two directions. It checked the number of usable dates, viewing angle, noise in nearby terrain and sensitivity to moving the measurement boundary by one pixel. It also compared optical estimates from Landsat and Sentinel-2 with nearby controls.

## What it found

Of 20 site and track combinations, 14 had enough observations, nine also had a useful viewing angle and two also had enough controls and position checks. In neither of those two did the expected change exceed the local control scatter. No site passed in both directions.

The optical estimates at all ten sites were smaller in magnitude than the scatter in nearby controls. A separate test in Switzerland, France and northern California lacked a pixel that remained usable across every required comparison within each fixed test circle. That left the transfer of the method to other regions unresolved.

## What to check next

Two unusually large radar signals motivated a [closer look at P179 and P523](../two-slopes/). Selecting them for their size makes them useful for investigating measurement errors and a poor sample for estimating how common movement is.

[Selection and test rules](evidence/protocol.txt) · [Site locations](evidence/sites.json) · [Radar comparisons and limits](evidence/nisar_summary.csv) · [Tests in other regions](evidence/transfer_chains_csv.csv)

In the radar table, start with the rows labeled `combined`. Compare `predicted_mm` with `plane_mm` (observed change after correcting for nearby terrain) and `reference90_mm` (control scatter). Read `limits` before interpreting any difference.
