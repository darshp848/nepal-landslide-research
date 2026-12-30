"""Holdout scoring by H01_holdout.md: phase rule v2 and the offset detector on every chosen window and pair. Raw arrays stay in memory only.

    runlocal.py holdout.py BUDGET_S [window id ...]      (window id "Langtang" is the smoke test on the known scene, never part of a rate)
"""
import json
import os
import sys
import time
import traceback

import numpy as np
from pyproj import Transformer
from scipy import ndimage as ndi
from scipy.signal import fftconvolve

import rule2
from win import W, choose_window, cmr_products, days, grid, open_h5, read_win, save_json, terrain

RES = f"{W}/res"
os.makedirs(RES, exist_ok=True)
GO = dict(floor=20.0, k=4.0, amin=0.10, slope=25.0, glac=0.5)  # second detector, cm per 12 days
PILOT = ("Karakoram_ice1", "Event_Chamar")


def ring_anomaly(v, ok, off, floor, k):
    """Value minus ring median (25 % ring cover, full ring at candidates), with its threshold."""
    v = np.where(ok, v, np.nan)
    cover = fftconvolve(ok.astype("f8"), rule2.RING.astype("f8"), mode="same") / rule2.RING.sum()
    good = ok & (cover >= 0.25 - 1e-9)
    if (good & off).sum() < 1000:
        return None
    a = np.where(good, v - rule2.coarse_ring_median(v), np.nan)
    scat = 1.4826 * np.nanmedian(np.abs(a[good & off]))
    thr = max(floor, k * scat)
    n = rule2._n
    p = np.pad(v, n, constant_values=np.nan)
    rr, cc = np.where(np.nan_to_num(np.abs(a)) >= 0.5 * thr)
    for s in range(0, len(rr), 20000):
        r, c = rr[s:s + 20000], cc[s:s + 20000]
        a[r, c] = v[r, c] - np.nanmedian(p[(r + n)[:, None] + rule2.RI, (c + n)[:, None] + rule2.RJ], axis=1)
    return a, thr, scat


def downhill(T):
    """Range change per unit of downslope motion: -(downslope unit vector . ground-to-sensor unit vector); positive means away from the radar."""
    gx, gy = T["gx"].astype("f8"), T["gy"].astype("f8")
    g2 = gx ** 2 + gy ** 2
    n = np.sqrt(g2 + g2 ** 2) + 1e-12
    lz = np.sqrt(np.clip(1 - T["lx"] ** 2 - T["ly"] ** 2, 0, 1))
    return -((-gx) * T["lx"] + (-gy) * T["ly"] + (-g2) * lz) / n


def goff_detect(G, T, dt):
    k12 = 12.0 / dt
    vis, off = T["lay"] + T["sha"] < 0.5, ~T["rgi"]
    L = {}
    for la, g in G.items():
        r = ring_anomaly(g * 100 * k12, np.isfinite(g) & (np.abs(g) < 30) & (g != 0) & vis, off, GO["floor"], GO["k"])
        if r is None:
            return [], np.zeros(T["h"].shape, "i4"), None, {}
        L[la] = r
    (a2, t2, s2), (a3, t3, s3) = L["layer2"], L["layer3"]
    out, lab_all, n0 = [], np.zeros(a2.shape, "i4"), 0
    for sg in (1, -1):
        m = (np.nan_to_num(sg * a2, nan=-999) >= t2) & (np.nan_to_num(sg * a3, nan=-999) >= t3)
        lab, n = ndi.label(m, np.ones((3, 3)))
        if n:
            area = ndi.sum(m, lab, range(1, n + 1)) * rule2.KM2
            for i in np.where(area >= GO["amin"])[0] + 1:
                _add(lab == i, sg, a2, a3, T, out, lab_all)
    ok = np.isfinite(a2) & np.isfinite(a3)
    return out, lab_all, ok, dict(thr2=t2, thr3=t3, scat2=s2, scat3=s3, a=0.5 * (a2 + a3))


def _add(q, sg, a2, a3, T, out, lab_all):
    if q.sum() * rule2.KM2 < GO["amin"] or np.median(T["slope"][q]) < GO["slope"]:
        return
    r, c = np.where(q)
    g = float(T["rgi"][q].mean())
    i = len(out) + 1
    lab_all[q] = i
    out.append(dict(id=i, sign=sg, cells=int(q.sum()), area_km2=float(q.sum() * rule2.KM2), mean_cm12=float(np.abs(0.5 * (a2 + a3)[q]).mean()), slope=float(np.median(T["slope"][q])),
                    elev=float(np.median(T["h"][q])), glacier_frac=g, is_glacier=bool(g >= GO["glac"]), row=float(r.mean()), col=float(c.mean())))


