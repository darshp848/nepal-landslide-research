"""Section B2: amplitude offset tracking between same-orbit Sentinel-1 RTC scenes.
10 m pixels, log amplitude, 64 x 64 px chips centred on the source and on every control disc, normalised cross-correlation with a
sub-pixel peak (continuous least-squares quadratic surface through the 3 x 3 neighbourhood). Noise floor = 1.48 x MAD over the controls. A source offset counts only above 3 x that floor."""
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np
import pandas as pd
import planetary_computer as pc
import rasterio
from rasterio.windows import from_bounds

import controls as C
import read_rtc as R

D = C.D
OR = {85: "85A", 19: "19D", 121: "121D"}
FAIL = "2026-08-26T02:52:10"
HALF, PAD = 32, 12
O10 = D + "rtc10/"
os.makedirs(O10, exist_ok=True)


def read(it):
    """Chips (+ search margin) round every centre, cut from one 10 m read of the window."""
    p = O10 + it["id"] + ".npy"
    if os.path.exists(p):
        return
    q = np.load(D + "controls.npz")
    for k in range(5):
        try:
            with rasterio.open(pc.sign(it["vv"])) as s:
                w = from_bounds(*C.WIN, s.transform)
                a = s.read(1, window=w, boundless=True, fill_value=0)
            break
        except Exception as e:
            print(it["id"], repr(e)[:100], flush=True)
            time.sleep(4 * 2 ** k)
    a = np.log(np.where(a > 0, a, np.nan)).astype("float32") / 2
    xy = np.vstack([[355364, 3130032], q["xy"]])
    n = HALF + PAD
    out = np.full((len(xy), 2 * n, 2 * n), np.nan, "float32")
    for i, (x, y) in enumerate(xy):
        r, c = int(round((C.WIN[3] - y) / 10)), int(round((x - C.WIN[0]) / 10))
        if r - n >= 0 and c - n >= 0 and r + n <= a.shape[0] and c + n <= a.shape[1]:
            out[i] = a[r - n:r + n, c - n:c + n]
    np.save(p, out)
    print("read", it["id"], flush=True)


def shift(a, b):
    """East and north offset (m) of b relative to a, and the correlation peak."""
    if not (np.isfinite(a).all() and np.isfinite(b).all()):
        return np.nan, np.nan, np.nan
    t = a[PAD:-PAD, PAD:-PAD]
    m = cv2.matchTemplate(b, t, cv2.TM_CCOEFF_NORMED)
    _, pk, _, (x, y) = cv2.minMaxLoc(m)
    if x < 2 or y < 2 or x > m.shape[1] - 3 or y > m.shape[0] - 3:
        return np.nan, np.nan, pk
    # continuous peak: least-squares quadratic surface through the 3 x 3 neighbourhood (no fixed sub-pixel step)
    p = m[y - 1:y + 2, x - 1:x + 2].astype(float)
    gx, gy = (p[:, 2] - p[:, 0]).sum() / 6, (p[2] - p[0]).sum() / 6
    hxx, hyy = (p[:, 2] - 2 * p[:, 1] + p[:, 0]).sum() / 3, (p[2] - 2 * p[1] + p[0]).sum() / 3
    hxy = (p[2, 2] - p[2, 0] - p[0, 2] + p[0, 0]) / 4
    d = hxx * hyy - hxy ** 2
    if d <= 0:
        return np.nan, np.nan, pk
    dx, dy = np.clip([(hxy * gy - hyy * gx) / d, (hxy * gx - hxx * gy) / d], -1, 1)
    return (x + dx - PAD) * 10, -(y + dy - PAD) * 10, float(pk)


