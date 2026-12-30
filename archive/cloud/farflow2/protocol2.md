> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# farflow2 protocol, written before any search for new cases and before any height data
Everything in first_run/protocol.md stays (O1-O6, P2, P4, P5, E1, E2, M1-M3, A2-A5, M5). Added here, only where TASK.md left it open.

## Rules (values in rules.json)
Q1. N: width_m below W = "long". W lies midway between the two neighbouring widths at which 21 of the 53 first-run short runs outside the Alaskan surveys (39.6 %, nearest to 40 %) are narrower.
Q2. M: features and coefficients of final_model.json, scaling refitted on the same 407 first-run cases; "long" = score above the value that 40 % of the 392 first-run short runs exceed. B: same recipe on size and fall height.

## Which cases
Q3. Outside the three Alaskan surveys, not among first-run cases with outcome yes/no. A first-run case left out or "cannot tell" may come in only if the reason has gone (a source point, a size or an end of run is now published or found). Alaska itself is allowed, from other lists.
Q4. Size: published volume >= 0.5 million m3. If only an area is published, the volume is guessed with A4 and must reach 0.5 million m3. A published volume range: its middle.
Q5. Dated in the historical record. A year is enough. Date known only to a window of images: middle of the window.
Q6. Source point: from the publication, a data file, or a database. Grade a = stated or drawn source/scar/crown point; b = point for the landslide with no word on where it lies; c = rounded worse than 0.01 degree but not worse than 1 arc minute (or a named summit/face from a gazetteer where the source is said to be there). Worse than that = left out. No point is moved after heights are opened.
Q7. Short: a publication or image study gives or maps the end, under O4. A list that gives the travelled length of each mapped landslide counts as "gives the end". If the case dammed a river, the source must say what became of the dam or of the river below, else "cannot tell".
Q8. Regional lists first; each list gets a reason why its cases are in it. Famous single events second, marked "single".
Q9. How the long flow began: direct / lake wave / dam break (within one day).
Q10. A long case graded C under O6 counts, and results are also shown without the grade C cases.

## Gate
10 long from 3 regions and 30 short from 3 regions, all with a path that reaches a river. Fewer: table only, no verdict.

## Scores
Q11. Catch = share of long cases called long. False = share of short cases called long. Gap = catch minus false. Intervals: 10,000 bootstrap draws of places, long and short places drawn separately, seed 1, 2.5 and 97.5 percentiles. Clopper-Pearson over cases is shown beside them.
Q12. Within regions: in each region with both kinds, every long-short pair is compared; win = long one in the narrower valley, tie = half. Regions are combined with weights nl*ns/(nl+ns+1). Interval: bootstrap of places inside each region (10,000 draws). 0.5 = no difference. "Same way" = above 0.5. "Other way with an interval that excludes no difference" = upper end below 0.5. A stratified permutation p-value (labels shuffled inside regions) is shown as a check, because a bootstrap is too narrow with one or two long cases per region.
Q13. Regions as in M5 of the first run, with new ones named before scoring: Japan; Norway; Philippines-Indonesia-New Guinea; Central America; Iceland; Greenland; other. British Columbia and the W USA stay one region; all Andes one region; all Alps one region.
Q14. Marks: exactly those of TASK.md on rule N. "At most 45 %" and "75 % or more" are read on the point values.
Q15. No mark: size classes 0.5-2, 2-20, over 20 million m3; only heights from before the event; without flows that began as lake or dam breaks; without grade C long cases; only source points of grade a; one case per place (first in time); river within 20 km.
Q16. Pooled table: first-run cases outside surveys plus new ones, and with surveys, marked as pooled. It contains the cases the lead came from.
Q17. Missing width: cannot be scored, listed. A path that reaches no river: not eligible, listed.
