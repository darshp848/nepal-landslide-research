"""Alert rates and matching for the holdout, by the measures fixed in H01_holdout.md. Closed-form cluster-robust intervals, no resampling."""
import csv
import glob
import json
from collections import defaultdict

import numpy as np
from scipy import ndimage as ndi
from scipy import stats

from win import W, save_json

FAIL = {"Event_Chamar": ("2026-10-10T22:37:40", 84.9345, 28.5336), "Event_Lete": ("2026-09-27T00:00:00", 83.6122, 28.6311), "Event_Wanlixi": ("2026-06-21T00:00:00", 121.2724, 23.7886)}
CENSOR = "2026-11-23"
R = [json.load(open(f)) for f in sorted(glob.glob(f"{W}/res/*.json"))]
R = [r for r in R if r["window"] != "Langtang"]


def interval(rows):
    """rows: (alerts, exposure, window, region, month). Rate per 1,000 km2-months, with the three cluster-robust 95 % intervals."""
    A, E = np.array([r[0] for r in rows], float), np.array([r[1] for r in rows], float)
    if E.sum() == 0:
        return None
    rate = A.sum() / E.sum()
    e = (A - rate * E) / E.sum()

    def var(keys):
        g = defaultdict(float)
        for k, v in zip(keys, e):
            g[k] += v
        n = len(g)
        return (n / (n - 1) * sum(v * v for v in g.values()) if n > 1 else np.nan), n

    win, reg, mon = [r[2] for r in rows], [r[3] for r in rows], [r[4] for r in rows]
    vw, nw = var(win)
    vr, nr = var(reg)
    vm, nm = var(mon)
    vb, _ = var(list(zip(reg, mon)))
    out = dict(alerts=int(A.sum()), exposure=E.sum() / 1000, rate=rate * 1000)
    for nm_, v, n in (("window", vw, nw), ("region", vr, nr), ("region_month", max(vr + vm - vb, vr, vm) if nr > 1 and nm > 1 else np.nan, min(nr, nm))):
        if np.isfinite(v) and rate > 0:
            h = stats.t.ppf(0.975, n - 1) * np.sqrt(v) / rate
            out[nm_] = [rate * 1000 * np.exp(-h), rate * 1000 * np.exp(h), n]
    return out


def episodes(rs, key):
    """Alert clusters of one window that touch, after growing by one cell, across any pairs."""
    rs = [r for r in rs if (r.get(key) or {}).get("clusters") is not None]
    if not rs:
        return 0
    tot, ids = np.zeros(rs[0]["shape"], bool), 0
    for r in rs:
        if r["shape"] != rs[0]["shape"] or r["x0"] != rs[0]["x0"]:
            continue
        lab = np.load(f"{W}/res/{r['window']}_{r['d1']}_{r['d2']}.npz")[key]
        ids = [c["id"] for c in r[key]["clusters"] if not c["is_glacier"]]
        tot |= ndi.binary_dilation(np.isin(lab, ids), np.ones((3, 3)))
    return int(ndi.label(tot, np.ones((3, 3)))[1])


def table(name, sel, key, pred=lambda c: True):
    rows = [(sum(not c["is_glacier"] and pred(c) for c in r[key]["clusters"]), r[key]["observable_km2"] * r["dt"] / 30.44, r["window"], r["region"], r["d2"][:6]) for r in sel if r.get(key)]
    q = interval(rows) if rows else None
    if q:
        print(f"{name:42s} pairs {len(rows):3d} windows {len({r[2] for r in rows}):2d} alerts {q['alerts']:4d} exposure {q['exposure']:7.1f} thousand km2-months | rate {q['rate']:6.2f} per 1,000 | "
              + " ".join(f"{k} {q[k][0]:.2f}-{q[k][1]:.2f}" for k in ("window", "region", "region_month") if k in q))
    return q


main = [r for r in R if r["kind"] != "event"]
res = {}
for key in ("phase", "offset"):
    print("==", key)
    res[key] = {"all": table("all holdout windows", main, key)}
    if key == "phase":
        res[key]["no_unwrap_risk"] = table("  without unwrap-risk alerts", main, key, lambda c: not c["unwrap_risk"])
        res[key]["persistent"] = table("  persistent only", main, key, lambda c: bool(c.get("persist")))
    for g in sorted({r["region"] for r in main}):
        res[key][g] = table("  " + g, [r for r in main if r["region"] == g], key)
    for g in ("ice", "dry"):
        res[key][g] = table("  windows: " + g, [r for r in main if r["kind"] == g], key)
    for lo, hi, nm in ((0, 13, "12-day pairs"), (13, 25, "24-day pairs"), (25, 999, "longer pairs")):
        res[key][nm] = table("  " + nm, [r for r in main if lo < r["dt"] <= hi], key)
    n = defaultdict(int)
    for r in main:
        n[r["window"]] += sum(not c["is_glacier"] for c in (r.get(key) or {}).get("clusters", []))
    if n and sum(n.values()):
        top = max(n, key=n.get)
        if n[top] > sum(n.values()) / 3:
            res[key]["without_top"] = table(f"  without {top}", [r for r in main if r["window"] != top], key)
    ep = {w: episodes([r for r in main if r["window"] == w], key) for w in sorted(n)}
    res[key]["episodes"] = ep
    print("   alerts per window", dict(n), "\n   episodes per window", ep, "total", sum(ep.values()))
    al = [(r["pub"] if key == "phase" else r["goff_pub"], c) for r in main for c in (r.get(key) or {}).get("clusters", []) if not c["is_glacier"]]
    full = [a for a in al if a[0][:10] <= CENSOR]
    ub = 1 - 0.05 ** (1 / len(full)) if full else np.nan
    print(f"   alerts with a full 30 days of follow-up {len(full)}, censored {len(al) - len(full)}; documented failures matched 0 -> share followed by failure 0, one-sided 95 % limit {100 * ub:.2f} % "
          f"if alerts were independent; {100 * (1 - 0.05 ** (1 / max(sum(ep.values()), 1))):.1f} % counting episodes")
    res[key]["followup"] = dict(full=len(full), censored=len(al) - len(full), limit=ub)


