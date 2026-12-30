"""T4 surface change: glacier margins, exposed rock and snow cover from Landsat (1988-2026) and Sentinel-2 (2016-2026) chips.
Ice/snow = NDSI >= 0.35 (green, short-wave). Only views with bare rock on the spur's centre and no cloud signature are used."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ol
from scipy import ndimage as ndi
from shapely.geometry import box
from zones import ZONES, P
F = ol.FACE; TH = .35
SPURBOX = P([(355.30, 3129.62), (355.36, 3129.95), (355.62, 3130.22), (355.98, 3130.10), (356.20, 3129.80), (356.25, 3129.55), (355.95, 3129.55), (355.60, 3129.70)])  # outcrop between the two ice streams
APRON = P([(354.55, 3130.10), (354.75, 3130.60), (355.25, 3130.85), (355.86, 3130.75), (355.86, 3130.20), (355.60, 3130.18), (355.40, 3130.45), (355.18, 3130.45), (355.00, 3130.20), (354.75, 3130.00)])
CORE = P([(355.40, 3129.74), (355.40, 3129.86), (355.55, 3129.98), (355.72, 3129.92), (355.72, 3129.76)])
# profiles start on rock/below the ice and run into the glacier: (name, start km, azimuth deg, length m)
PROF = [("spur_margin_NE", (355.62, 3129.90), 45, 600), ("spur_tip_E", (355.80, 3129.62), 100, 700), ("front_W_E", (355.42, 3130.36), 90, 500)]


def sample(img, res, name, start, az, length):
    """Mean of 5 parallel profiles 30 m apart; distance (m) where the smoothed index first rises through TH and stays (2 samples)."""
    a = np.radians(az); d = np.arange(0, length, 5.); out = []
    for off in (-60, -30, 0, 30, 60):
        x = start[0] * 1e3 + d * np.sin(a) + off * np.cos(a); y = start[1] * 1e3 + d * np.cos(a) - off * np.sin(a)
        v = ndi.map_coordinates(img, [(F[3] - y) / res - .5, (x - F[0]) / res - .5], order=1, mode="nearest"); up = np.where((v[1:] >= TH) & (v[:-1] < TH))[0]
        up = [u for u in up if (v[u + 1:u + 9] >= TH).mean() > .9]; out.append(d[up[0]] if len(up) and v[0] < TH else np.nan)
    return np.nanmedian(out) if np.isfinite(out).sum() >= 3 else np.nan


def measure(green, swir, red, blue, res, meta):
    nd = (green - swir) / (green + swir + 1e-6); m = {k: ol.mask(g, F, res) for k, g in (("spur", SPURBOX), ("apron", APRON), ("core", CORE))}; up = ol.mask(ZONES["ice_above"], F, res)
    r = dict(meta, core_nd=np.median(nd[m["core"]]), core_g=np.median(green[m["core"]]), above_nd=np.median(nd[up]), rock_km2=(nd[m["spur"]] < TH).sum() * res * res / 1e6, apron_ice_km2=(nd[m["apron"]] >= TH).sum() * res * res / 1e6)
    for p in PROF: r[p[0]] = sample(nd, res, *p)
    return r


if __name__ == "__main__":
    L = np.load(f"{ol.DATA}/landsat_face.npz"); C = L["chips"]; rf = lambda a: np.clip(a.astype("f4") * 2.75e-5 - .2, 0, 1.6); rows = []
    for k in range(len(C)): rows.append(measure(rf(C[k, 1]), rf(C[k, 4]), rf(C[k, 2]), rf(C[k, 0]), 30, dict(sensor=str(L["plat"][k]), t=str(L["t"][k])[:10], id=str(L["id"][k]))))
    S = np.load(f"{ol.DATA}/s2_face.npz"); V, W = S["vis"], S["swir"]
    for k in range(len(V)): rows.append(measure(V[k, 1].astype("f4") / 1e4, np.kron(W[k], np.ones((2, 2))).astype("f4") / 1e4, V[k, 0] / 1e4, V[k, 2] / 1e4, 10, dict(sensor="sentinel-2", t=str(S["t"][k])[:10], id=str(S["id"][k]))))
    d = pd.DataFrame(rows).sort_values("t"); d["ok"] = (d.core_nd < .15) & (d.core_g < .30) & (d.core_g > .03) & (d.above_nd > .3)
    d.to_csv(f"{ol.OUT}/optical_front_and_rock.csv", index=False, float_format="%.3f"); q = d[d.ok].copy(); q["y"] = q.t.str[:4].astype(int); q["s2"] = q.sensor == "sentinel-2"
    print(q.groupby(["s2", "y"])[["rock_km2", "apron_ice_km2"] + [p[0] for p in PROF]].agg("median").round(3).join(q.groupby(["s2", "y"]).size().rename("n")).to_string())
