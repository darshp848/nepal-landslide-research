"""How the rows of the slope that failed on 26 August 2026 would have looked on 25 August 2026. Usage: python asof.py [catalogue folder]
View A: only results already published by then. View B: what the same two methods would have given on data already public by then.
The NISAR screen is rerun on the four pairs that were in the public archive by 24 August, with the rule its author published
(anomaly at least 0.5 m and 4 times the local scatter, residual coherence at least 0.75, in at least 2 pairs, at least 10 joined pixels)."""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer
from rasterio.features import geometry_mask
from scipy import ndimage as ndi

import build as B

F = sys.argv[1] if len(sys.argv) > 1 else "../"
DAY = "2026-08-25"
K = B.K


def lmean(a, w):
    k = np.isfinite(a).astype("float64")
    s, c = ndi.uniform_filter(np.nan_to_num(a).astype("float64"), w), ndi.uniform_filter(k, w)
    return np.where(c > .15, s / np.maximum(c, 1e-6), np.nan)


def hits(p):
    with rasterio.open(p) as s:
        e, n, _ = s.read().astype("float64")
        T = s.transform
    mag = np.hypot(e, n)
    an = mag - lmean(mag, 41)
    z = an / np.maximum(lmean(np.abs(an), 41), .05)
    a, b = e - lmean(e, 41), n - lmean(n, 41)
    m = np.maximum(np.hypot(a, b), 1e-9)
    ok = ndi.uniform_filter(np.isfinite(m).astype("float64"), 5) > .5
    R = np.where(ok, np.hypot(lmean(a / m, 5), lmean(b / m, 5)), np.nan)
    with np.errstate(invalid="ignore"):
        return (z >= 4) & (an >= .5) & (R >= .75), T


u = pd.read_csv(F + "units.csv", keep_default_na=False, na_values=[""], low_memory=False)
o = pd.read_csv(F + "observations.csv", keep_default_na=False, na_values=[""], low_memory=False)
for c in ("unit_id", "data_public_on", "result_public_on", "platform"):
    o[c] = o[c].fillna("")
scar = json.load(open(F + "build_summary.json"))["scar_units"]
w, best = (u.n_passes_well_s1 + u.n_passes_well_nisar).to_numpy(), u.best_pass_share_well.to_numpy()
A = B.status(u.unit_id, o, w, best, DAY, "result_public_on")

