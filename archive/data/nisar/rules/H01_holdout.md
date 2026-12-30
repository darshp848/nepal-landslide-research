> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# H01. Holdout test of the frozen phase rule v2 on mountain windows away from Langtang

Written before any holdout product was opened. Two registrations: H01a (this file, `rule2.py`, `select_windows.py`) before the windows are drawn;
H01b (this file again, `win.py`, `holdout.py`) after a smoke test on the known Langtang scene and before the first holdout product is opened.
The smoke test may only repair crashes and geometry errors; it changes no threshold.

## Primary detector and alert
Phase rule v2, unchanged. **One alert = one v2 cluster in one pair with less than 50 % of its cells inside RGI 7.0.** Alerts carrying the
unwrap-risk label count as alerts (the Langtang flag carried it); the number without the label is given beside it.
An alert exists from the moment its product first appears in the public catalogue (CMR insert time of the earliest PR version of that pair).

## Second detector, reported separately
Offsets (GOFF): range-offset anomaly against the same ring in layers 2 and 3, both above max(20 cm per 12 days, 4 x that layer's off-glacier scatter)
with the same sign; clusters >= 0.10 km2, median slope >= 25 deg, less than 50 % in RGI. The 20 cm floor was chosen knowing the Langtang value,
so its Langtang result is not evidence. For the holdout windows it is fixed in advance.

## Secondary statistic taken from radio astronomy: opposite-sign control
Source: Serra, Jurek & Floer 2012, "Using negative detections to estimate source-finder reliability", doi 10.1071/AS11065 (read in full); the same
idea is the decoy search of proteomics, Elias & Gygi 2007, doi 10.1038/nmeth1019. Added 23 Dec 2026 after H01a and before any holdout product was
opened. It changes no alert, threshold or primary count.
- For each cluster, c = median range change per unit of downslope motion, c = -(downslope unit vector . ground-to-sensor unit vector), from the DEM and
  the product's look vectors. If |c| >= 0.2 the cluster is "downhill" when its sign equals the sign of c and "uphill" when it does not; else undecided.
- Slopes do not creep uphill, so uphill clusters count the false ones. If noise is as often uphill as downhill, false downhill = uphill, and the
  share of downhill alerts that are real motion is R = (P - N) / P (P downhill, N uphill), overall and by region.
- Noise that prefers one sign of range (wet snow, delay) breaks that assumption when most visible slopes face away from the radar. So the
  test is made on the 2 x 2 table of cluster sign against sign of c, stratified by window (Mantel-Haenszel odds ratio): 1 means no real motion seen.
- Reliability of one alert: R at its place in (log10 rate, log10 area), densities smoothed with a Gaussian of f x (0.10, 0.10) dex, f the smallest of
  1, 1.5, 2, 3, 4, 6 for which (P-N)/sqrt(P+N), averaged over the uphill clusters, is above -0.1 (the kernel choice in the paper). Alerts are ranked by it.
  Check: high-R alerts should persist in the next pair more often than low-R ones.
- I already know that the Langtang flag of 14-26 July has the downhill sign in the product, so for Langtang this label is not blind.

## Outcome and matching
An alert succeeds if a documented slope failure of at least 1 million m3 has its source within 1 km of the alert cluster and happens within
30 days after publication. Otherwise it is a false imminent-failure alarm, and still a valid watch-list entry if the motion is real.
Follow-up shorter than 30 days (published after 23 Nov 2026) is censored: counted for the alert rate, not for the success share.
Documented failures come from published sources only; undetected failures in remote windows are possible and this is a stated limit.
Alerts that touch (after growing by one cell) across pairs of the same window form one slope episode.

## Windows
Boxes (lon, lat): Himalaya 76-96 E 27-35 N; Karakoram 74-78 E 34.5-37 N; Pamir 70-76 E 37-40 N; Alps 6-14 E 45-47.7 N; south Alaska
155-136 W 58-63.5 N; Andes 78-65 W 36-8 S. Nothing within 100 km of the Langtang scar.
- Two glaciated windows per box: RGI 7.0 glaciers of 2-50 km2 with mean slope >= 20 deg, in random order (numpy default_rng(20261224)), first two that
  are at least 100 km apart and have enough data.
- One window per box with little ice: random points from the same generator; first one with at least 35 % of a 20 km box steeper than 25 deg (GLO-90),
  no RGI glacier within 25 km, and enough data. At most 400 draws, otherwise the box gets none and that is reported.
- Enough data: at least 8 pairs with reference date from 17 Jun 2026 on one track and frame, all public by 23 Dec 2026. The track and frame with the
  most pairs is used, lowest number on a tie; the first 12 pairs in time.
- The window is the 2 x 2 block of 512-cell HDF5 chunks (82 x 82 km) nearest the point.
- Event windows, chosen because something failed, kept out of the false-alarm rate: Chamar south face, 28.5336 N 84.9345 E, 10 Oct 2026 22:37:40 UTC;
  Kali Gandaki at Lete, about 28.6311 N 83.6122 E, 27 Sep 2026 (position uncertain); Wanlixi, Taiwan, 23.7886 N 121.2724 E, 21 Jun 2026, only if
  pairs before it exist. Visibility of each source is reported before its score. A failed slope counts as a miss only if at least 25 % of a 500 m disc on
  the source is usable in some pair before failure.

## Measures
- Alerts per 1,000 observable km2-months. Observable = usable by v2, slope >= 25 deg, outside RGI; months = pair length / 30.44 days.
- Interval, 95 %: cluster-robust variance of the ratio (alerts / exposure) on the log scale with a t distribution on (clusters - 1) degrees of
  freedom, clustered (i) by window, (ii) by region and (iii) both ways by region and calendar month. The widest one is quoted. (H01a said bootstrap;
  changed before any holdout product was opened, because this laptop runs no resampling jobs and the closed form needs none.)
- Episodes per window; share of alerts followed by failure with a one-sided 95 % limit when it is zero.
- By region, glaciated or not, 12- or 24-day pair. If a third of all alerts come from one window, the rate is also given without it.
No threshold may change after this point. Any repair for a crash or a format difference is logged with its reason and applied to every window.
Order of work: pilot on the first glaciated Karakoram window and the Chamar window for time and size, then the rest in the order of `windows.json`.