def one(w, p, prev):
    tag = f"{w['id']}_{p['d1']}_{p['d2']}"
    t0 = time.time()
    h, f = open_h5(p["h5"])
    B, G, x, y, epsg = grid(h, "GUNW")
    if abs(abs(x[1] - x[0]) - 80) > 0.01 or abs(abs(y[1] - y[0]) - 80) > 0.01:
        raise ValueError(f"grid spacing {x[1] - x[0]} x {y[1] - y[0]}")
    r0, r1, c0, c1 = choose_window(x, y, epsg, w["lon"], w["lat"])
    xx, yy = x[c0:c1], y[r0:r1]
    pol = [q.decode() for q in B["listOfPolarizations"][:]][0]
    o = {n: read_win(G[pol][n], f, r0, r1, c0, c1) for n in ("unwrappedPhase", "coherenceMagnitude", "connectedComponents", "ionospherePhaseScreen")}
    dt = days(p["d1"], p["d2"])
    o.update(x80=xx, y80=yy, dt=dt, wavelength=299792458.0 / float(B["centerFrequency"][()]))
    T = terrain(h, f"{w['track']}{w['dirn']}{w['frame']}", xx, yy, epsg)
    mb = f.bytes / 1e6
    h.close()
    tr = time.time()
    cl, lab, a, ok, thr, scat = rule2.detect(o, T)
    if prev and prev["d2"] == p["d1"] and np.array_equal(prev["x"], xx) and np.array_equal(prev["y"], yy):
        rule2.persistence(cl, lab, prev["cl"], prev["lab"])
    seen = np.isfinite(a)
    steep_off = (T["slope"] >= rule2.PAR["slope"]) & ~T["rgi"]
    ll = Transformer.from_crs(epsg, 4326, always_xy=True)

    def place(c):
        c["lon"], c["lat"] = (round(v, 5) for v in ll.transform(xx[int(round(c["col"]))], yy[int(round(c["row"]))]))

    dn = downhill(T)
    for c in cl:
        place(c)
        c["los_down"] = float(np.nanmedian(dn[lab == c["id"]]))
    out = dict(window=w["id"], region=w["region"], kind=w["kind"], track=w["track"], dirn=w["dirn"], frame=w["frame"], d1=p["d1"], d2=p["d2"], dt=dt, crid=p["crid"], pol=pol, pub=p["pub"],
               goff_pub=p.get("goff_pub"), epsg=epsg, shape=list(a.shape), x0=float(xx[0]), y0=float(yy[0]), window_km2=a.size * rule2.KM2, steep_off_km2=float(steep_off.sum() * rule2.KM2),
               rgi_km2=float(T["rgi"].sum() * rule2.KM2), phase=dict(thr=thr, scat=scat, observable_km2=float((seen & steep_off).sum() * rule2.KM2),
                                                                    observable_all_km2=float(seen.sum() * rule2.KM2), coh_median=float(np.nanmedian(o["coherenceMagnitude"])), clusters=cl))
    goff = None
    if p.get("goff"):
        h, f = open_h5(p["goff"])
        Bg, Gg, xg, yg, eg = grid(h, "GOFF")
        gp = pol if pol in Gg else [q.decode() for q in Bg["listOfPolarizations"][:]][0]
        L = Gg[gp]
        xg = L["layer2/xCoordinates"][:] if "layer2/xCoordinates" in L else xg
        yg = L["layer2/yCoordinates"][:] if "layer2/yCoordinates" in L else yg
        i0, j0 = int(np.argmin(abs(yg - yy[0]))), int(np.argmin(abs(xg - xx[0])))
        if eg == epsg and yg[i0] == yy[0] and xg[j0] == xx[0] and i0 + len(yy) <= len(yg) and j0 + len(xx) <= len(xg):
            goff = {la: read_win(L[la]["slantRangeOffset"], f, i0, i0 + len(yy), j0, j0 + len(xx)).astype("f4") for la in ("layer2", "layer3")}
        else:
            out["goff_error"] = "grid mismatch"
        mb += f.bytes / 1e6
        h.close()
    lg = np.zeros(a.shape, "i4")
    ga = None
    if goff:
        gc, lg, gok, st = goff_detect(goff, T, dt)
        for c in gc:
            place(c)
            c["los_down"] = float(np.nanmedian(dn[lg == c["id"]]))
        ga = st.pop("a", None)
        out["offset"] = dict(**st, observable_km2=float((gok & steep_off).sum() * rule2.KM2) if gok is not None else 0.0, clusters=gc)
    if w["kind"] == "event" or w["id"] == "Langtang":
        cx, cy = Transformer.from_crs(4326, epsg, always_xy=True).transform(w["lon"], w["lat"])
        X, Y = np.meshgrid(xx, yy)
        d = np.hypot(X - cx, Y - cy)
        q = d <= 500
        s = dict(cells=int(q.sum()), layover=float(T["lay"][q].mean()), shadow=float(T["sha"][q].mean()), rgi=float(T["rgi"][q].mean()), slope=float(np.median(T["slope"][q])),
                 coh=float(np.nanmedian(o["coherenceMagnitude"][q])), usable=float(seen[q].mean()), usable_1km=float(seen[d <= 1000].mean()),
                 phase_cm12=float(np.nanmedian(a[q])) if seen[q].any() else None, phase_absmax_cm12=float(np.nanmax(np.abs(a[q]))) if seen[q].any() else None,
                 offset_cm12=float(np.nanmedian(ga[q])) if ga is not None and np.isfinite(ga[q]).any() else None)
        for nm, cs, lb in (("phase", cl, lab), ("offset", out.get("offset", {}).get("clusters", []), lg)):
            s[f"{nm}_hits_1km"] = [c["id"] for c in cs if d[lb == c["id"]].min() <= 1000]
        out["source"] = s
    with open(f"{RES}/{tag}.npz.part", "wb") as g:
        np.savez_compressed(g, phase=lab.astype("i2"), offset=lg.astype("i2"), seen=np.packbits(seen & steep_off))
    os.replace(f"{RES}/{tag}.npz.part", f"{RES}/{tag}.npz")
    out["read_mb"], out["read_s"], out["calc_s"] = mb, tr - t0, time.time() - tr
    save_json(f"{RES}/{tag}.json", out)
    alerts = [c for c in cl if not c["is_glacier"]]
    oa = [c for c in out.get("offset", {}).get("clusters", []) if not c["is_glacier"]]
    print(f"{tag} {p['crid']} {pol} dt {dt} | {mb:.0f} MB, read {tr - t0:.0f} s, calc {time.time() - tr:.0f} s | observable {out['phase']['observable_km2']:.0f} km2, thr {thr:.1f}, "
          f"alerts {len(alerts)} ({sum(not c['unwrap_risk'] for c in alerts)} without unwrap risk), glacier {len(cl) - len(alerts)} | offset alerts {len(oa)}"
          + (f" | source {out['source']}" if "source" in out else ""), flush=True)
    return dict(d2=p["d2"], cl=cl, lab=lab, x=xx, y=yy)


