"""Replace the hand-estimated times in notes/nisar.md with times taken from file metadata. Leaves sections 1, 2 and 2b untouched."""
import subprocess

p = "./notes/nisar.md"
s = open(p, encoding="utf8").read()
i1, i2, i3 = s.index("## 1. What existed"), s.index("## 2. Blind detection rule"), s.index("## 3. Results log")
now = subprocess.run(["date"], capture_output=True, text=True, shell=True, executable="C:/Program Files/Git/bin/bash.exe").stdout.strip() if False else ""
head = """# NISAR track: would a blind scan have flagged the slope?

**Correction to this log.** Until 19:02 CST on 23 Dec 2026 the clock times in this file were my estimates, not clock readings, and were
wrong by up to 45 minutes (entries said "18:36" to "19:42" while the file was last saved at 18:57:43). The only real clock reading then was
a `date` output of 18:32:20 at the freeze. All times below are now file modification times (CST) of the output named in brackets.

## 0. Order of events and what can be proved
| Step | Time (evidence) |
|---|---|
| Granule lists | 18:12:27 (`asf_all.csv`), 18:13:31 (`cmr.json`) |
| Rule drafted | time not recorded; after 18:25:47 (`lib.py` created, which holds the 5 km blanking) |
| Tuning, 5 km disc blanked (`tune.py`) | no output file; `terrain_048.npz` 18:31:04 and `terrain_098.npz` 18:31:33 were written during it |
| **Freeze: section 2b and `rule.py`** | **18:32:20** (`date` output; `rule.py` last changed 18:32:20) |
| Frozen copies | 18:32:28 (`data/nisar/rule_frozen_1832CST.md` and `.py.txt`) |
| **First look at the scar** (`run_rule.py`) | between 18:32:28 and 18:32:58; `flagged_clusters.csv` first written 18:32 (seen by the coordinator) |
| Same script rerun on all pairs | 19:00:58 (`flagged_clusters.csv` overwritten; rows for the first pairs unchanged in the printed output) |

- The 18:32 file was the real first run on unblanked data, not a tuning run. It came after the freeze by 8 to 38 seconds.
- Nothing in the rule changed later: `rule.py` and its frozen copy both have SHA-256 `ea1194ed...52bb5`; sections 2 and 2b match the frozen
  text (SHA-256 `970d0d9f...745ed`). `run_rule.py` was last changed at 18:32:26, before the first run.
- **What I cannot prove from files:** that no scar value was displayed before the freeze. That rests on the session transcript, where the only
  earlier outputs were shapes, finite-pixel shares and blanked statistics. The first CSV was overwritten, so its content survives only there.
- **Limits of "blind":** I knew the scar's position and the published "up to 30 cm" before writing the rule, and tuning used the same seven
  pairs that were later scored, with a 5 km disc blanked. It is blind to the scar's NISAR values, not to the event.

"""
log = """## 3. Results log (after the freeze)
- 18:32:58 at the latest (first run): track 048 sees none of the scar (layover). Track 098: usable share of the scar 5-18 %.
  The scar is flagged once, pair 14-26 Jul 2026 (published 13 Aug 13:52 UTC), rank 1 of 2, 0.12 km2, +6.2 cm/12 d, coherence 0.43,
  with the unwrap-risk label. Not flagged on 26 Jul-19 Aug (usable 13 %).
- 18:35:25 at the latest (`zoom_098_b.png`; `robust.py` ran just before): the flag survives T = 1.5-3 cm but is lost if the minimum area is
  raised from 0.10 to 0.15 km2 or the minimum coherence from 0.35 to 0.40. It is fragile.
- 18:41:56 (`patch_series.json`): own GSLC interferograms (60 m looks) show a coherent arc-shaped patch in the scar (0.083 km2,
  4920-5170 m, 14 % inside RGI): about +1 cm in each of three pairs from 8 Jun to 14 Jul, then -2.8 rad on 14-26 Jul (+6.7 or -5.4 cm).
- 18:45:31 (`speckle.json`): GSLC speckle offsets of that patch. **WITHDRAWN**: on this back-slope the 5 m grid aliases the range spectrum
  and can reverse a shift.
- Time not recorded, between 18:46:42 (`sign.py` written) and 18:48:21: positive phase = away from the radar = downslope flow on glaciers in
  18 of 18 pairs.
- 18:48:21 (`patch_history_consecutive.json`): patch within +-1.5 cm in Jan-Mar and Jun-mid Jul; step on 14-26 Jul (controls: sd 0.36 cm,
  95th percentile 0.71 cm). The 16-28 Mar pair also gives -2.7 rad, but at coherence 0.19 in the snow season, so it is not usable.
- 18:51:51 (`dualband.json`): two-band range change (1239 vs 1293.5 MHz, synthetic wavelength 5.5 m), patch mean, noise from controls:
  14-26 Jul -3.8 +- 4.8 cm; 26 Jul-19 Aug +54 +- 7 cm; overlapping pairs 14 Jul-19 Aug +57 +- 7 and 2 Jul-19 Aug +57 +- 14.
- 18:55:30 (`flagged_secondary.csv`): GOFF scar median range offset +64/+71/+59 cm (layers 1/2/3) on 26 Jul-19 Aug, against +7/+11/+13 cm on
  14-26 Jul and +7/0/+6 cm on 2-14 Jul. Offset detector D3 has the scar in a cluster ranked 3 of 113 (layer 2) and 16 of 64 (layer 1), but
  both are >= 76 % inside RGI, so the glacier mask removes them. D2 (coherence hole) never flags the scar.
- 18:56:58 (`goff_accel.json`): GOFF by material, cm per 12 days: outside RGI (rock) -17 to -8 on 2-14 Jul, -11 to +5 on 14-26 Jul, +25 to +28 on
  26 Jul-19 Aug; inside RGI (ice) +34 to +183 in every summer pair, no clear trend. Unexplained 10-15 cm bias on the rock part before mid July.
  The acceleration criterion is useless on GOFF clusters: 50 of 64, 83 of 113 and 69 of 113 pass it; scar rank 42 of 50 (layer 1), absent in 2, 3.
- 18:57:43 (this file's own save time; band-B data for it arrived at 18:58:43): two-band scan thresholds written. **POST HOC**, because the
  scar value was already known: 200 m windows; coherence >= 0.40, no layover/shadow; anomaly against the 500-1500 m ring; flag above max(20 cm,
  4 x scatter with the 5 km disc blanked); clusters >= 0.05 km2, slope >= 25 deg, same glacier label.
- 19:01:06 (`twoband_summary.json`): **that scan does not flag the scar.** Only 11 % of the scar is usable, too little for a 0.05 km2 cluster,
  although the scar median is +52 cm. On 26 Jul-19 Aug it raises 48 off-glacier clusters elsewhere at 20 cm and 4 at 50 cm.
"""
open(p, "w", encoding="utf8").write(head + s[i1:i2] + s[i2:i3] + log)
