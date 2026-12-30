"""R04: what rule v2 sees on three slopes known to creep. Rereads the phase product only; raw arrays stay in memory.

    runlocal.py known_slopes.py BUDGET_S"""
import json
import os
import sys
import time

import numpy as np
from pyproj import Transformer

import rule2
from holdout import downhill
from terrain2 import terrain  # H01d: look vectors on the map axes; the first run (known_slopes.json) used win.terrain
from win import W, choose_window, days, grid, open_h5, read_win, save_json

S = {"Alaska_ice1": ("Barry Arm", -148.163, 61.153), "Alps_ice1": ("Moosfluh", 8.034, 46.413), "Alps_ice2": ("La Saxe", 6.971, 45.811)}
FN = f"{W}/h01d/known_slopes.json"
out = json.load(open(FN)) if os.path.exists(FN) else {}
T0, left = time.time(), 0
for w in json.load(open(f"{W}/windows.json"))["windows"]:
    if w["id"] not in S:
        continue
    nm, lon, lat = S[w["id"]]
    for p in w["pairs"]:
        key = f"{nm} {p['d1']}-{p['d2']}"
        if key in out:
            continue
        if time.time() - T0 > float(sys.argv[1]):
            left += 1
            continue
        h, f = open_h5(p["h5"])
        B, G, x, y, epsg = grid(h, "GUNW")
        r0, r1, c0, c1 = choose_window(x, y, epsg, w["lon"], w["lat"])
        xx, yy = x[c0:c1], y[r0:r1]
        cx, cy = Transformer.from_crs(4326, epsg, always_xy=True).transform(lon, lat)
        if not (xx[0] < cx < xx[-1] and yy[-1] < cy < yy[0]):
            out[key] = "outside the window"
            h.close()
            continue
        pol = [q.decode() for q in B["listOfPolarizations"][:]][0]
        o = {n: read_win(G[pol][n], f, r0, r1, c0, c1) for n in ("unwrappedPhase", "coherenceMagnitude", "connectedComponents", "ionospherePhaseScreen")}
        o.update(x80=xx, y80=yy, dt=days(p["d1"], p["d2"]), wavelength=299792458.0 / float(B["centerFrequency"][()]))
        T = terrain(h, f"{w['track']}{w['dirn']}{w['frame']}", xx, yy, epsg)
        h.close()
        cl, lab, a, ok, thr, scat = rule2.detect(o, T)
        X, Y = np.meshgrid(xx, yy)
        d = np.hypot(X - cx, Y - cy)
        q = d <= 500
        dn = downhill(T)
        hit = [(c["sign"] * c["mean_cm12"], c["cells"], bool(c["is_glacier"]), float(np.nanmedian(dn[lab == c["id"]]))) for c in cl if d[lab == c["id"]].min() <= 1000]
        s = np.isfinite(a[q])
        out[key] = dict(usable=float(s.mean()), layover=float(T["lay"][q].mean()), shadow=float(T["sha"][q].mean()), coh=float(np.nanmedian(o["coherenceMagnitude"][q])), los_down=float(np.nanmedian(dn[q])), thr=float(thr),
                        median=float(np.nanmedian(a[q])) if s.any() else None, largest=float(a[q][np.nanargmax(np.abs(a[q]))]) if s.any() else None, hits=hit)
        save_json(FN, out)
        r = out[key]
        print(key, f"usable {r['usable']:.2f} coh {r['coh']:.2f} layover {r['layover']:.2f} shadow {r['shadow']:.2f} downhill sensitivity {r['los_down']:+.2f} | median {r['median']}, largest {r['largest']} cm/12 d | clusters within 1 km {hit}", flush=True)
    save_json(FN, out)
print("known slopes left", left)
