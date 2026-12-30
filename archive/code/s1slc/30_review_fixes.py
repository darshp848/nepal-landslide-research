"""Corrections after notes/codex_04_s1.md (written 23 Dec 2026, source already open, so this is a correction and not a new blind test).
1. Raw coherence of the source rock, last pair against the pair before, and the same for every matched control outline.
2. Adjusted coherence recomputed as registered: matched cells limited to elevation +-300 m, slope +-8 deg, aspect +-45 deg, same ice class, invalid
   cells left out, and the normal taken from the SAME WEEKS of the other years (closest pair by mid-date, at most 12 days off), not the whole summer.
3. Rank of the source among the controls in every pair of every year, old and corrected.
Writes coherence_corrected.csv."""
import csv
import datetime as dt

import numpy as np

import controls
import rule
from s1 import D

T = rule.terrain()
YEARS = (2018, 2024, 2025)
SHAPE = T["h"].shape
P = rule.PAR


def raw(p):
    z = np.load(D / "hyp" / f"{p}.npz")
    return np.where((z["n"] >= 8) & np.isfinite(z["coh"]) & (z["coh"] > 0), z["coh"], np.nan).astype("f8")


def limits(track):
    idx, nb = rule.matched(track)
    h, s, a = T["h"].ravel(), T["slope"].ravel(), T["asp"].ravel()
    ok = (np.abs(h[nb] - h[idx][:, None]) <= 300) & (np.abs(s[nb] - s[idx][:, None]) <= 8) & \
         (np.abs((a[nb] - a[idx][:, None] + 180) % 360 - 180) <= 45) & ((T["rgi"].ravel()[nb] >= .5) == (T["rgi"].ravel()[idx][:, None] >= .5))
    return idx, nb, ok


def mid(p):
    a, b = (dt.datetime.strptime(x, "%Y%m%d") for x in p.split("_")[1:])
    return (a + (b - a) / 2).timetuple().tm_yday


rows = []
for tr in (19, 121):
    have = {y: [p for p in rule.seq(tr, y) if (D / "hyp" / f"{p}.npz").exists()] for y in YEARS + (2026,)}
    idx, nb, ok = limits(tr)
    print(f"track {tr}: neighbours inside the stated limits, median {np.median(ok.sum(1)):.0f} of 200; cells with fewer than 20: {np.mean(ok.sum(1) < 20):.2f}")
    R = {p: raw(p) for v in have.values() for p in v}
    A = {}
    for p, c in R.items():
        f = c.ravel()
        q = np.where(ok, f[nb], np.nan)
        m = np.where(np.isfinite(q).sum(1) >= 20, np.nanmedian(q, axis=1), np.nan)
        o = np.full(f.shape, np.nan)
        o[idx] = f[idx] - m
        A[p] = o.reshape(SHAPE)
    # 1. raw loss
    for y, v in have.items():
        s = [controls.stat(R[p], tr, np.nanmean, "rock", min_cells=10) for p in v]
        for i in range(1, len(v)):
            d0, d = s[i - 1][0] - s[i][0], s[i - 1][1] - s[i][1]
            g = np.isfinite(d)
            if y == 2026 or d0 > .2:
                print(f"   raw {v[i]}: {s[i - 1][0]:.3f} -> {s[i][0]:.3f}, loss {d0:+.3f}; controls losing as much {np.sum(d[g] >= d0)} of {g.sum()}")
    # 2 and 3. adjusted, same weeks
    for y, v in have.items():
        prev = None
        for p in v:
            nm = []
            for z in YEARS:
                if z != y and have[z]:
                    c = min(have[z], key=lambda k: abs(mid(k) - mid(p)))
                    if abs(mid(c) - mid(p)) <= 12:
                        nm.append(A[c])
            r = dict(track=tr, year=y, pair=p, years_in_normal=len(nm))
            s, c = controls.stat(R[p], tr, np.nanmean, "rock", min_cells=10)
            g = np.isfinite(c)
            r.update(raw_source=round(float(s), 3), raw_control_median=round(float(np.median(c[g])), 3), raw_controls_lower=int((c[g] <= s).sum()), raw_n=int(g.sum()))
            if nm:
                d = A[p] - np.nanmean(nm, 0)
                s, c = controls.stat(d, tr, np.nanmean, "rock", min_cells=10)
                g = np.isfinite(c)
                sc = rule.scatter(np.where(T["dist"] > 5000, d, np.nan), T)
                cur = rule.clusters(np.minimum(d, 0), P["k2"] * sc)
                cl = sorted((k for k in rule.persist(cur, prev)), key=lambda k: -k["score"])
                prev = cur
                hit = [i for i, k in enumerate(cl) if k["src"] > 0]
                r.update(adj_source=round(float(s), 3), adj_control_median=round(float(np.median(c[g])), 3), adj_controls_lower=int((c[g] <= s).sum()), adj_n=int(g.sum()),
                         thr=round(P["k2"] * sc, 3), clusters=len(cl), alarms=sum(k["alarm"] for k in cl if not k["is_ice"]), src_cover=round(cl[hit[0]]["src"], 2) if hit else 0,
                         src_rank=hit[0] + 1 if hit else "", src_alarm=bool(hit and cl[hit[0]]["alarm"] and cl[hit[0]]["src"] >= .25))
            rows.append(r)
            print("  ", {k: w for k, w in r.items() if k not in ("track", "year")}, flush=True)
# 4. Sah's published null (10.31223/x5kz3g): mean coherence in a 500 m disc. Same grids, disc against rock and ice inside the outline, 2026.
from pyproj import Transformer  # noqa: E402

xy = Transformer.from_crs(4326, 32645, always_xy=True).transform(85.527, 28.288)
for nm, (x0, y0) in (("disc on 28.288 N 85.527 E", xy), ("disc on outline centre", rule.SRC)):
    disc = np.hypot(T["X"] - x0, T["Y"] - y0) <= 500
    src, ice = T["src"] >= .5, T["rgi"] >= .5
    for tr in (19, 121):
        vis = T[f"vis{tr}"] >= .5
        print(nm, f"T{tr}: visible {np.mean(vis[disc]):.2f}, ice share {np.mean(ice[disc]):.2f}, share inside outline {np.mean(src[disc]):.2f}")
        for p in rule.seq(tr, 2026):
            c = raw(p)
            m = [float(np.nanmean(c[q])) for q in (disc, disc & vis, src & vis & ~ice, src & vis & ice)]
            print("   ", p, "disc all %.3f, disc visible %.3f, outline rock %.3f, outline ice %.3f" % tuple(m))
k = list(max(rows, key=len))
with open(D / "coherence_corrected.csv", "w", newline="") as f:
    w = csv.DictWriter(f, k)
    w.writeheader()
    w.writerows(rows)
q = [r for r in rows if r["year"] != 2026 and "adj_n" in r]
print("comparison pairs where the source rock is lowest of all, corrected:", sum(r["adj_controls_lower"] == 0 for r in q), "of", len(q),
      "| raw:", sum(r["raw_controls_lower"] == 0 for r in rows if r["year"] != 2026), "of", sum(r["year"] != 2026 for r in rows))
old = [r for r in csv.DictReader(open(D / "scan.csv")) if r["kind"] == "coh" and r["year"] != "2026"]
print("same, registered run:", sum(abs(float(r["rock_p_low"]) - 1 / (int(r["rock_n"]) + 1)) < 2e-4 for r in old), "of", len(old))