def langtang():
    q = [g for g in cmr_products(85.5255, 28.2885) if g["ver"] == "PR" and g["track"] == "098" and g["type"] == "GUNW" and g["d1"] in ("20260714",)]
    go = [g for g in cmr_products(85.5255, 28.2885) if g["ver"] == "PR" and g["track"] == "098" and g["type"] == "GOFF" and g["d1"] in ("20260714",)]
    p = min(q, key=lambda g: g["pub"])
    o = min(go, key=lambda g: g["pub"]) if go else None
    p["goff"], p["goff_pub"] = (o["h5"], o["pub"]) if o else (None, None)
    return dict(id="Langtang", region="Langtang", kind="known", lon=85.5255, lat=28.2885, track=p["track"], dirn=p["dirn"], frame=p["frame"], pairs=[p])


if __name__ == "__main__":
    T0, budget, want = time.time(), float(sys.argv[1]), sys.argv[2:]
    if want == ["Langtang"]:
        ws = [langtang()]
    else:
        ws = json.load(open(f"{W}/windows.json"))["windows"]
        ws.sort(key=lambda w: not w["id"].startswith(PILOT))  # stable: pilots first, then the order of windows.json
        if want:
            ws = [w for w in ws if any(w["id"].startswith(q) for q in want)]
    left = 0
    for w in ws:
        prev = None
        for p in w["pairs"]:
            fn = f"{RES}/{w['id']}_{p['d1']}_{p['d2']}"
            if os.path.exists(fn + ".json"):
                r = json.load(open(fn + ".json"))
                prev = dict(d2=p["d2"], cl=r["phase"]["clusters"], lab=np.load(fn + ".npz")["phase"].astype("i4"), x=r["x0"] + 80.0 * np.arange(r["shape"][1]), y=r["y0"] - 80.0 * np.arange(r["shape"][0]))
                continue
            if os.path.exists(fn + ".err") and open(fn + ".err").read().count("\n") >= 3:
                prev = None
                continue
            if time.time() - T0 > budget:
                left += 1
                continue
            try:
                prev = one(w, p, prev)
            except Exception as e:
                prev = None
                with open(fn + ".err", "a") as g:
                    g.write(f"{time.strftime('%F %T')} {type(e).__name__} {str(e)[:200]}\n")
                print("FAIL", w["id"], p["d1"], p["d2"], type(e).__name__, str(e)[:200], flush=True)
                traceback.print_exc(limit=3)
    print("pairs left", left)
