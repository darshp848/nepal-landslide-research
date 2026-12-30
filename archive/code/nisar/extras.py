"""Unregistered extras on the finished holdout, written after its result was seen: window overlap, strength against the Langtang flag, sign of persistent alerts."""
import glob
import json
from collections import defaultdict

import numpy as np
from scipy import stats

W = "./data/nisar/holdout/h01d"  # six regions, Alaska rescored; without Alaska: no_alaska
M = [r for r in (json.load(open(f)) for f in sorted(glob.glob(f"{W}/res/*.json"))) if r["kind"] in ("ice", "dry")]
al = lambda r: [c for c in r["phase"]["clusters"] if not c["is_glacier"]]  # noqa: E731
ex = lambda r: r["phase"]["observable_km2"] * r["dt"] / 30.44 / 1000  # noqa: E731


def rate(rs, name):
    A, E = np.array([len(al(r)) for r in rs], float), np.array([ex(r) for r in rs])
    q = A.sum() / E.sum()
    g = defaultdict(float)
    for r, e in zip(rs, (A - q * E) / E.sum()):
        g[r["window"]] += e
    n = len(g)
    h = stats.t.ppf(0.975, n - 1) * np.sqrt(n / (n - 1) * sum(v * v for v in g.values())) / q
    print(f"{name}: {A.sum():.0f} alerts, {E.sum():.1f} thousand km2-months, {q:.1f} per 1,000 (by window {q * np.exp(-h):.1f}-{q * np.exp(h):.1f}, {n} windows)")
    return [q, q * np.exp(-h), q * np.exp(h)]


out = dict(all=rate(M, "all windows"), no_overlap=rate([r for r in M if r["window"] not in ("Andes_dry", "Alps_dry")], "without the two low-ice windows that overlap a glaciated one"))
score = lambda c: c["mean_cm12"] * np.sqrt(c["area_km2"])  # noqa: E731
ref = 6.24 * np.sqrt(18 * 0.0064)
A = [c for r in M for c in al(r)]
out["as_strong"] = sum(score(c) >= ref for c in A)
out["n"] = len(A)
out["persist_down"] = sum(bool(c.get("persist")) and c["sign"] * c["los_down"] >= 0.2 for c in A)
out["persist_up"] = sum(bool(c.get("persist")) and c["sign"] * c["los_down"] <= -0.2 for c in A)
print(f"ranking score at least that of the Langtang scar flag ({ref:.2f}): {out['as_strong']} of {len(A)} alerts; persistent alerts downhill {out['persist_down']}, uphill {out['persist_up']}")
json.dump(out, open(f"{W}/extras.json", "w"), indent=1, default=float)
