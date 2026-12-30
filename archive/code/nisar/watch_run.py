"""R05 runs. Rule: data/nisar/rules/R05_watched_slope.md.

    runlocal.py watch_run.py goff BUDGET_S [window id ...]     main measure, every outline and pair
    runlocal.py watch_run.py two BUDGET_S [window id ...]      second measure, one 41 km quarter and three pairs per window"""
import glob
import json
import os
import sys
import time
import traceback

import numpy as np
from pyproj import Transformer

import terrain2
import watch
import watch2
from win import W, cmr_products, days, grid, open_h5, read_win, save_json

O = f"{W}/watch"
for d in ("goff", "two", "crops"):
    os.makedirs(f"{O}/{d}", exist_ok=True)
NOUT, NPAIR2, CAP_MB = 240, 3, 9500.0
OVER = {"Alps_dry": "Alps_ice1", "Andes_dry": "Andes_ice2"}  # low-ice windows sharing ground with a glaciated one
TW = time.time()


def langtang():
    fn = f"{O}/langtang_pairs.json"
    if not os.path.exists(fn):
        g = [q for q in cmr_products(85.5255, 28.2885, "2025-10-01") if q["ver"] == "PR" and q["track"] == "098" and q["d2"] <= "20260826"]
        out = []
        for d in sorted({(q["d1"], q["d2"]) for q in g if q["type"] == "GOFF"}):
            a, b = ([q for q in g if q["type"] == t and (q["d1"], q["d2"]) == d] for t in ("GOFF", "GUNW"))
            o = min(a, key=lambda q: q["pub"])
            u = min(b, key=lambda q: q["pub"]) if b else dict(h5=None, pub=None)
            out.append(dict(d1=d[0], d2=d[1], t2=o["t2"], goff=o["h5"], goff_pub=o["pub"], h5=u["h5"], pub=u["pub"], frame=o["frame"], dirn=o["dirn"]))
        save_json(fn, out)
    p = json.load(open(fn))
    lon, lat = Transformer.from_crs(32645, 4326, always_xy=True).transform(355425.0, 3130079.0)
    return dict(id="Event_Langtang_098A", region="event", kind="event", lon=lon, lat=lat, track="098", dirn=p[0]["dirn"], frame=p[0]["frame"], pairs=p)


def windows(want):
    ws = json.load(open(f"{W}/windows.json"))["windows"]
    for w in ws:
        w["pairs"] = w["pairs"][:12] if w["kind"] != "event" else w["pairs"]
    ws = [langtang()] + ws
    return [w for w in ws if not want or any(w["id"].startswith(q) for q in want)]


