"""R05 analysis, by data/nisar/rules/R05_watched_slope.md. Reads the saved readings only; closed-form cluster-robust intervals."""
import glob
import json
from collections import Counter, defaultdict

import numpy as np
from scipy import stats

W = "./data/nisar/holdout"
O = f"{W}/watch"
load = lambda d: [json.load(open(f)) for f in sorted(glob.glob(f"{O}/{d}/*.json"))]  # noqa: E731
G, B = load("goff"), load("two")
OUT = {f.split("outlines_")[1][:-5]: json.load(open(f)) for f in glob.glob(f"{O}/outlines_*.json")}
main = [g for g in G if g["kind"] != "event"]
res = dict(windows=len({g["window"] for g in main}), pairs=len(main), regions=sorted({g["region"] for g in main}))


def share(rows, name, pr=True):
    """rows: (down count, up count, measured, window, region, month). Share down and up in percent, widest cluster-robust 95 % interval for down and for down minus up."""
    a = np.array([r[:3] for r in rows], float)
    D, U, M = a.T
    if M.sum() == 0:
        return None
    d, u = D.sum() / M.sum(), U.sum() / M.sum()

    def half(e):
        best = 0.0
        v = {}
        for nm, keys in (("w", [r[3] for r in rows]), ("r", [r[4] for r in rows]), ("m", [r[5] for r in rows]), ("rm", [(r[4], r[5]) for r in rows])):
            g = defaultdict(float)
            for k, x in zip(keys, e):
                g[k] += x
            n = len(g)
            v[nm] = (n / (n - 1) * sum(x * x for x in g.values()) if n > 1 else 0.0, n)
        for var, n in (v["w"], v["r"], (max(v["r"][0] + v["m"][0] - v["rm"][0], v["r"][0], v["m"][0]), min(v["r"][1], v["m"][1]))):
            if n > 1:
                best = max(best, stats.t.ppf(0.975, n - 1) * np.sqrt(var))
        return best

    hd = half((D - d * M) / M.sum())
    hx = half(((D - U) - (d - u) * M) / M.sum())
    q = dict(down=int(D.sum()), up=int(U.sum()), measured=int(M.sum()), down_pct=100 * d, up_pct=100 * u, diff_pct=100 * (d - u), diff_ci=[100 * (d - u - hx), 100 * (d - u + hx)])
    q["down_ci"] = [100 * d * np.exp(-hd / d), 100 * d * np.exp(hd / d)] if d > 0 else [0.0, 100 * 3 / len({(r[3]) for r in rows}) / 100]
    if d == 0:
        q["down_ci"] = [0.0, 300.0 / max(1, sum(len(OUT[w]["outlines"]) for w in {r[3] for r in rows}))]
    if pr:
        print(f"  {name:36s} measured {q['measured']:6d} | down {q['down']:4d} = {q['down_pct']:.2f} % ({q['down_ci'][0]:.2f}-{q['down_ci'][1]:.2f}) | up {q['up']:4d} = {q['up_pct']:.2f} % | down minus up {q['diff_pct']:+.2f} ({q['diff_ci'][0]:+.2f} to {q['diff_ci'][1]:+.2f})")
    return q


def rows(gs, t, val=lambda g: [q.get("down") for q in g["rows"] or []]):
    out = []
    for g in gs:
        v = np.array([x for x in val(g) if x is not None], float)
        out.append(((v >= t).sum(), (v <= -t).sum(), len(v), g["window"], g["region"], g["d2"][:6]))
    return out


print(f"MAIN MEASURE (offsets): {res['windows']} windows, {len(res['regions'])} regions, {res['pairs']} pairs, {sum(len(OUT[w]['outlines']) for w in {g['window'] for g in main})} outlines "
      f"{ {w: len(OUT[w]['outlines']) for w in sorted({g['window'] for g in main})} }")