def injected():
    """Known shifts put into the second chip of the last 19D pair (Fourier shift): is the size recovered?"""
    import scipy.ndimage as ndi
    q = np.load(D + "controls.npz")
    f = lambda t: np.load([O10 + i["id"] + ".npy" for i in json.load(open(D + "rtc_items.json")) if i["orbit"] == 19 and i["t"][:10] == t and R.covers(i)][0])
    A, B = f("2026-08-12"), f("2026-08-24")
    base = np.array([shift(a, b)[:2] for a, b in zip(A, B)])
    rows = []
    for m in (0.5, 1, 2, 4, 8, 15, 30):
        v = np.array([shift(a, np.fft.ifft2(ndi.fourier_shift(np.fft.fft2(b), (0, m / 10))).real.astype("float32"))[0] if np.isfinite(a).all() and np.isfinite(b).all() else np.nan for a, b in zip(A, B)]) - base[:, 0]
        rows.append(dict(injected_east_m=m, recovered_source_m=v[0], recovered_controls_median_m=np.nanmedian(v[1:]), recovered_controls_p05=np.nanpercentile(v[1:], 5), recovered_controls_p95=np.nanpercentile(v[1:], 95)))
    T = pd.DataFrame(rows)
    T.to_csv(os.environ.get("RADAR_OUT", "../") + "offset_injection_check.csv", index=False, float_format="%.3g")
    print(T.round(2).to_string())


def main():
    items = [i for i in json.load(open(D + "rtc_items.json")) if R.covers(i) and i["vv"]]
    pairs = []
    need = {}
    for o, n in OR.items():
        l = sorted([i for i in items if i["orbit"] == o], key=lambda i: i["t"])
        s26 = [i for i in l if "2026-06-01" <= i["t"] < FAIL]
        post = [i for i in l if i["t"] > FAIL][:1]
        last = s26[-1]
        jul = [i for i in s26 if i["t"] >= "2026-07-01"][0]
        d = pd.Timestamp(last["t"][:10])
        yr = min([i for i in l if i["t"] < "2026"], key=lambda i: abs((d - pd.Timestamp(i["t"][:10])).days - 365))
        pairs += [(n, "consecutive", a, b) for a, b in zip(s26[:-1], s26[1:])]
        pairs += [(n, "July to last pass", jul, last), (n, "one year", yr, last)]
        if post:
            pairs += [(n, "across the collapse (check)", last, post[0])]
        for a in s26 + [yr] + post:
            need[a["id"]] = a
    print(len(need), "scenes", len(pairs), "pairs", flush=True)
    with ThreadPoolExecutor(5) as ex:
        list(ex.map(read, need.values()))
    q = np.load(D + "controls.npz")
    rows, det = [], []
    for n, kind, a, b in pairs:
        A, B = np.load(O10 + a["id"] + ".npy"), np.load(O10 + b["id"] + ".npy")
        v = np.array([shift(x, y) for x, y in zip(A, B)])
        use = np.r_[True, q["frac"][:, list(C.TR).index(n)] >= .2] & np.isfinite(v[:, 0])
        c = v[1:][use[1:]]
        med = np.median(c[:, :2], 0)
        fl = 1.48 * np.median(np.abs(c[:, :2] - med), 0)
        s = v[0, :2] - med
        rows.append(dict(orbit=n, kind=kind, first=a["t"][:10], second=b["t"][:10], days=(pd.Timestamp(b["t"][:10]) - pd.Timestamp(a["t"][:10])).days, n_controls=len(c),
                         src_east_m=s[0], src_north_m=s[1], src_peak=v[0, 2], floor_east_m=fl[0], floor_north_m=fl[1], ctl_median_peak=np.median(c[:, 2]),
                         ctl95_east_m=np.percentile(np.abs(c[:, 0] - med[0]), 95), ctl95_north_m=np.percentile(np.abs(c[:, 1] - med[1]), 95),
                         counts=bool((np.abs(s) > 3 * fl).any()), ctl_share_counts=float((np.abs(c[:, :2] - med) > 3 * fl).any(1).mean())))
    T = pd.DataFrame(rows)
    T.to_csv(os.environ.get("RADAR_OUT", "../") + "offset_tracking.csv", index=False, float_format="%.3g")
    pd.set_option("display.width", 250, "display.max_columns", 50)
    print(T.round(2).to_string())


if __name__ == "__main__":
    main()
    injected()
