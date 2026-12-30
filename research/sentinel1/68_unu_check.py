"""Could our Langtang phase support the speed-up of about 2 mm/month2 reported by the UNU brief (10.53328/INB26KAU001)? Uses scan.csv only.
Slope of the 12-day phase motion of the source rock against time, track 121 (the only descending track with a pass on 19 Aug), and its error from the scatter of moved outlines."""
import csv

import numpy as np

r = [x for x in csv.DictReader(open("./data/s1slc/scan.csv")) if x["kind"] == "phase" and x["track"] == "121"]
M = 365.25 / 12
for lab, pairs in (("last three pairs, 14 Jul to 19 Aug", 3), ("last four pairs, 2 Jul to 19 Aug", 4)):
    q = [x for x in r if x["year"] == "2026"][-pairs:]
    v = np.array([(float(x["rock_mean"]) - float(x["rock_ctrl_median"])) * 10 * M / 12 for x in q])  # mm per month
    s = np.array([float(x["rock_ctrl_sd"]) * 10 * M / 12 for x in q])
    t = np.arange(pairs) * 12 / M  # months
    w = (t - t.mean()) / ((t - t.mean()) ** 2).sum()
    # noise of one image enters two neighbouring pairs with opposite sign: per-image error = pair error / sqrt 2
    im = np.append(s, s[-1]) / np.sqrt(2)
    c = np.append(0, w) * -1 + np.append(w, 0)  # weight of image k: -w[k] as start of pair k, +w[k-1] as its end (sign irrelevant for the variance)
    print(lab, "| motion mm/month", v.round(1), "| scatter", s.round(1), "| speed-up %.1f mm/month2, error %.1f (independent pairs), %.1f (shared images)" % (w @ v, np.sqrt(((w * s) ** 2).sum()), np.sqrt(((c * im) ** 2).sum())))
