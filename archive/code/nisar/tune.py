"""Tune thresholds with everything within 5 km of the source blanked."""
import time

import numpy as np

import lib
import rule

PP = [p for p in lib.pairs(crid=("P05023",)) if p["d2"] <= "20260819"]
for p in PP:
    t = time.time()
    o = lib.load(p, blind=True)
    T = rule.terrain(p["track"], p["file"])
    far = ~o["near"]
    coh, K = o["coherenceMagnitude"], o["connectedComponents"]
    st = far & (T["slope"] >= 25)
    print(f"\n{p['track']} {p['d1']}-{p['d2']} dt {p['dt']}  iono std {np.nanstd(o['ionospherePhaseScreen'][far]):.2f} rad")
    print("  layover/shadow share, slopes>25: %.2f / %.2f ; rgi share %.2f" % ((T["lay"][st] >= .5).mean(), (T["sha"][st] >= .5).mean(), T["rgi"][far].mean()))
    vis = far & (T["lay"] < .5) & (T["sha"] < .5)
    for nm, q in (("rock", vis & ~T["rgi"] & (T["h"] > 4000)), ("low", vis & ~T["rgi"] & (T["h"] <= 4000)), ("glacier", vis & T["rgi"])):
        c = coh[q]
        print("  %-8s n=%6d finite %.2f coh p10/50/90 %s  K>0 %.2f  usable(C>.35) %.2f (C>.5) %.2f" % (
            nm, q.sum(), np.isfinite(o["unwrappedPhase"][q]).mean(), np.round(np.nanpercentile(c, [10, 50, 90]), 2), (K[q] > 0).mean(), (c >= .35).mean(), (c >= .5).mean()))
    for ut in (True, False):
        a, ok, r = rule.anomaly(o, T, use_tropo=ut)
        q = far & ok & ~T["rgi"]
        mad = 1.4826 * np.nanmedian(np.abs(a[q]))
        print("  tropo=%s robust scatter of anomaly off glacier %.2f cm/12d; residual %.2f; |a| p95 %.2f p99 %.2f" % (
            ut, mad, 1.4826 * np.nanmedian(np.abs(r[q] - np.nanmedian(r[q]))), *np.nanpercentile(np.abs(a[q]), [95, 99])))
    for thr in (1, 1.5, 2, 3, 4):
        c, _ = rule.clusters(a, T, thr)
        print("  T=%.1f: clusters %d, off glacier %d" % (thr, len(c), sum(not k["is_glacier"] for k in c)), end=";")
    print("  %.0f s" % (time.time() - t))
