"""Can the catalogue support a ranking model? Leave-one-out logistic regression, tiny feature sets.
Label: catastrophic_failure (1) vs everything else (0). No network.
Run: python code/runlocal.py code/forecast/ml_baseline.py
"""
import json
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

D = "./data/forecast/"
recs = json.load(open(D + "catalogue.json", encoding="utf-8"))
rng = np.random.default_rng(1)
num = lambda r, k: float(r[k]) if isinstance(r.get(k), (int, float)) and r[k] > 0 else np.nan
y = np.array([r["label_failed"] for r in recs])
F = {
    "log10 peak velocity (mm/day)": np.log10([num(r, "peak_velocity_mm_day") for r in recs]),
    "log10 background velocity (mm/yr)": np.log10([num(r, "background_velocity_mm_yr") for r in recs]),
    "log10 volume (m3)": np.log10([num(r, "volume_m3") for r in recs]),
    "cryosphere (ice or permafrost)": np.array([1.0 if r.get("cryosphere") in ("permafrost", "glacier_ice", "both") else 0.0 for r in recs]),
}
print("records %d, failed %d, not failed %d" % (len(y), y.sum(), (1 - y).sum()))
sel = [r.get("precursor_observed") for r in recs]
print("selection: of %d failed, %d were only studied in retrospect; of %d non-failed, all are in the catalogue because they move"
      % (y.sum(), sum(1 for r in recs if r["label_failed"] and r.get("precursor_observed") == "yes_retrospective_only"), (1 - y).sum()))


def loo_auc(cols):
    X = np.column_stack([F[c] for c in cols])
    ok = np.isfinite(X).all(1)
    X, yy = X[ok], y[ok]
    if yy.sum() < 5 or (1 - yy).sum() < 5:
        return None
    X = (X - X.mean(0)) / X.std(0)
    p = np.zeros(len(yy))
    for i in range(len(yy)):
        m = np.arange(len(yy)) != i
        p[i] = LogisticRegression(C=1.0).fit(X[m], yy[m]).predict_proba(X[i:i + 1])[0, 1]
    auc = roc_auc_score(yy, p)
    bs = []
    for _ in range(2000):
        k = rng.integers(0, len(yy), len(yy))
        if 0 < yy[k].sum() < len(k):
            bs.append(roc_auc_score(yy[k], p[k]))
    coef = LogisticRegression(C=1.0).fit(X, yy).coef_[0]
    return len(yy), int(yy.sum()), auc, np.percentile(bs, 2.5), np.percentile(bs, 97.5), coef


for cols in (["log10 peak velocity (mm/day)"], ["log10 background velocity (mm/yr)"], ["log10 volume (m3)"],
             ["cryosphere (ice or permafrost)"],
             ["log10 peak velocity (mm/day)", "log10 background velocity (mm/yr)"],
             ["log10 volume (m3)", "cryosphere (ice or permafrost)"]):
    r = loo_auc(cols)
    if r is None:
        print("%-70s too few complete records" % " + ".join(cols))
    else:
        print("%-70s n=%d (failed %d)  LOO AUC %.2f [95%% %.2f, %.2f]  coef %s" % (
            " + ".join(cols), r[0], r[1], r[2], r[3], r[4], np.round(r[5], 2)))
