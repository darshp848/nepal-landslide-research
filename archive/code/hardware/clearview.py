"""clearview: share of Sentinel-2 looks in which one slope is clear in the monsoon. Rule: data/hardware/FROZEN_CLEARVIEW.md."""
import json
import os
import sys
import datetime as dt
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import from_bounds
from pyproj import Transformer

ROOT = "./"
OUT = ROOT + "data/hardware/"
LAT, LON, HALF = 28.288, 85.527, 1000.0
os.environ.update(AWS_NO_SIGN_REQUEST="YES", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="3",
                  CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_HTTP_TIMEOUT="40")

cat = json.load(open(ROOT + "data/optical/s2_catalogue.json"))


def wanted(x):
    y, m, d = int(x["t"][:4]), int(x["t"][5:7]), int(x["t"][8:10])
    if 2017 <= y <= 2025 and 6 <= m <= 10:
        return True
    return y == 2026 and (m, d) >= (6, 1) and (m, d) <= (8, 25)


scenes = [x for x in cat if wanted(x) and x["href"].get("scl")]
E, N = Transformer.from_crs(4326, 32645, always_xy=True).transform(LON, LAT)


def read(x):
    for attempt in range(3):
        try:
            with rasterio.open(x["href"]["scl"]) as d:
                a = d.read(1, window=from_bounds(E - HALF, N - HALF, E + HALF, N + HALF, d.transform), boundless=True, fill_value=0)
            data = a != 0
            n = int(data.sum())
            return {"id": x["id"], "date": x["t"][:10], "n_data": n, "share_data": n / a.size,
                    "share_cloudy": float(np.isin(a[data], (8, 9)).mean()) if n else np.nan,
                    "share_snow": float((a[data] == 11).mean()) if n else np.nan, "tile_cloud": x["cloud"]}
        except Exception as e:  # network: try again, then record the failure
            err = str(e)[:80]
    return {"id": x["id"], "date": x["t"][:10], "n_data": -1, "share_data": np.nan, "share_cloudy": np.nan, "share_snow": np.nan, "tile_cloud": x["cloud"], "err": err}


if __name__ == "__main__":
    print(len(scenes), "scenes")
    with ThreadPoolExecutor(4) as ex:
        rows = list(ex.map(read, scenes))
    s = pd.DataFrame(rows)
    s.to_csv(OUT + "clearview_scenes.csv", index=False)
    print("failed reads:", int((s.n_data < 0).sum()))
    s = s[(s.n_data >= 0) & (s.share_data >= 0.5)].copy()
    s["clear"] = (1 - s.share_cloudy) >= 0.60
    day = s.groupby("date").clear.max().reset_index()
    day["date"] = pd.to_datetime(day.date)
    day["year"], day["month"] = day.date.dt.year, day.date.dt.month
    out = []
    for y, g in day[(day.month <= 9)].groupby("year"):
        end = pd.Timestamp(y, 9, 30) if y < 2026 else pd.Timestamp(y, 8, 25)
        marks = [pd.Timestamp(y, 6, 1)] + list(g.date[g.clear]) + [end]
        gaps = np.diff(np.array(marks, dtype="datetime64[D]")).astype(int)
        octo = day[(day.year == y) & (day.month == 10)]
        out.append({"year": y, "looks": len(g), "clear": int(g.clear.sum()), "p": g.clear.mean(), "longest_gap_d": int(gaps.max()),
                    "median_gap_d": float(np.median(gaps)), "oct_looks": len(octo), "oct_clear": int(octo.clear.sum())})
    r = pd.DataFrame(out)
    r.to_csv(OUT + "clearview_years.csv", index=False)
    print(r.round(2).to_string(index=False))
    m = r[r.year <= 2025]
    p = m.clear.sum() / m.looks.sum()
    lg = m.longest_gap_d.median()
    chk = day[day.date.isin([pd.Timestamp(2026, 8, 12), pd.Timestamp(2026, 8, 24)])]
    valid = len(chk) == 2 and bool(chk.clear.all())
    verdict = "worth building" if (p >= 0.20 and lg <= 21) else ("kill" if (p < 0.10 or lg > 45) else "undecided")
    summ = {"looks": int(m.looks.sum()), "clear": int(m.clear.sum()), "p": round(float(p), 3), "median_longest_gap_d": float(lg),
            "longest_gap_range": [int(m.longest_gap_d.min()), int(m.longest_gap_d.max())],
            "oct_p": round(float(m.oct_clear.sum() / max(1, m.oct_looks.sum())), 3), "oct_looks": int(m.oct_looks.sum()),
            "validity_check_dates_found": len(chk), "validity_check_passed": valid, "verdict_if_valid": verdict,
            "run_utc": dt.datetime.utcnow().isoformat(timespec="seconds")}
    json.dump(summ, open(OUT + "clearview_summary.json", "w"), indent=1)
    print(json.dumps(summ, indent=1))
    print(chk.to_string(index=False))
