"""Fit v(tau) = v_b + C * tau^-p to each digitised series (tau = time before failure, days).
Voight: dv/dt = A v^alpha  ->  v ~ tau^(-1/(alpha-1)), so alpha = 1 + 1/p.  T* = (C/v_b)^(1/p) is the time before
failure at which the accelerating term equals the background rate ("acceleration timescale").
Also computes, the same way for failed and non-failed series, the alarm statistic
S_w(t) = (mean velocity over the trailing w days) / (background velocity), for w = 1 and 12 days.
Failed: S_w at 1, 3, 7, 14 d before failure. Non-failed episodes: max S_w over the record.
Single curve fits only; no network. Run: python code/runlocal.py code/forecast/fit_voight.py
"""
import json
import csv
import numpy as np
from scipy.optimize import least_squares

D = "./data/forecast/"
rng = np.random.default_rng(20261223)
LEADS = [1, 3, 7, 14]
WINS = [1, 12]


def load(sid):
    t, v, kind = [], [], None
    with open(D + "series/%s.csv" % sid) as f:
        for row in csv.DictReader(f):
            t.append(float(row["t_days"])); v.append(float(row["value"])); kind = row["kind"]
    t, v = np.array(t), np.array(v)
    o = np.argsort(t, kind="stable")
    t, v = t[o], v[o]
    keep = np.concatenate([[True], np.diff(t) > 0])
    t, v = t[keep], v[keep]
    if kind == "velocity":  # integrate to displacement (mm), trapezoid
        d = np.concatenate([[0], np.cumsum(0.5 * (v[1:] + v[:-1]) * np.diff(t))])
    else:
        d = v
    return t, d, kind


def disp(t, d, x):
    return np.interp(x, t, d)


def model(par, tau):
    lvb, lc, p = par
    return np.log(np.exp(lvb) + np.exp(lc) * tau ** (-p))


def fit(tau, v):
    best = None
    for p0 in (0.5, 1.0, 2.0):
        x0 = [np.log(np.percentile(v, 20)), np.log(v[np.argmin(tau)] * tau.min() ** p0), p0]
        try:
            r = least_squares(lambda q: model(q, tau) - np.log(v), x0,
                              bounds=([-30, -30, 0.1], [30, 40, 6.0]))
        except Exception:
            continue
        if best is None or r.cost < best.cost:
            best = r
    return best


def binned(t, d, tau_min, tau_max, ratio=1.4):
    edges = [tau_min]
    while edges[-1] * ratio < tau_max:
        edges.append(edges[-1] * ratio)
    edges = np.array(edges)
    dd = disp(t, d, -edges)
    v = (dd[:-1] - dd[1:]) / (edges[1:] - edges[:-1])
    tc = np.sqrt(edges[:-1] * edges[1:])
    ok = v > 0
    return tc[ok], v[ok]


def trailing(t, d, w, at):
    return (disp(t, d, at) - disp(t, d, at - w)) / w