for t in (40, 20):
    print(f" reading of {t} cm or more")
    res[f"main{t}"] = share(rows(main, t), "all")
    for nm, f in [(r, (lambda g, r=r: g["region"] == r)) for r in res["regions"]] + [("12-day pairs", lambda g: g["dt"] == 12), ("24-day pairs", lambda g: g["dt"] == 24), ("ice windows", lambda g: g["kind"] == "ice"), ("low-ice windows", lambda g: g["kind"] == "dry"),
                                                                                    ("images to September", lambda g: g["d2"] < "20261001"), ("second image October on", lambda g: g["d2"] >= "20261001")]:
        s = [g for g in main if f(g)]
        if s:
            res[f"main{t} {nm}"] = share(rows(s, t), nm)
tot = sum(len(OUT[g["window"]]["outlines"]) for g in main)
why = Counter()
for g in main:
    if g["rows"] is None:
        why["no product"] += len(OUT[g["window"]]["outlines"])
    else:
        why.update(q["why"] or "measured" for q in g["rows"])
res["not_measured"] = {k: 100 * v / tot for k, v in why.items()}
print(f" could not be measured: {100 - res['not_measured']['measured']:.1f} % of {tot} slope-pairs; reasons in % {({k: round(v, 1) for k, v in res['not_measured'].items()})}")
nev = [[all("down" not in (g["rows"] or [{}] * 999)[i] for g in main if g["window"] == w) for i in range(len(OUT[w]["outlines"]))] for w in {g["window"] for g in main}]
res["never_pct"] = 100 * sum(map(sum, nev)) / sum(map(len, nev))
v = np.array([q["down"] for g in main for q in g["rows"] or [] if "down" in q])
res["spread"] = dict(sd=float(1.4826 * np.median(np.abs(v - np.median(v)))), p99=float(np.percentile(np.abs(v), 99)), ge54=float(100 * (v >= 54).mean()), le54=float(100 * (v <= -54).mean()), ge60=float(100 * (v >= 60.1).mean()))
print(f" never measurable in any pair: {res['never_pct']:.1f} % of outlines; robust sd of readings {res['spread']['sd']:.1f} cm, 99 % within +-{res['spread']['p99']:.0f} cm; at least as far down as the scar's own offset reading (60 cm): {res['spread']['ge60']:.2f} %")
yes = Counter((g["window"], i) for g in main for i, q in enumerate(g["rows"] or []) if q.get("down", 0) >= 40)
res["yes_outlines"], res["yes_repeat"] = len(yes), sum(n > 1 for n in yes.values())
print(f" the 40 cm yes readings come from {len(yes)} outlines, {res['yes_repeat']} of them more than once")

print("SECOND MEASURE (two-band), three pairs and one quarter per window")
mb = [b for b in B if b["kind"] != "event"]
gk = {(g["window"], g["d1"], g["d2"]): g for g in main}


def joint(b):
    """(offset reading, two-band reading), both with the downslope sign, for outlines measured by both; and two-band alone."""
    g = gk.get((b["window"], b["d1"], b["d2"]))
    two, both = [], []
    for i, q in b["rows"].items():
        r = g["rows"][int(i)] if g and g["rows"] else {}
        if q["v"] is None or r.get("c") is None or abs(r["c"]) < 0.2:
            continue
        s = float(np.sign(r["c"]) * q["v"])
        two.append(s)
        if "down" in r:
            both.append((r["down"], s))
    return two, both


J = {(b["window"], b["d1"], b["d2"]): joint(b) for b in mb}
tb = sum(len(b["rows"]) for b in mb)
print(f"  {len(mb)} pairs, {len({b['window'] for b in mb})} windows, {tb} slope-pairs, measured {sum(len(j[0]) for j in J.values())}, by both {sum(len(j[1]) for j in J.values())}")
for t in (40, 20):
    res[f"two{t}"] = share(rows(mb, t, lambda b: J[b["window"], b["d1"], b["d2"]][0]), f"two-band alone, {t} cm")
    res[f"same{t}"] = share(rows(mb, t, lambda b: [x for x, _ in J[b["window"], b["d1"], b["d2"]][1]]), f"offsets on the same slope-pairs, {t} cm")
    res[f"agree{t}"] = share(rows(mb, t, lambda b: [x if abs(x - s) <= 20 else 0.0 for x, s in J[b["window"], b["d1"], b["d2"]][1]]), f"offsets {t} cm and two-band within 20")
