> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# R07. Is part of the scar's movement a viewing-geometry (baseline) error?

Asked for by the coordinator after R05: on slopes with a reading beyond 40 cm the next large reading had the opposite sign in 111 of 156 cases.
Model: false range change = b x perpendicular baseline, b = height error / (slant range x sine of incidence).

## Known when this was written
The target pair 26 Jul-19 Aug has a baseline of +45 m (R01, and a probe of its metadata at 23:45). R01 found no trend of the patch's phase with baseline. All R05 readings are known. The
baselines of the other pairs have not been listed or set against offsets.

## Data
Perpendicular baseline from the offset product's own metadata (one value per window and pair, window centre, height nearest 3000 m). No new images. Readings: R05's outline offsets as they are
(reading along the line of sight, downslope positive).

## A. Ordinary slopes (17 drawn windows)
Outlines measured in at least 8 pairs. For each: least squares, reading = a + b x baseline.
- Does it scale: share of outlines whose b differs from zero at the 1 % level (1 % expected by chance), for all outlines and for those with a reading beyond 40 cm.
- Share of large readings explained: b is fitted without the pair in question; the reading is explained if |reading - b x baseline| is at most half of |reading|. Downslope readings of 40 cm or
  more are the headline; both signs are also given. By region.
- Control: the same with the baselines moved by 1, 2, ... places along the outline's pairs (all shifts, no random numbers), because errors that belong to single dates also make signs alternate.
  Only the excess over this control counts as explained by baseline.
- b is also given as the height error it would need, to see whether it is physically possible.

## B. The scar
R05's outline reading in the 20 earlier pairs of track 098 (28 Nov 2025-26 Jul 2026), those that are measured. Least squares as above.
**What is left = target reading - b x target baseline.** Error = root of (target baseline x standard error of b) squared plus the residual scatter of the earlier pairs squared; 95 % interval with t.
The intercept is not subtracted (it would be steady motion or a constant error); it is reported. Also shown, not deciding: the median-of-pairwise-slopes fit, and the same fit for the two-band
patch on the pairs already processed (`dualband.json`), whose target value is +54 cm.
**Matched slopes:** the outlines of R03 (201, same positions, not turned), read in the same 21 pairs, fitted and corrected in the same way; rank of the scar by absolute corrected value among
those measured in the target pair and in at least 8 earlier ones.

## Marks, set by the coordinator, not to be changed
The movement **stands** if at least 30 cm remains and the scar still ranks in the top 1 % of matched slopes. It is **in doubt** if less than 15 cm remains. Between: said so.
**"Cannot be separated"**, and stop, if the baselines are too alike: that is, if the 95 % interval of b x target baseline alone (without residual scatter) is wide enough that what is left
could be both below 15 and above 30 cm.

## C. Two-band
Its two images are the same, so a height error times baseline enters it as a true path difference, exactly as in the offsets. Stated in advance: agreement of the two methods cannot rule this error
out. What can: the size of the baseline (height error needed), the dependence on baseline tested here, or another track.