idx = json.load(open(D + "series/index.json", encoding="utf-8"))
rows = []
curves = {}
for e in idx:
    sid = e["id"]
    t, d, kind = load(sid)
    dt_end = np.median(np.diff(t[-min(20, len(t)):]))
    dt_med = np.median(np.diff(t))
    span = t[-1] - t[0]
    out = {"id": sid, "slope": e["slope"], "failed": int(bool(e["failed"])), "n": len(t), "kind": kind,
           "method": e["method"], "span_d": round(span, 1), "dt_med_d": round(float(dt_med), 4)}
    # background: median of w-day trailing velocity over the first third of the record
    t_bg = np.linspace(t[0] + 12, t[0] + max(span / 3, 13), 60)
    for w in WINS:
        if w < dt_med * 0.99 and w < dt_end * 0.99:
            out["S%d_bg" % w] = ""
            continue
        bgv = np.median(trailing(t, d, max(w, 1), t_bg))
        if bgv > 0.02:  # below 0.02 mm/day the "background" is sensor noise and a ratio is meaningless
            out["bg%d_mm_d" % w] = bgv
    bg = np.median(trailing(t, d, 12, t_bg))
    out["bg_mm_d"] = float(bg)
    if e["failed"]:
        t_last = -t[-1]
        tau_min = max(t_last, 2 * dt_end, 0.02)
        tau_max = -t[0]
        tc, v = binned(t, d, tau_min, tau_max)
        if len(tc) >= 5:
            r = fit(tc, v)
            ps, Ts, vbs = [], [], []
            for _ in range(300):
                k = rng.integers(0, len(tc), len(tc))
                if len(np.unique(k)) < 4:
                    continue
                rb = fit(tc[k], v[k])
                if rb is not None:
                    ps.append(rb.x[2]); vbs.append(np.exp(rb.x[0]))
                    Ts.append(np.exp((rb.x[1] - rb.x[0]) / rb.x[2]))
            p = r.x[2]
            out.update(p=p, p_lo=np.percentile(ps, 16), p_hi=np.percentile(ps, 84), alpha=1 + 1 / p,
                       alpha_lo=1 + 1 / np.percentile(ps, 84), alpha_hi=1 + 1 / np.percentile(ps, 16),
                       vb_fit_mm_d=np.exp(r.x[0]), Tstar_d=np.exp((r.x[1] - r.x[0]) / p),
                       Tstar_lo=np.percentile(Ts, 16), Tstar_hi=np.percentile(Ts, 84),
                       rms_log=np.sqrt(2 * r.cost / len(tc)), nbins=len(tc), tau_min_d=tau_min,
                       Tstar_resolved=int(np.exp(r.x[0]) > 0.3 * v.min()))
            # pure power law on the last stretch (tau < Tstar/3), tf fixed
            sel = tc < max(out["Tstar_d"] / 3, tc[min(4, len(tc) - 1)])
            if sel.sum() >= 4:
                a = np.polyfit(np.log(tc[sel]), np.log(v[sel]), 1)
                out["p_tail"] = -a[0]; out["alpha_tail"] = 1 - 1 / a[0] if a[0] < 0 else ""
            curves[sid] = (tc.tolist(), v.tolist(), r.x.tolist())
        for w in WINS:
            for L in LEADS:
                if w >= dt_end * 0.99 and (L >= t_last) and ("bg%d_mm_d" % w) in out:
                    out["S%d_L%d" % (w, L)] = trailing(t, d, w, -L) / out["bg%d_mm_d" % w]
                if w == 12 and L >= t_last and w >= dt_end * 0.99:
                    out["V12_L%d_mm_d" % L] = trailing(t, d, 12, -L)
    else:
        wn = max(12.0, 1.5 * float(dt_med))          # native window for sparsely sampled records
        tb = np.linspace(t[0] + wn, t[0] + max(span / 3, wn + 1), 60)
        bgn = np.median(trailing(t, d, wn, tb))
        g = np.arange(t[0] + wn, t[-1], wn / 4)
        vn = trailing(t, d, wn, g)
        out["w_native_d"] = wn
        out["Vnat_max_mm_d"] = float(vn.max())
        if bgn > 0.02:
            out["Snat_max"] = float(vn.max() / bgn)
            out["bgnat_mm_d"] = float(bgn)
        for w in WINS:
            if ("bg%d_mm_d" % w) in out and w >= dt_med * 0.99:
                g = np.arange(t[0] + w, t[-1], max(w / 4, dt_med))
                s = trailing(t, d, w, g) / out["bg%d_mm_d" % w]
                out["S%d_max" % w] = float(np.nanmax(s))
                out["S%d_max_t" % w] = float(g[np.nanargmax(s)])
    rows.append(out)

keys = []
for r in rows:
    for k in r:
        if k not in keys:
            keys.append(k)
with open(D + "fits.csv", "w", newline="") as f:
    w = csv.DictWriter(f, keys)
    w.writeheader()
    for r in rows:
        w.writerow({k: (("%.4g" % v) if isinstance(v, float) else v) for k, v in r.items()})
json.dump(curves, open(D + "fit_curves.json", "w"))

fmt = lambda r, k: ("%.3g" % r[k]) if isinstance(r.get(k), (float, np.floating)) else "-"
print("FAILED series")
print("%-36s %5s %14s %6s %8s %8s | S1@1,3,7,14 | S12@1,3,7,14" % ("id", "p", "alpha[16-84]", "a_tail", "T*_d", "vb"))
for r in rows:
    if r["failed"]:
        print("%-36s %5s %5s[%s,%s] %6s %8s %8s | %s | %s" % (
            r["id"][:36], fmt(r, "p"), fmt(r, "alpha"), fmt(r, "alpha_lo"), fmt(r, "alpha_hi"), fmt(r, "alpha_tail"),
            fmt(r, "Tstar_d"), fmt(r, "vb_fit_mm_d"),
            ",".join(fmt(r, "S1_L%d" % L) for L in LEADS), ",".join(fmt(r, "S12_L%d" % L) for L in LEADS)))
print("NON-FAILED series")
for r in rows:
    if not r["failed"]:
        print("%-44s bg=%8s S1max=%7s S12max=%7s | native w=%s d: Vmax=%s mm/d Smax=%s span=%s" % (
            r["id"][:44], fmt(r, "bg_mm_d"), fmt(r, "S1_max"), fmt(r, "S12_max"), fmt(r, "w_native_d"),
            fmt(r, "Vnat_max_mm_d"), fmt(r, "Snat_max"), r["span_d"]))
print("FAILED: absolute 12-day velocity (mm/day) at 1, 3, 7, 14 d before failure; T* resolved flag")
for r in rows:
    if r["failed"]:
        print("%-36s %s | resolved=%s" % (r["id"][:36], ",".join(fmt(r, "V12_L%d_mm_d" % L) for L in LEADS), r.get("Tstar_resolved", "-")))
