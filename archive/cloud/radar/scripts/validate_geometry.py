"""Does the predicted layover/shadow agree with what a real Sentinel-1 RTC scene shows?
Image-only signs, no terrain used:
  shadow  -> dark: 50 m mean of gamma0 VV (dB)
  layover -> smeared along range: log2 of |range difference| / |azimuth difference| of the log image, 90 m window
Cut-offs are tuned on the west half of one scene (19D) and scored on its east half and on whole scenes of the other orbits.
A second test slides the predicted mask over the image: agreement must peak at zero shift."""
import json
import os
import sys
import time

import numpy as np
import pandas as pd
import planetary_computer as pc
import rasterio
import scipy.ndimage as ndi
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.warp import reproject
from rasterio.windows import from_bounds

D = os.environ.get("RADAR_DATA", "./data/")
WIN = (331000, 3106000, 383000, 3154000)
SCENES = {"S1_19D": "20260201", "S1_121D": "20260208", "S1_85A": "20260205"}


def fetch(orbit, near):
    """10 m VV window of the pass closest to a date in the dry, cold season (wet summer snow is also dark)."""
    it = [i for i in json.load(open(D + "rtc_items.json")) if i["orbit"] == orbit and i["vv"]]
    from shapely.geometry import shape, box
    from pyproj import Transformer
    tr = Transformer.from_crs(32645, 4326, always_xy=True)
    c = [tr.transform(x, y) for x, y in ((WIN[0], WIN[1]), (WIN[0], WIN[3]), (WIN[2], WIN[1]), (WIN[2], WIN[3]))]
    q = box(min(a[0] for a in c), min(a[1] for a in c), max(a[0] for a in c), max(a[1] for a in c))
    it = sorted(it, key=lambda i: (-round(shape(i["geom"]).intersection(q).area / q.area, 1), abs((pd.Timestamp(i["t"][:10]) - pd.Timestamp(near)).days)))[0]
    p = D + f"val_{it['id']}.npy"
    if not os.path.exists(p):
        for k in range(5):
            try:
                with rasterio.open(pc.sign(it["vv"])) as s:
                    w = from_bounds(*WIN, s.transform)
                    a = s.read(1, window=w, boundless=True, fill_value=s.nodata)
                np.save(p, np.where((a == s.nodata) | ~(a > 0), np.nan, a).astype("float32"))
                break
            except rasterio.errors.RasterioIOError:
                time.sleep(4 * 2 ** k)
    return it["id"], np.load(p)


def classes(name):
    H, W = (WIN[3] - WIN[1]) // 10, (WIN[2] - WIN[0]) // 10
    out = np.zeros((H, W), "uint8")
    with rasterio.open(D + "visibility_class.tif") as s:
        reproject(rasterio.band(s, list(s.descriptions).index(name) + 1), out, dst_transform=from_origin(WIN[0], WIN[3], 10, 10),
                  dst_crs="EPSG:32645", resampling=Resampling.nearest)
    return out


def signs(g):
    ok = np.isfinite(g)
    f = np.where(ok, g, 1e-3)
    db = 10 * np.log10(np.maximum(ndi.uniform_filter(f, 5), 1e-5))
    lg = np.log(np.maximum(f, 1e-5))
    ex = ndi.uniform_filter(np.pad(np.abs(np.diff(lg, axis=1)), ((0, 0), (0, 1))), 9)
    ey = ndi.uniform_filter(np.pad(np.abs(np.diff(lg, axis=0)), ((0, 1), (0, 0))), 9)
    return db, np.log2(ex / ey), ok


def auc(pos, neg, n=200000, rng=np.random.default_rng(1)):
    """P(pos > neg)"""
    a, b = rng.choice(pos, min(n, len(pos)), False), rng.choice(neg, min(n, len(neg)), False)
    r = np.argsort(np.argsort(np.r_[a, b])) + 1.0
    return (r[:len(a)].sum() - len(a) * (len(a) + 1) / 2) / (len(a) * len(b))


def bal(x, truth, cut):
    """Balanced accuracy of 'x below cut' for the class."""
    return ((x[truth] < cut).mean() + (x[~truth] >= cut).mean()) / 2


def main():
    data = {}
    for name, near in SCENES.items():
        i, g = fetch(int(name[3:-1]), near)
        c = classes(name)
        db, sm, ok = signs(g)
        ok &= c > 0
        data[name] = (i, c, db, sm, ok)
        print(name, i, "valid %.2f" % ok.mean(), flush=True)
    half = np.zeros(data["S1_19D"][1].shape, bool)
    half[:, :half.shape[1] // 2] = True
    i, c, db, sm, ok = data["S1_19D"]
    t = ok & half
    cs = max(np.arange(-24, -4, .25), key=lambda q: bal(db[t], c[t] == 1, q))
    cl = max(np.arange(-2, 1, .05), key=lambda q: bal(sm[t & (c != 1)], c[t & (c != 1)] == 2, q))
    print("cut-offs: dark < %.2f dB, smear < %.2f" % (cs, cl))
    rows, sh = [], []
    for name, (i, c, db, sm, ok) in data.items():
        m = ok & ~half if name == "S1_19D" else ok
        img = c >= 3
        s, l = c == 1, c == 2
        ns = m & ~s
        # three-way call from the image alone
        call = np.where(db < cs, 1, np.where(sm < cl, 2, 3))
        tr = np.where(s, 1, np.where(l, 2, 3))
        cm = np.array([[(m & (tr == a) & (call == b)).sum() for b in (1, 2, 3)] for a in (1, 2, 3)], float)
        n = cm.sum()
        po, pe = np.trace(cm) / n, (cm.sum(0) * cm.sum(1)).sum() / n ** 2
        rows.append(dict(track=name, scene=i, area="east half" if name == "S1_19D" else "all", shadow_auc=auc(-db[m & s], -db[m & img]), layover_auc=auc(-sm[m & l], -sm[m & img]),
                         shadow_bal_acc=bal(db[m], s[m], cs), layover_bal_acc=bal(sm[ns], l[ns], cl), three_class_accuracy=po, three_class_balanced_accuracy=np.mean(np.diag(cm) / cm.sum(1)), kappa=(po - pe) / (1 - pe),
                         shadow_km2=(m & s).sum() * 1e-4, layover_km2=(m & l).sum() * 1e-4))
        for ax in ("east", "north"):
            for d in range(-600, 601, 60):
                cc = np.roll(c, d // 10 if ax == "east" else -d // 10, axis=1 if ax == "east" else 0)
                q = ok.copy()
                q[:60] = q[-60:] = False
                q[:, :60] = q[:, -60:] = False
                q[1::3] = False
                q[:, 1::3] = False
                a, b = cc[q] == 1, cc[q] == 2
                sh.append(dict(track=name, axis=ax, shift_m=d, shadow_bal_acc=bal(db[q], a, cs), layover_bal_acc=bal(sm[q][~a], b[~a], cl)))
    R, S = pd.DataFrame(rows), pd.DataFrame(sh)
    out = os.environ.get("RADAR_OUT", "../")
    R.to_csv(out + "geometry_validation.csv", index=False, float_format="%.4g")
    S.to_csv(out + "geometry_validation_shift.csv", index=False, float_format="%.4g")
    pd.set_option("display.width", 250, "display.max_columns", 50)
    print(R.T)
    for k in ("shadow_bal_acc", "layover_bal_acc"):
        z = S.loc[S.groupby(["track", "axis"])[k].idxmax(), ["track", "axis", "shift_m", k]]
        print("best shift by", k, "\n", z.to_string(index=False))


if __name__ == "__main__":
    main()