def ground(w):
    """Window axes, projection, terrain on map axes and the outlines (saved once)."""
    key = "Langtang" if w["id"].startswith("Event_Langtang") else w["id"]
    j = json.load(open(sorted(glob.glob(f"{W}/res/{key}_*.json"))[0]))
    x, y = j["x0"] + 80.0 * np.arange(j["shape"][1]), j["y0"] - 80.0 * np.arange(j["shape"][0])
    k = f"{w['track']}{w['dirn']}{w['frame']}"
    try:
        T = terrain2.terrain(None, k, x, y, j["epsg"])
    except TypeError:
        h, _ = open_h5(w["pairs"][0]["h5"])
        T = terrain2.terrain(h, k, x, y, j["epsg"])
        h.close()
    fn = f"{O}/outlines_{w['id']}.json"
    if not os.path.exists(fn):
        X, Y = np.meshgrid(x, y)
        forbid = np.zeros(X.shape, bool)
        if w["id"] in OVER:
            o = json.load(open(sorted(glob.glob(f"{W}/res/{OVER[w['id']]}_*.json"))[0]))
            forbid = (X >= o["x0"] - 1000) & (X <= o["x0"] + 80 * o["shape"][1] + 1000) & (Y <= o["y0"] + 1000) & (Y >= o["y0"] - 80 * o["shape"][0] - 1000)
        out = dict(x0=float(x[0]), y0=float(y[0]), epsg=j["epsg"], shape=j["shape"], source=None)
        if w["kind"] == "event":
            cx, cy = Transformer.from_crs(4326, j["epsg"], always_xy=True).transform(w["lon"], w["lat"])
            forbid |= np.hypot(X - cx, Y - cy) < 2500
            out["source"] = watch.outline(T, int(np.argmin(abs(y - cy))), int(np.argmin(abs(x - cx))))
            if w["id"].startswith("Event_Langtang"):
                out["source"]["aspect"] = watch.SCAR_ASPECT
        ids = [q["id"] for q in json.load(open(f"{W}/windows.json"))["windows"]]
        out["outlines"] = watch.sample(T, NOUT, 20261224 + (ids.index(w["id"]) if w["id"] in ids else 99), forbid)
        q = [[sum(watch.H <= o["r"] - a < 512 - watch.H and watch.H <= o["c"] - b < 512 - watch.H for o in out["outlines"]) for b in (0, 512)] for a in (0, 512)]
        i = int(np.argmax(q))
        out["quarter"], out["quarter_n"] = [512 * (i // 2), 512 * (i % 2)], int(np.max(q))
        save_json(fn, out)
        print(w["id"], "outlines", len(out["outlines"]), "in the quarter", out["quarter_n"], "visible share median", round(float(np.median([o["vis"] for o in out["outlines"]])), 2), flush=True)
    return x, y, j["epsg"], T, json.load(open(fn))


def spent():
    return sum(json.load(open(f))["mb"] for d in ("goff", "two") for f in glob.glob(f"{O}/{d}/*.json"))


def goff(w, p, G):
    x, y, epsg, T, S = G
    out = dict(window=w["id"], region=w["region"], kind=w["kind"], d1=p["d1"], d2=p["d2"], dt=days(p["d1"], p["d2"]), t2=p["t2"], pub=p.get("goff_pub"), mb=0.0, rows=None)
    if p.get("goff"):
        h, f = open_h5(p["goff"])
        B, A, xg, yg, eg = grid(h, "GOFF")
        pol = [q.decode() for q in B["listOfPolarizations"][:]]
        L = A["HH" if "HH" in pol else pol[0]]
        xg = L["layer2/xCoordinates"][:] if "layer2/xCoordinates" in L else xg
        yg = L["layer2/yCoordinates"][:] if "layer2/yCoordinates" in L else yg
        i0, j0 = int(np.argmin(abs(yg - y[0]))), int(np.argmin(abs(xg - x[0])))
        if not (eg == epsg and yg[i0] == y[0] and xg[j0] == x[0] and i0 + len(y) <= len(yg) and j0 + len(x) <= len(xg)):
            raise ValueError("offset grid does not match the window")
        D = [read_win(L[f"layer{k}"]["slantRangeOffset"], f, i0, i0 + len(y), j0, j0 + len(x)).astype("f4") for k in (2, 3)]
        out["mb"] = f.bytes / 1e6
        h.close()
        c = np.stack([np.where(np.isfinite(d) & (np.abs(d) < 32), np.round(np.nan_to_num(d, posinf=0, neginf=0).clip(-32, 32) * 1000), -32768) for d in D]).astype("i2")
        fn = f"{O}/crops/{w['id']}_{p['d1']}_{p['d2']}.npz"
        with open(fn + ".part", "wb") as g:
            np.savez_compressed(g, mm=c)
        os.replace(fn + ".part", fn)
        ok, cd = watch.valid(D, T), watch.downhill(T)
        out["rows"] = [watch.read_offset(D, ok, cd, o) for o in S["outlines"]]
        out["source"] = watch.read_offset(D, ok, cd, S["source"]) if S["source"] else None
    save_json(f"{O}/goff/{w['id']}_{p['d1']}_{p['d2']}.json", out)
    print(f"{w['id']} {p['d1']} {p['d2']} offsets {out['mb']:.0f} MB", "no product" if out["rows"] is None else "read", flush=True)


_img = {}


def image(w, d, xb, yb, epsg, gl):
    if (w["id"], d) not in _img:
        for k in [k for k in _img if k[0] != w["id"]] + ([min(_img)] if len(_img) > 2 else []):
            _img.pop(k, None)
        h, f = open_h5(gl[w["id"]][d]["h5"])
        B = h["science/LSAR/GSLC/grids/frequencyB"]
        xs, ys = B["xCoordinates"][:], B["yCoordinates"][:]
        if int(B["projection"][()]) != epsg or abs(xs[1] - xs[0] - 40) > 0.01 or abs(ys[0] - ys[1] - 5) > 0.01:
            raise ValueError(f"band-B grid {int(B['projection'][()])} {xs[1] - xs[0]} {ys[1] - ys[0]}")
        c, r = np.where((xs >= xb[0]) & (xs <= xb[1]))[0], np.where((ys >= yb[0]) & (ys <= yb[1]))[0]
        s = read_win(B["HH"], f, r[0], r[-1] + 1, c[0], c[-1] + 1).astype("c8")
        _img[w["id"], d] = (s, xs[c], ys[r], float(B["centerFrequency"][()]), f.bytes / 1e6)
        h.close()
        return _img[w["id"], d], f.bytes / 1e6
    return _img[w["id"], d], 0.0


def two(w, p, G, gl):
    x, y, epsg, T, S = G
    if w["kind"] == "event" and S["source"]:  # the quarter holding the source
        a = [int(np.clip(S["source"][k] - 256, 0, 512)) for k in ("r", "c")]
    else:
        a = S["quarter"]
    s = (slice(a[0], a[0] + 512), slice(a[1], a[1] + 512))
    xx, yy = x[s[1]], y[s[0]]
    xb, yb = (xx[0] - 40, xx[-1] + 40), (yy[-1] - 40, yy[0] + 40)
    h, f = open_h5(p["h5"])
    B = h["science/LSAR/GUNW/grids/frequencyA"]
    R = B["wrappedInterferogram"]
    xw, yw = R["xCoordinates"][:], R["yCoordinates"][:]
    c, r = np.where((xw >= xb[0]) & (xw <= xb[1]))[0], np.where((yw >= yb[0]) & (yw <= yb[1]))[0]
    wr = read_win(R["HH/wrappedInterferogram"], f, r[0], r[-1] + 1, c[0], c[-1] + 1).astype("c8")
    c20 = read_win(R["HH/coherenceMagnitude"], f, r[0], r[-1] + 1, c[0], c[-1] + 1).astype("f4")
    fA, mb = float(B["centerFrequency"][()]), f.bytes / 1e6
    h.close()
    wr = np.where(np.isfinite(wr) & (np.abs(wr) > 0), wr / (np.abs(wr) + 1e-20), 0).astype("c8")
    (b1, x1, y1, f1, _), m1 = image(w, p["d1"], xb, yb, epsg, gl)
    (b2, x2, y2, f2, _), m2 = image(w, p["d2"], xb, yb, epsg, gl)
    if f1 != f2 or not np.array_equal(x1, x2) or not np.array_equal(y1, y2):
        raise ValueError("the two band-B images differ in grid or frequency")
    Q = watch2.prepare(b1, b2, x1, y1, fA, f1, wr, c20, xw[c], yw[r], {k: T[k][s] for k in ("lay", "sha", "rgi")}, xx, yy)
    rows = {str(i): watch2.read_twoband(Q, x[o["c"]], y[o["r"]], o["aspect"]) for i, o in enumerate(S["outlines"])
            if watch.H <= o["r"] - a[0] < 512 - watch.H and watch.H <= o["c"] - a[1] < 512 - watch.H}
    src = watch2.read_twoband(Q, x[S["source"]["c"]], y[S["source"]["r"]], S["source"]["aspect"]) if S["source"] else None
    save_json(f"{O}/two/{w['id']}_{p['d1']}_{p['d2']}.json", dict(window=w["id"], region=w["region"], kind=w["kind"], d1=p["d1"], d2=p["d2"], dt=days(p["d1"], p["d2"]), K=Q["K"], mb=mb + m1 + m2, rows=rows, source=src))
    print(f"{w['id']} {p['d1']} {p['d2']} two-band {mb + m1 + m2:.0f} MB, K {Q['K']:.1f} cm/rad, outlines {len(rows)}", flush=True)


if __name__ == "__main__":
    mode, budget, want = sys.argv[1], float(sys.argv[2]), sys.argv[3:]
    gl = json.load(open(f"{W}/gslc_list.json"))
    left, used = 0, spent()
    for w in windows(want):
        P = w["pairs"]
        if mode == "two":
            if w["id"].startswith("Event_Langtang"):
                continue  # scored from the saved images by watch_pilot2.py
            dd = np.datetime64("2026-07-26") if w["kind"] != "event" else np.datetime64("2026-12-31")
            P = sorted((p for p in P if p.get("h5") and p["d1"] in gl[w["id"]] and p["d2"] in gl[w["id"]]),
                       key=lambda p: (abs((np.datetime64(f"{p['d1'][:4]}-{p['d1'][4:6]}-{p['d1'][6:]}") - dd).astype(int)), days(p["d1"], p["d2"])))[:NPAIR2]
            P = sorted(P, key=lambda p: p["d1"])
        todo = [p for p in P if not os.path.exists(f"{O}/{mode}/{w['id']}_{p['d1']}_{p['d2']}.json") and
                not (os.path.exists(f"{O}/{mode}/{w['id']}_{p['d1']}_{p['d2']}.err") and open(f"{O}/{mode}/{w['id']}_{p['d1']}_{p['d2']}.err").read().count("\n") >= 3)]
        if not todo:
            continue
        G = None
        for p in todo:
            if time.time() - TW > budget or used > CAP_MB:
                left += 1
                continue
            try:
                G = G or ground(w)
                goff(w, p, G) if mode == "goff" else two(w, p, G, gl)
            except Exception as e:
                with open(f"{O}/{mode}/{w['id']}_{p['d1']}_{p['d2']}.err", "a") as g:
                    g.write(f"{time.strftime('%F %T')} {type(e).__name__} {str(e)[:200]}\n")
                print("FAIL", w["id"], p["d1"], p["d2"], type(e).__name__, str(e)[:200], flush=True)
                traceback.print_exc(limit=4)
    print(f"{mode} pairs left {left}; downloaded so far {spent():.0f} MB (cap {CAP_MB:.0f})")