# the screen on the 6 km box around the slope: once with all five pairs (compare with the published raster), once with four
f = sorted(glob.glob(K + "meena/fields/offsets_*.tif"))
h = [hits(p) for p in f]
T = h[0][1]
n5, n4 = sum(x[0].astype(int) for x in h), sum(x[0].astype(int) for x in h[:4])
i, j = np.mgrid[:n5.shape[0], :n5.shape[1]]
x, y = B.UT.transform(T.c + (j + .5) * T.a, T.f + (i + .5) * T.e)
with rasterio.open(K + "meena/rasters/n_epochs_flagged.tif") as s:
    r, c = ((s.transform.f - y) // 80).astype(int), ((x - s.transform.c) // 80).astype(int)
    pub_all = s.read(1)
    TP = s.transform
pub = pub_all[r, c]
import geopandas as gpd
sc = gpd.read_file(B.D + "source_refined.geojson").to_crs(4326)
sm = geometry_mask(sc[sc.zone == "scar"].geometry, n5.shape, T, invert=True)
lab = np.load(K + "units.npz")
L, names = lab["lab"], list(lab["names"])
ri, ci = ((B.U.BOX[3] - y) // 30).astype(int), ((x - B.U.BOX[0]) // 30).astype(int)
ul = L[ri, ci]


def zone(n):
    q, k = ndi.label(n >= 2, np.ones((3, 3)))
    size = np.bincount(q.ravel())
    good = (q > 0) & (size[q] >= 10)
    here = np.isin(q, np.unique(q[good & sm])) & good             # whole zones that touch the failed slope
    px = 78.0 * 79.8 / 1e6                                        # km2 of one offset pixel in this box
    c = np.bincount(ul[here], minlength=len(names) + 1)           # the catalogue's own rule: 0.02 km2, or a quarter of the zone
    return good, sorted(names[a - 1] for a in np.nonzero(c)[0] if a and names[a - 1] in scar and (c[a] * px >= .02 or c[a] >= .25 * here.sum())), int((good & sm).sum())


g5, u5, k5 = zone(n5)
g4, u4, k4 = zone(n4)
g3, u3, k3 = zone(sum(x[0].astype(int) for x in h[:3]))       # the three pairs public by 16 August
bx = (x > 0)
rep = dict(day=DAY, scar_pixels_80m=int(sm.sum()), my_rerun_5_pairs_scar_pixels=k5, published_5_pairs_scar_pixels=int(((pub >= 2) & sm).sum()), agreement_with_published_box=round(float(((n5 >= 2) == (pub >= 2)).mean()), 4),
           flagged_in_box_mine=int((n5 >= 2).sum()), flagged_in_box_published=int((pub >= 2).sum()), flagged_in_both=int(((n5 >= 2) & (pub >= 2)).sum()), rerun_4_pairs_scar_pixels=k4, scar_units_flagged_with_4_pairs=u4, rerun_3_pairs_scar_pixels=k3, scar_units_flagged_with_3_pairs_public_by_16_aug=u3, hits_per_pair_on_scar=[int((a[0] & sm).sum()) for a in h])
# how many other units the same four pairs would flag: at least those flagged in 3 or more of 5 pairs, at most all flagged in 2 or more
X0, X1 = B.U.BOX[0], B.U.BOX[2]
rr, cc = np.nonzero(pub_all >= 2)
for lo, nm in ((3, "at_least"), (2, "at_most")):
    q, k = ndi.label(pub_all >= lo, np.ones((3, 3)))
    size = np.bincount(q.ravel())
    good = (q > 0) & (size[q] >= 10)
    a, b = np.nonzero(good)
    X, Y = TP.c + 80 * (b + .5), TP.f - 80 * (a + .5)
    m = (X > X0) & (X < X1) & (Y > B.U.BOX[1]) & (Y < B.U.BOX[3])
    v = L[((B.U.BOX[3] - Y[m]) // 30).astype(int), ((X[m] - X0) // 30).astype(int)]
    ct = pd.Series(v[v > 0]).value_counts()
    rep[f"zones_in_window_{nm}"] = int(len(np.unique(q[a[m], b[m]])))
    rep[f"units_flagged_{nm}"] = int((ct >= 3).sum())                    # three 80 m pixels, about 0.02 km2
# View B: InSAR result as it stands (its data were public by then); the NISAR rows of the scar replaced by the four-pair rerun
oB = o[(o.source_id.isin(["own_insar_2015_2025", "own_radar_2026"])) & (o.data_public_on <= DAY)].copy()
add = o[o.unit_id.isin(u4)].drop_duplicates("unit_id").copy()
add = add.assign(source_id="meena_2026", source_ref="screen rerun, 4 pairs", result="motion", platform="NISAR", detection_limit=.5, value_unit="m per pair", start="2026-06-20", end="2026-08-19", data_public_on="2026-08-24")
bB = B.status(u.unit_id, pd.concat([oB, add]), w, best, DAY, "data_public_on")
q = u.unit_id.isin(scar)
base = ["unit_id", "lon", "lat", "area_km2", "surface_class", "best_pass", "best_pass_share_well", "n_passes_well_s1", "n_passes_well_nisar", "insar_measurable_share", "gorkha2015_landslide_sources", "path_settlement_name", "path_settlement_km", "travel_min_fast", "travel_min_slow", "people_within_10km_downstream", "path_river_km"]
obt = pd.read_csv(F + "observability.csv", keep_default_na=False)
lp = obt[obt.state.isin(["well", "poorly"])].groupby("unit_id").last_seen_public_before_event.max()
out = []
for v, S in (("A: results published by 25 Aug 2026", A), ("B: same methods on data public by 25 Aug 2026", bB), ("C: catalogue today", u)):
    t = u.loc[q, base].copy()
    t.insert(0, "view", v)
    t["last_radar_image_public"] = t.unit_id.map(lp) if v[0] != "C" else u.loc[q, "last_seen"]
    for k in ("status", "status_reason", "status_limit", "status_period_start", "status_period_end"):
        t[k] = S.loc[q.to_numpy(), k].fillna("").to_numpy()
    out.append(t)
pd.concat(out).to_csv(F + "lookup_26aug.csv", index=False)
rep["status_all_units_view_A"] = A.status.value_counts().to_dict()
vis = (u.n_passes_well_s1 + u.n_passes_well_nisar > 0)
rep["units_visible_not_examined_view_A"] = int((A.status == "not_yet_examined").sum())
json.dump(rep, open(F + "lookup_26aug_summary.json", "w"), indent=1)
print(json.dumps(rep, indent=1))
print(pd.concat(out)[["view", "unit_id", "status", "status_reason", "status_limit", "last_radar_image_public"]].to_string())