def osc(key):
    """Opposite-sign control (Serra et al. 2012): counts, Mantel-Haenszel odds ratio by window, and a reliability for each alert."""
    al = [(r, c) for r in main for c in (r.get(key) or {}).get("clusters", []) if not c["is_glacier"] and abs(c["los_down"]) >= 0.2]
    P = [(r, c) for r, c in al if c["sign"] * c["los_down"] > 0]
    N = [(r, c) for r, c in al if c["sign"] * c["los_down"] < 0]
    if not P or not N:
        print("   opposite-sign control: downhill", len(P), "uphill", len(N))
        return dict(P=len(P), N=len(N))
    num = den = v1 = v2 = v3 = 0.0
    for w in {r["window"] for r, _ in al}:
        t = np.zeros((2, 2))
        for r, c in al:
            if r["window"] == w:
                t[int(c["sign"] < 0), int(c["los_down"] < 0)] += 1
        n = t.sum()
        a, b, c_, d = t.ravel()
        num, den = num + a * d / n, den + b * c_ / n
        p, q = (a + d) / n, (b + c_) / n
        v1, v2, v3 = v1 + p * a * d / n, v2 + (p * b * c_ + q * a * d) / n, v3 + q * b * c_ / n
    orr = num / den if den else np.inf
    se = np.sqrt(v1 / 2 / num ** 2 + v2 / 2 / num / den + v3 / 2 / den ** 2) if num and den else np.nan  # Robins-Breslow-Greenland
    XP, XN = (np.array([[np.log10(c["mean_cm12"]), np.log10(c["area_km2"])] for _, c in q]) for q in (P, N))

    def dens(at, X, s):
        return np.exp(-0.5 * (((at[:, None] - X[None]) / s) ** 2).sum(-1)).sum(1)

    for k in (1, 1.5, 2, 3, 4, 6):
        s = 0.10 * k
        p, n = dens(XN, XP, s), dens(XN, XN, s)
        if ((p - n) / np.sqrt(p + n)).mean() > -0.1:
            break
    p, n = dens(XP, XP, s), dens(XP, XN, s)
    rel = np.clip((p - n) / p, 0, 1)
    for (_, c), v in zip(P, rel):
        c["reliability"] = float(v)
    per = [(v, bool(c["persist"])) for (_, c), v in zip(P, rel) if c.get("persist") is not None]
    hi, lo = [q for v, q in per if v >= 0.8], [q for v, q in per if v < 0.8]
    o = dict(P=len(P), N=len(N), R=(len(P) - len(N)) / len(P), mh_or=orr, mh_ci=[orr * np.exp(-1.96 * se), orr * np.exp(1.96 * se)], kernel=k, n_R80=int((rel >= 0.8).sum()),
             n_R95=int((rel >= 0.95).sum()), persist_hi=[sum(hi), len(hi)], persist_lo=[sum(lo), len(lo)])
    print(f"   opposite-sign control ({key}): downhill {len(P)}, uphill {len(N)}, share of downhill alerts that is real motion {o['R']:.2f}; Mantel-Haenszel odds ratio {orr:.2f} "
          f"({o['mh_ci'][0]:.2f}-{o['mh_ci'][1]:.2f}); kernel x{k}; reliability >= 0.8: {o['n_R80']}, >= 0.95: {o['n_R95']}; persistent among R >= 0.8 {sum(hi)}/{len(hi)}, below {sum(lo)}/{len(lo)}")
    for g in sorted({r["region"] for r, _ in al}):
        print(f"      {g:10s} downhill {sum(r['region'] == g for r, _ in P)} uphill {sum(r['region'] == g for r, _ in N)}")
    return o


for key in ("phase", "offset"):
    res[key]["opposite_sign"] = osc(key)
print("== events")
for r in sorted((r for r in R if r["kind"] == "event"), key=lambda r: (r["window"], r["d2"])):
    s = r["source"]
    print(f"{r['window']} {r['d1']}-{r['d2']} pub {r['pub'][:16]} usable {s['usable']:.2f} (1 km {s['usable_1km']:.2f}) layover {s['layover']:.2f} shadow {s['shadow']:.2f} coh {s['coh']:.2f} rgi {s['rgi']:.2f} | "
          f"phase {s['phase_cm12']} cm/12 d, hits {s['phase_hits_1km']} | offset {s['offset_cm12']}, hits {s['offset_hits_1km']} | window alerts {sum(not c['is_glacier'] for c in r['phase']['clusters'])}")
save_json(f"{W}/rates.json", res)
with open(f"{W}/holdout_clusters.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow("window region kind track d1 d2 published detector lon lat area_km2 cm_per_12d slope elev glacier_frac alert unwrap_risk persist los_down reliability".split())
    for r in R:
        for key in ("phase", "offset"):
            for c in (r.get(key) or {}).get("clusters", []):
                w.writerow([r["window"], r["region"], r["kind"], r["track"] + r["dirn"], r["d1"], r["d2"], r["pub"] if key == "phase" else r["goff_pub"], key, c["lon"], c["lat"], round(c["area_km2"], 3),
                            round(c["sign"] * c["mean_cm12"], 2), round(c["slope"], 1), round(c["elev"]), round(c["glacier_frac"], 2), not c["is_glacier"], c.get("unwrap_risk"), c.get("persist"),
                            round(c["los_down"], 2), round(c["reliability"], 2) if "reliability" in c else ""])