a = np.array([q for j in J.values() for q in j[1]])
if len(a):
    res["both_diff_sd"] = float(1.4826 * np.median(np.abs(a[:, 0] - a[:, 1] - np.median(a[:, 0] - a[:, 1]))))
    print(f"  robust sd of offsets minus two-band: {res['both_diff_sd']:.1f} cm")

print("TWO PAIRS IN A ROW (offsets)")
seq = []
for g in main:
    for n in main:
        if n["window"] == g["window"] and n["d1"] == g["d2"] and g["rows"] and n["rows"]:
            seq.append(dict(window=g["window"], region=g["region"], d2=n["d2"], v=[(a["down"], b["down"]) for a, b in zip(g["rows"], n["rows"]) if "down" in a and "down" in b]))
for t in (40, 20):
    res[f"row{t}"] = share(rows(seq, t, lambda g: [min(p, key=abs) if p[0] * p[1] > 0 else 0.0 for p in g["v"]]), f"both pairs {t} cm, same sign")

m = res["main40"]
res["verdict"] = "useful for checking a watched slope" if m["down_pct"] <= 1 else ("not useful" if m["down_pct"] > 5 else "between the marks")
res["noise"] = bool(m["diff_ci"][0] <= 0)
print(f"MARK: {m['down_pct']:.2f} % of measured ordinary slope-pairs read 40 cm or more downslope -> {res['verdict']}; uphill as common as downhill: {'yes, so these readings are noise' if res['noise'] else 'no'}")

print("SLOPES THAT FAILED (the scar's outline at the published point)")
for g in G:
    if g["kind"] == "event":
        s = g.get("source") or {}
        n = np.array([q["down"] for q in g["rows"] or [] if "down" in q])
        b = [x for x in B if (x["window"], x["d1"], x["d2"]) == (g["window"], g["d1"], g["d2"])]
        tw = b[0]["source"] if b else None
        tw = f"{np.sign(s['c']) * tw['v']:+.0f}" if tw and tw["v"] is not None and s.get("c") else (tw["why"] if tw else "-")
        res.setdefault("events", []).append(dict(window=g["window"], d1=g["d1"], d2=g["d2"], pub=g["pub"], down=s.get("down"), share=s.get("share"), why=s.get("why"), c=s.get("c"), two=tw, n=len(n), ge20=int((n >= 20).sum()), ge40=int((n >= 40).sum())))
        print(f"  {g['window']:20s} {g['d1']}-{g['d2']} public {(g['pub'] or '-')[:16]} usable {s.get('share', 0):.2f} " + (f"downslope {s['down']:+6.1f} cm" if "down" in s else f"not measured ({s.get('why')})") + f" | two-band {tw} | neighbours {len(n)}, 20 cm down {(n >= 20).sum()} up {(n <= -20).sum()}")

print("DELAY from the second image to the public offset product, hours")
h = []
for g in G:
    if g["pub"]:
        t = g["t2"]
        a = np.datetime64(f"{t[:4]}-{t[4:6]}-{t[6:8]}T{t[9:11]}:{t[11:13]}:{t[13:15]}")
        h.append((a, float((np.datetime64(g["pub"][:19]) - a) / np.timedelta64(1, "h")), g["track"] if "track" in g else g["window"], g["d2"]))
for nm, k in (("all pairs", [q[1] for q in h]), ("second image after 12 Aug 2026", [q[1] for q in h if q[0] >= np.datetime64("2026-08-12")])):
    res["delay " + nm] = [len(k), float(np.median(k)), float(np.percentile(k, 90)), float(np.min(k)), float(np.max(k))]
    print(f"  {nm}: {len(k)}, median {np.median(k):.0f}, worst tenth above {np.percentile(k, 90):.0f}, range {np.min(k):.0f}-{np.max(k):.0f}")
json.dump(res, open(f"{O}/watch_rates.json", "w"), indent=1, default=float)
