"""Build the catalogue tables from frozen inputs: units, observability (unit x pass), observations and sources.
Nothing here reads the network. Same inputs give the same IDs and values. Usage: python build.py [out_folder]"""
import json
import os
import sys

import geopandas as gpd
import numba as nb
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import rasterio
import shapely
from pyproj import Transformer
from rasterio.features import geometry_mask, rasterize, shapes
from scipy import ndimage as ndi

import units as U

D, K = U.D, U.K
PK = os.environ.get("CAT_PACKET", "./work/packet_cat/")
AS_OF = "2026-12-23"
VERSION = "0.1.0"
T30 = rasterio.transform.from_origin(U.BOX[0], U.BOX[3], 30, 30)
UT = Transformer.from_crs(4326, 32645, always_xy=True)
LLT = Transformer.from_crs(32645, 4326, always_xy=True)
WELL = 0.5                 # a pass sees a unit well when at least half of its pixels are well seen
IMAGED = 0.25              # and poorly when at least a quarter is imaged
SCAR_XY = (355425.0, 3130079.0)
HALF_INSAR = 20000.0       # the InSAR search window: 20 km either side of the scar (inferred from the packet; see check_window)
COVER = (0.78, 0.64, 0.41)  # published share of steep high ground: measurable, limit <= 5, limit <= 3 cm/yr
SPEED = (48.0, 20.0, 10.0)  # m/s: mean speed of the 26 Aug 2026 flow; middle; ordinary debris flow
PASSES = ["S1_85A", "S1_12A", "S1_158A", "S1_19D", "S1_121D", "NI_98A", "NI_26A", "NI_170A", "NI_48D", "NI_149D"]
AN = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]


def share(lab, m, n):
    return np.bincount(lab.ravel(), weights=m.ravel().astype("float64"), minlength=n + 1)[1:] / np.maximum(np.bincount(lab.ravel(), minlength=n + 1)[1:], 1)


def rgi_mask(shape):
    out = np.zeros(shape, bool)
    box = shapely.box(84.3, 27.6, 86.7, 28.9)
    for r in ("13_central_asia", "14_south_asia_west", "15_south_asia_east"):
        p = f"zip://{K}RGI2000-v7.0-G-{r}.zip"
        g = gpd.read_file(p, bbox=box)
        if len(g):
            out |= geometry_mask(g.to_crs(32645).geometry, shape, T30, invert=True)
    return out


def coherent_share(frame, X, Y):
    """Share of sampled pairs in which the pixel was coherent, brought to the 30 m grid (nearest)."""
    z = np.load(K + f"cc_{frame}.npz")
    lon, lat = LLT.transform(X, Y)
    a, _, c, _, e, f = z["T"]
    j, i = ((lon - c) / a).astype(int), ((lat - f) / e).astype(int)
    q = (z["good"] / float(z["n"])).astype("float32")
    ok = (i >= 0) & (j >= 0) & (i < q.shape[0]) & (j < q.shape[1])
    return np.where(ok, q[i.clip(0, q.shape[0] - 1), j.clip(0, q.shape[1] - 1)], 0)


@nb.njit(cache=True)
def downstream(rc, order, mark, W):
    """Path length (m) from each cell down the flow line to the first marked cell, and that cell's index."""
    n = rc.size
    d = np.full(n, np.inf, np.float32)
    hit = np.full(n, -1, np.int32)
    for k in range(n - 1, -1, -1):
        i = order[k]
        if mark[i]:
            d[i], hit[i] = 0, i
        elif rc[i] >= 0:
            j = rc[i]
            s = 30.0 if (i // W == j // W or i % W == j % W) else 42.42640687
            d[i], hit[i] = d[j] + s, hit[j]
    return d, hit


def near_channel(cells, z, rad, up=30.0):
    """Mark ground within rad metres of the given cells and no more than `up` metres below them (so the flow could reach them)."""
    e = np.where(cells, z, np.inf).astype("float32")
    r = int(np.ceil(rad / 30))
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    low = ndi.minimum_filter(e, footprint=(yy ** 2 + xx ** 2) * 900 <= rad ** 2)
    return low <= z + up


def exposure_layers(F):
    """Marks on the full elevation model: settlements, roads, bridges, hydropower, lakes, and the river network."""
    H, W = F["shape"]
    T = rasterio.Affine(*F["T"])
    with rasterio.open(D + "dem30.tif") as s:
        z = s.read(1)

    def rd(n):
        t = pq.read_table(K + f"ov_{n}.parquet")
        d = t.drop([c for c in ("bbox", "geometry") if c in t.schema.names]).to_pandas()
        return d, shapely.transform(shapely.from_wkb(t["geometry"].to_numpy(zero_copy_only=False)), lambda a: np.c_[UT.transform(a[:, 0], a[:, 1])])
    inside = lambda x, y: (x > T.c) & (x < T.c + W * 30) & (y < T.f) & (y > T.f - H * 30)
    rc = lambda x, y: (((T.f - y) // 30).astype(int), ((x - T.c) // 30).astype(int))
    b, bg = rd("building")
    c = shapely.centroid(bg)
    x, y = shapely.get_x(c), shapely.get_y(c)
    m = inside(x, y)
    cnt = np.zeros((H, W), "int32")
    np.add.at(cnt, rc(x[m], y[m]), 1)
    near = ndi.uniform_filter(cnt.astype("float64"), 5, mode="constant") * 25
    settled = (cnt > 0) & (near >= 4.5)                                  # five or more buildings within a 150 m square
    dv, dg = rd("division")
    pl = dv.subtype.isin(["locality", "neighborhood"]).to_numpy()
    px, py = shapely.get_x(dg), shapely.get_y(dg)
    m = pl & inside(px, py)
    place = np.zeros((H, W), bool)
    place[rc(px[m], py[m])] = True
    names = dv.names.map(lambda n: (dict(n["common"] or []).get("en") if n and n.get("common") is not None else None) or (n or {}).get("primary") or "").to_numpy()
    mark = {"settlement": near_channel(settled, z, 100) | near_channel(place, z, 250)}
    f, fg = rd("infrastructure")
    s, sg = rd("segment")
    w, wg = rd("water")

    def lines(g, at=True):
        return rasterize(((i, 1) for i in g), (H, W), transform=T, fill=0, all_touched=at, dtype="uint8").astype(bool)
    road = s["class"].isin(["motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "living_street", "track", "service"]).to_numpy()
    mark["road"] = near_channel(lines(sg[road]), z, 60)
    mark["bridge"] = near_channel(lines(fg[(f.subtype == "bridge").to_numpy()]), z, 60)
    mark["hydropower"] = near_channel(lines(fg[(((f.subtype == "power") & f["class"].isin(["plant", "generator"])) | ((f.subtype == "water") & f["class"].isin(["dam", "weir"]))).to_numpy()]), z, 150)
    poly = np.isin(shapely.get_type_id(wg), (3, 6)) & w["class"].isin(["lake", "water", "pond", "reservoir"]).to_numpy() & (shapely.area(wg) >= 1e4)
    lake = lines(wg[poly], at=False)
    mark["lake"] = lake
    mark["river"] = F["acc"].reshape(H, W) * 9e-4 >= 10.0
    return z, mark, near, settled | place, (px[m], py[m], names[m]), dict(buildings=int(cnt.sum()), settled_cells=int(settled.sum()), places=int(m.sum()), lakes=int(poly.sum()))


def travel(d):
    return [d / v / 60 for v in SPEED]


def pass_table(lab, n, xy):
    """Unit x pass: shares, state, last acquisition over the unit's anchor, and delay until public."""
    with rasterio.open(D + "visibility_class.tif") as s:
        code, nm = s.read(), list(s.descriptions)
    with rasterio.open(D + "downslope_sensitivity_x100.tif") as s:
        sens = s.read()
    P = pd.read_csv(K + "passes.csv", parse_dates=["start", "end", "insert"])
    P["end"], P["insert"] = P["end"].dt.tz_localize(None), P["insert"].dt.tz_localize(None)
    lon, lat = LLT.transform(xy[:, 0], xy[:, 1])
    pts = shapely.points(lon, lat)
    rows, union = [], np.zeros(lab.shape, bool)
    for p in PASSES:
        k = nm.index(p)
        c = code[k]
        trk = p.split("_")[1]
        plat = "Sentinel-1" if p.startswith("S1") else "NISAR"
        q = {a: share(lab, c == i, n) for i, a in enumerate(("outside", "shadow", "layover", "poor"))}
        well = share(lab, c >= 4, n)
        union |= c >= 4
        img = well + q["poor"]
        state = np.where(q["outside"] > 0.5, "outside_swath", np.where(well >= WELL, "well", np.where(img >= IMAGED, "poorly", "not_at_all")))
        ms = share(lab, np.where(c >= 3, np.abs(sens[k]) / 100.0, 0), n) / np.maximum(img, 1e-9)
        a = P[(P.platform == plat) & (P.track == trk) & (P.collection.str.contains("SLC"))]
        # one row per acquisition: the first time it was published, not later reprocessing
        a = a.assign(day=a.end.dt.strftime("%Y-%m-%d"), frame=a.name.str.extract(r"_\d{3}_[AD]_(\d{3})_")[0].fillna(""))
        last, last25 = np.full(n, "", object), np.full(n, "", object)
        for g in a.sort_values("end").itertuples():
            h = shapely.contains(shapely.Polygon(json.loads(g.ring)), pts)
            last[h] = g.day
            if g.insert < pd.Timestamp("2026-08-26"):
                last25[h] = g.day
        f = a.sort_values("insert").drop_duplicates(["day", "frame"] if plat == "NISAR" else ["name"])
        f = f[f.end >= "2026-07-20"]                               # NISAR public release began 20 July 2026
        dl = (f["insert"] - f["end"]).dt.total_seconds() / 86400
        see = np.isin(state, ["well", "poorly"])
        rows.append(pd.DataFrame(dict(platform=plat, track=trk, look="east" if (p[-1] == "A") == (plat == "Sentinel-1") else "west", state=state, share_well=well, share_poor=q["poor"], share_shadow=q["shadow"], share_layover=q["layover"], share_outside=q["outside"],
                                      mean_abs_sensitivity=np.where(img > 0.01, ms, np.nan), last_seen=np.where(see, last, ""), last_seen_public_before_event=np.where(see, last25, ""),
                                      delay_days_median=round(dl.median(), 1) if len(dl) else np.nan, delay_days_max=round(dl.max(), 1) if len(dl) else np.nan, n_acquisitions_since_20jul=len(dl), idx=np.arange(1, n + 1))))
    return pd.concat(rows), code, sens, nm, share(lab, union, n)


def insar_limits(code, sens, nm, X, Y, z, slope, ice):
    """Per-pixel InSAR limit class (0 not measurable, 1 above 5, 2 at most 5, 3 at most 3 cm/yr), per track and combined.
    The share of coherent pairs is turned into classes by matching the coverage the InSAR report publishes for steep high ground."""
    win = (np.abs(X - SCAR_XY[0]) <= HALF_INSAR) & (np.abs(Y - SCAR_XY[1]) <= HALF_INSAR)
    fr = {}
    for t, f in (("19D", "019D"), ("121D", "121D"), ("85A", "085A")):
        k = nm.index("S1_" + t)
        fr[t] = np.where((code[k] >= 3) & (np.abs(sens[k]) >= 30), coherent_share(f, X, Y), 0)
    best = np.maximum(np.maximum(fr["19D"], fr["121D"]), fr["85A"])
    dom = win & (slope > 30) & (z > 4000)
    q = [float(np.quantile(best[dom], 1 - c)) for c in COVER]
    q[0] = max(q[0], 1e-6)
    cls = lambda a: (a >= q[0]).astype("uint8") + (a >= q[1]) + (a >= q[2])
    c = cls(best)
    chk = {"steep_high_km2_in_window": round(float(dom.sum() * 9e-4), 1), "thresholds_share_of_pairs": [round(i, 3) for i in q], "usable_by_geometry": round(float((best[dom] > 0).mean() * 100), 1), **{f"measurable_{t}_alone": round(float((a[dom] >= q[0]).mean() * 100), 1) for t, a in fr.items()},
           **{f"{k}_{n}": round(float((c[dom & m] >= j).mean() * 100), 1) for k, m in (("all", dom), ("off_glacier", ~ice), ("on_glacier", ice)) for j, n in ((1, "measurable"), (2, "limit5"), (3, "limit3"))}}
    return c, {t: cls(a) for t, a in fr.items()}, win, chk


SOURCES = [
    dict(source_id="own_insar_2015_2025", title="InSAR 2014-2025 search, frozen rule (packet: insar_summary.md, insar_flagged_clusters.csv)", doi_or_url="packet, not yet published", licence="project data; contains modified Copernicus Sentinel data 2014-2025, processed by COMET LiCSAR", version="24 Dec 2026", data_public_on="2026-07-22", result_public_on="", note="Data date: folder date shown by the LiCSAR server for the pair files, an upper bound. The result itself is unpublished."),
    dict(source_id="meena_2026", title="Meena, NISAR offsets measure pre-failure motion but do not single out the Bhote Koshi avalanche source: data and code", doi_or_url="https://doi.org/10.5281/zenodo.22730419", licence="CC BY 4.0", version="1.0.0", data_public_on="2026-08-24", result_public_on="2026-10-07", note="Four of its five NISAR pairs were in the public archive by 24 Aug 2026, the fifth on 3 Sep. Preprint."),
    dict(source_id="icimod_2026", title="ICIMOD synthesis of the Gyirong-Rasuwa disaster (press release)", doi_or_url="https://www.icimod.org/press-releases/second-major-himalayan-flood-in-seven-weeks-raises-new-questions-about-mountain-risk/", licence="facts quoted, no data reused", version="13 Oct 2026", data_public_on="2026-08-25", result_public_on="2026-10-13", note="No error estimate or sign convention given in the release."),
    dict(source_id="szabo_weltsch_2026", title="Szabo and Weltsch, Observability, Retrospective Detection and Alert Burden of Satellite Precursor Channels", doi_or_url="https://doi.org/10.3390/rs18234099", licence="CC BY", version="27 Nov 2026", data_public_on="2026-08-25", result_public_on="2026-11-27", note="Values read from an automatic summary of the first half of the paper; check before reuse."),
    dict(source_id="own_radar_2026", title="Radar track: offset tracking on Sentinel-1 RTC (radar.md)", doi_or_url="project report, not published", licence="project data; contains modified Copernicus Sentinel data 2026", version="23 Dec 2026", data_public_on="2026-08-25", result_public_on="", note="Noise floor from 248 control discs."),
    dict(source_id="cat_visibility", title="Radar track: layover, shadow and sensitivity from Copernicus DEM GLO-30", doi_or_url="project report, not published", licence="Copernicus DEM licence, (c) DLR e.V. 2010-2014 and (c) Airbus Defence and Space GmbH 2014-2018", version="23 Dec 2026", data_public_on="", result_public_on="", note="Agreement with real scenes only fair (kappa 0.22-0.28)."),
    dict(source_id="cmr_asf", title="Acquisition and archive dates from NASA CMR for ASF DAAC products", doi_or_url="https://cmr.earthdata.nasa.gov/search/", licence="open", version="queried 23-24 Dec 2026", data_public_on="", result_public_on="", note="Delay = archive insert time minus end of acquisition."),
    dict(source_id="rgi7", title="Randolph Glacier Inventory 7.0", doi_or_url="https://doi.org/10.5067/f6jmovy5navz", licence="CC BY 4.0", version="7.0", data_public_on="", result_public_on="", note="Outlines describe about the year 2000."),
    dict(source_id="worldcover2021", title="ESA WorldCover 10 m 2021 v200", doi_or_url="https://doi.org/10.5281/zenodo.7254221", licence="CC BY 4.0", version="v200", data_public_on="", result_public_on="", note=""),
    dict(source_id="overture", title="Overture Maps: buildings, places, roads, infrastructure, water (mainly OpenStreetMap)", doi_or_url="https://overturemaps.org", licence="ODbL 1.0, (c) OpenStreetMap contributors and Overture Maps Foundation", version="2026-12-16.0", data_public_on="", result_public_on="", note="Buildings are mapped less completely in China than in Nepal."),
    dict(source_id="roback2017", title="Roback et al., Map data of landslides triggered by the 25 April 2015 Gorkha earthquake", doi_or_url="https://doi.org/10.5066/F7DZ06F9", licence="USGS, public domain", version="2017", data_public_on="", result_public_on="2017-02-09", note="Has its own map of areas that could not be seen."),
]


def observations(lab, n, ids, win, clim, state98, share98, state19):
    """One row per measurement. Disagreeing sources stay side by side."""
    O = []
    base = dict(direction="", uncertainty_kind="not_stated", uncertainty_low=np.nan, uncertainty_high=np.nan, detection_limit=np.nan, note="")

    def add(**k):
        O.append({**base, **k})
    # (1) InSAR clusters: two rates each, because the rule was applied to two sets of pairs
    c = pd.read_csv(PK + "insar_flagged_clusters.csv")
    x, y = UT.transform(c.lon.to_numpy(), c.lat.to_numpy())
    dist, (ir, ic) = ndi.distance_transform_edt(lab == 0, return_indices=True)
    k5 = share(lab, clim >= 2, n)
    k1 = share(lab, clim >= 1, n)
    hit = set()
    nrev = 0
    for i, r in enumerate(c.itertuples()):
        a, b = int((U.BOX[3] - y[i]) // 30), int((x[i] - U.BOX[0]) // 30)
        rad = np.sqrt(r.area_km2 * 1e6 / np.pi) + 60                       # the cluster's own radius plus two pixels
        u = lab[ir[a, b], ic[a, b]] if dist[a, b] * 30 <= rad else 0
        rev = r.sign == "reversed"
        nrev += rev
        tag = f"reversed-{nrev}" if rev else f"cluster-{int(r.rank)}"
        for v, t, m in ((r.rate_A, r.tierA, "all pairs up to 96 days"), (r.rate_C, r.tierC, "pairs up to 24 days")):
            if np.isnan(v):
                continue
            ok = (not rev) and t in (True, "True")
            add(unit=u, source_id="own_insar_2015_2025", source_ref=tag, quantity="velocity", value=-v if rev else v, value_unit="cm/yr", sign_convention="positive = downslope", direction="slope_parallel", start="2015-01-01", end="2025-02-18", detection_limit=2.0 if m.startswith("all") else 3.0,
                result="reversed_sign_check" if rev else ("motion" if ok else "motion_below_rule"), sensor_kind="sar_insar", platform="Sentinel-1", track="121D+19D+85A", method="small-baseline InSAR, " + m, spatial_support=f"cluster of {r.pixels} pixels, {r.area_km2} km2", processing_version="frozen rule 24 Dec 2026",
                note=("Apparent uphill motion: false by construction, kept to show the noise level. Not used for status." if rev else "About a quarter of the 27 clusters may be noise. " + ("Rates above 5 cm/yr can be ambiguous in 96-day pairs. " if v > 5 and m.startswith("all") else "") + ("" if ok else "This set of pairs alone did not pass the rule.")) + ("" if u else " Outside catalogue ground."))
            if ok and u:
                hit.add(u)
    # (2) InSAR looks that found nothing, or could not measure
    inw = share(lab, win, n) >= 0.5
    k3 = share(lab, clim >= 3, n)
    for u in np.nonzero(inw)[0] + 1:
        if u in hit:
            continue
        lim = 3.0 if k3[u - 1] >= 0.5 else (5.0 if k5[u - 1] >= 0.5 else np.nan)
        add(unit=u, source_id="own_insar_2015_2025", source_ref="no cluster", quantity="velocity", value=np.nan, value_unit="cm/yr", sign_convention="positive = downslope", direction="slope_parallel", start="2015-01-01", end="2025-02-18", detection_limit=lim, result="no_motion_above_limit" if lim == lim else "not_measurable", sensor_kind="sar_insar", platform="Sentinel-1",
            track="121D+19D+85A", method="small-baseline InSAR, frozen rule", spatial_support=f"{100 * k1[u - 1]:.0f} % of the unit measurable, {100 * k5[u - 1]:.0f} % at 5 cm/yr", processing_version="frozen rule 24 Dec 2026", note="Measurable share estimated here from open coherence maps, matched to the coverage the InSAR report gives.")
    # (3) NISAR motion zones
    g = gpd.read_file(K + "meena/inventory/candidates_attributed.gpkg")
    zones = 0
    seen = set()
    for i, r in g.iterrows():
        if not r.geometry.intersects(shapely.box(*U.BOX)):
            continue
        m = geometry_mask([r.geometry], lab.shape, T30, invert=True)
        if not m.any():
            continue
        zones += 1
        ct = np.bincount(lab[m], minlength=n + 1)
        us = [u for u in np.nonzero(ct)[0] if u and (ct[u] * 9e-4 >= 0.02 or ct[u] >= 0.25 * m.sum())]
        for u in us or [0]:
            add(unit=u, source_id="meena_2026", source_ref=f"zone at {r.lon:.5f}E {r.lat:.5f}N", quantity="displacement", value=round(float(r.res_mag_m), 2), value_unit="m per flagged pair (12 or 24 days)", sign_convention=f"magnitude; direction {r.disp_az:.0f} deg, {r.d_downslope:.0f} deg from downslope", direction="horizontal", start="2026-06-20", end="2026-08-31", detection_limit=0.5,
                result="motion" if r.quality else "motion_failed_direction_check", sensor_kind="sar_offset_tracking", platform="NISAR", track="98A", method="GOFF pixel offsets, blind screen, at least 2 of 5 pairs", spatial_support=f"zone of {r.area_km2} km2, {100 * ct[u] / m.sum():.0f} % of it in this unit", processing_version="v1.0.0",
                note=("On a mapped glacier. " if r.glacier else f"Off mapped glaciers by {r.d_glac_m:.0f} m. ") + f"Flagged in {int(r.n_epochs)} of 5 pairs." + ("" if u else " Outside catalogue ground."))
            if u and r.quality:
                seen.add(u)
    for u in range(1, n + 1):
        if u in seen or state98[u - 1] == "outside_swath":
            continue
        add(unit=u, source_id="meena_2026", source_ref="no zone", quantity="displacement", value=np.nan, value_unit="m per pair", sign_convention="", direction="horizontal", start="2026-06-20", end="2026-08-31", detection_limit=0.5, result="no_detection_coverage_unknown", sensor_kind="sar_offset_tracking", platform="NISAR", track="98A", method="GOFF pixel offsets, blind screen, at least 2 of 5 pairs",
            spatial_support=f"{100 * share98[u - 1]:.0f} % of the unit well seen by this pass", processing_version="v1.0.0", note="The record gives no map of where the screen had valid data, so this is not a finding of no motion.")
    # (4) the slope that failed on 26 August 2026: every source found, side by side
    s = gpd.read_file(D + "source_refined.geojson").to_crs(32645)
    m = geometry_mask(s[s.zone == "scar"].geometry, lab.shape, T30, invert=True)
    ct = np.bincount(lab[m], minlength=n + 1)
    scar = [int(u) for u in np.nonzero(ct)[0] if u and ct[u] >= 0.5 * np.bincount(lab.ravel(), minlength=n + 1)[u] or (u and ct[u] >= 0.05 * m.sum())]
    R = dict(sensor_kind="sar_insar", platform="Sentinel-1", processing_version="", quantity="displacement")
    F = [dict(source_id="own_insar_2015_2025", source_ref="scar mean", value=1.3, value_unit="cm/yr", quantity="velocity", sign_convention="positive = downslope", direction="slope_parallel", start="2015-01-01", end="2024-12-31", uncertainty_kind="std", uncertainty_low=1.0, uncertainty_high=1.6, detection_limit=3.0, result="motion_below_rule", track="121D+19D", method="small-baseline InSAR, scar average",
              note="Found only after looking at the slope. Below the search rule, so it does not count as a detection. 44 % of the scar measurable."),
         dict(source_id="icimod_2026", source_ref="press release", value=40, value_unit="cm", sign_convention="line of sight; sign not stated", direction="line_of_sight", start="2026-07-07", end="2026-08-24", result="motion_disputed", track="descending", method="InSAR, processing not described", note="'Up to' value, no error estimate."),
         dict(source_id="szabo_weltsch_2026", source_ref="track 19, 40 m", value=-0.68, value_unit="cm", sign_convention="positive = away from the sensor", direction="line_of_sight", start="2026-07-07", end="2026-08-24", result="motion_disputed", track="19D", method="burst InSAR, SBAS", note="Estimators spread up to +3.17 cm; no formal error. About a tenth or less of ICIMOD's value."),
         dict(source_id="szabo_weltsch_2026", source_ref="track 98", value=-0.31, value_unit="cm", sign_convention="positive = away from the sensor", direction="line_of_sight", start="2026-07-26", end="2026-08-19", result="motion_disputed", platform="NISAR", track="98A", method="InSAR (provisional products)", note="0.62 cm from the wrapped phase. ICIMOD is quoted as giving about 30 cm for the same pair."),
         dict(source_id="own_radar_2026", source_ref="19D pair", value=1.05, value_unit="m", sign_convention="north component; east -0.10 m", direction="horizontal", start="2026-07-07", end="2026-08-24", uncertainty_kind="std", uncertainty_low=0.54, uncertainty_high=1.56, detection_limit=1.5, result="no_motion_above_limit", sensor_kind="sar_offset_tracking", track="19D", method="amplitude offsets, 640 m chips", note="Under the rule of three times the noise floor.")]
    for a, b, v, ok, pub in (("2026-06-20", "2026-07-02", 0.99, 1, "2026-08-12"), ("2026-07-02", "2026-07-14", 0.54, 0, "2026-08-13"), ("2026-07-14", "2026-07-26", 0.30, 0, "2026-08-16"), ("2026-07-26", "2026-08-19", 0.96, 1, "2026-08-24")):
        F.append(dict(source_id="meena_2026", source_ref=f"crown {a}", value=v, value_unit="m", sign_convention="magnitude, direction about 278 deg", direction="horizontal", start=a, end=b, detection_limit=0.5, result="motion" if ok else "motion_unresolved", sensor_kind="sar_offset_tracking", platform="NISAR", track="98A", method="GOFF pixel offsets at the crown", data_public_on=pub, note="Glacier ice at the crown. " + ("Resolved" if ok else "Not resolved") + " against the background by the source's own test."))
    yy, xx = np.mgrid[:lab.shape[0], :lab.shape[1]]
    lo, la = LLT.transform(U.BOX[0] + 15 + 30.0 * xx, U.BOX[3] - 15 - 30.0 * yy)
    crown = share(lab, (lo > 85.5245) & (lo < 85.5400) & (la > 28.2847) & (la < 28.2970), n)   # the box the source averages over
    for u in scar:
        for f in F:
            if f["source_ref"].startswith("crown") and crown[u - 1] < 0.5:
                continue                                       # those values describe the top of the slope only
            if f["source_id"] == "own_radar_2026" and state19[u - 1] != "well":
                f = {**f, "result": "not_measurable", "note": "This pass does not see half of the unit well, so the result says nothing about it."}
            add(**{**R, **f, "unit": u, "spatial_support": ("box of 1.5 x 1.4 km around the crown" if f["source_ref"].startswith("crown") else "whole failed slope") + f"; this unit holds {100 * ct[u] / m.sum():.0f} % of the scar"})
    o = pd.DataFrame(O)
    o["unit_id"] = [ids[u - 1] if u else "" for u in o.unit]
    S = pd.DataFrame(SOURCES).set_index("source_id")
    dp = o.source_id.map(S.data_public_on)
    o["data_public_on"] = o["data_public_on"].where(o["data_public_on"].notna(), dp) if "data_public_on" in o else dp
    two = (o.source_id == "meena_2026") & o.note.str.contains("Flagged in 2 of 5")
    o.loc[two, "data_public_on"] = "2026-09-03"
    o["result_public_on"] = o.source_id.map(S.result_public_on)
    o["licence"] = o.source_id.map(S.licence)
    o["recorded_on"], o["recorded_by"] = AS_OF, "Claude (AI) for the catalogue prototype"
    o = o.sort_values(["unit_id", "source_id", "start", "source_ref", "method"], kind="stable").reset_index(drop=True)
    o["obs_id"] = [f"OB-{i + 1:06d}" for i in range(len(o))]
    cols = ["obs_id", "unit_id", "source_id", "source_ref", "quantity", "value", "value_unit", "sign_convention", "direction", "start", "end", "uncertainty_kind", "uncertainty_low", "uncertainty_high", "detection_limit", "result", "sensor_kind", "platform", "track", "method", "spatial_support", "processing_version",
            "data_public_on", "result_public_on", "licence", "recorded_on", "recorded_by", "note"]
    return o[cols], scar, zones


def status(ids, obs, seen_by, best, asof=None, basis="data_public_on"):
    """The four allowed states. asof + basis give the catalogue as it could have looked on an earlier day."""
    o = obs[obs.unit_id != ""]
    if asof:
        o = o[(o[basis] != "") & (o[basis] <= asof)]
    mv = o[o.result == "motion"].groupby("unit_id")
    nm = o[o.result == "no_motion_above_limit"].groupby("unit_id")
    mvd, nmd = {k: v for k, v in mv}, {k: v for k, v in nm}
    cov = set(o[o.result == "no_detection_coverage_unknown"].unit_id)
    bad = set(o[o.result == "not_measurable"].unit_id)
    out = []
    for u, w, b in zip(ids, seen_by, best):
        if u in mvd:
            v = mvd[u]
            s = "+".join(sorted(set(v.platform)))
            n = nmd.get(u)
            dis = n is not None
            out.append(("moving", f"motion above the rule in {len(v)} measurement(s) from {s}", " | ".join(sorted({f"{d:g} {q}" for d, q in zip(v.detection_limit, v.value_unit)})), v.start.min(), v.end.max(), dis))
        elif u in nmd:
            v = nmd[u]
            out.append(("no_motion_above_limit", "examined, nothing above the limit", " | ".join(sorted({f"{d:g} {q}" for d, q in zip(v.detection_limit, v.value_unit)})), v.start.min(), v.end.max(), False))
        elif w == 0:
            out.append(("not_observable", f"no open radar pass sees half of it well (best {100 * b:.0f} %)", "", "", "", False))
        else:
            r = ("searched for motion but too incoherent or hidden to measure" if u in bad else "visible, no motion search recorded") + ("; the NISAR screen flagged nothing here but does not say where it had valid data" if u in cov else "")
            out.append(("not_yet_examined", r, "", "", "", False))
    return pd.DataFrame(out, columns=["status", "status_reason", "status_limit", "status_period_start", "status_period_end", "sources_disagree"])


def looks(unit_share):
    """Exploratory. How much of the chance of missing a stated motion is left after the looks so far (1 = never looked).
    Each look multiplies the weight by 1 - p, with p capped at 0.9 as in Stone et al. (2014). 'high' treats looks from one side as one look."""
    CAP = 0.9
    p5 = {t: np.minimum(CAP, 0.89 * unit_share[t]) for t in ("19D", "121D", "85A")}  # 0.89: tested detection of 5 cm/yr on a small measurable slope
    lo = (1 - p5["19D"]) * (1 - p5["121D"]) * (1 - p5["85A"])
    hi = 1 - np.maximum(np.maximum(p5["19D"], p5["121D"]), p5["85A"])
    pn = np.minimum(CAP, 0.47 * unit_share["98A"])                                   # 0.47: share of its footprint the NISAR screen could use
    return dict(slow_low=lo, slow_high=hi, fast_low=(1 - pn) ** 5, fast_high=1 - pn)


def gorkha(lab, n):
    """2015 landslide sources per unit, and whether the unit could be mapped at all."""
    b = K + "roback/"
    f = {k: next(os.path.join(r, x) for r, _, q in os.walk(b) for x in q if x.lower().startswith(k) and x.lower().endswith(".shp")) for k in ("source", "mapping", "obscured")}
    g = {k: gpd.read_file(v).to_crs(32645) for k, v in f.items()}
    s = g["source"].geometry
    s = s[s.is_valid | True].buffer(0)
    p = s.representative_point()
    r, c = ((U.BOX[3] - p.y) // 30), ((p.x - U.BOX[0]) // 30)
    m = (r >= 0) & (c >= 0) & (r < lab.shape[0]) & (c < lab.shape[1])
    cnt = np.bincount(lab[r[m].astype(int), c[m].astype(int)], minlength=n + 1)[1:]
    inside = geometry_mask(g["mapping"].geometry, lab.shape, T30, invert=True)
    if len(g["obscured"]):
        inside &= ~geometry_mask(g["obscured"].geometry, lab.shape, T30, invert=True)
    return cnt, share(lab, inside, n)


def main(out, par=None, how="halfbasin", light=False):
    os.makedirs(out, exist_ok=True)
    lab, ids, anc = U.build(par, how)
    n = len(ids)
    t = np.load(D + "terrain_box.npz")
    z, slope, asp = t["z"].astype("float64"), t["slope"].astype("float64"), t["aspect"].astype("float64")
    X, Y = np.meshgrid(U.BOX[0] + 15 + 30.0 * np.arange(lab.shape[1]), U.BOX[3] - 15 - 30.0 * np.arange(lab.shape[0]))
    xy = np.c_[U.BOX[0] + 15 + 30.0 * anc[:, 1], U.BOX[3] - 15 - 30.0 * anc[:, 0]]
    lon, lat = LLT.transform(xy[:, 0], xy[:, 1])
    px = np.bincount(lab.ravel(), minlength=n + 1)[1:]
    mean = lambda a: np.bincount(lab.ravel(), weights=a.ravel(), minlength=n + 1)[1:] / px
    ix = np.arange(1, n + 1)
    c_, s_ = mean(np.cos(np.radians(asp))), mean(np.sin(np.radians(asp)))
    a_ = np.degrees(np.arctan2(s_, c_)) % 360
    ice = rgi_mask(lab.shape)
    wc = np.load(K + "wc30.npy") / 200.0
    g, si, ba, ve = mean(ice.astype(float)), mean(wc[0]), mean(wc[1]), mean(wc[2])
    rockish = mean((~ice & (wc[1] >= .5) & (slope >= 40)).astype(float))
    clean = mean((ice & (wc[0] >= .5)).astype(float)) + mean((~ice & (wc[0] >= .5)).astype(float))
    debris = mean((ice & (wc[1] >= .5)).astype(float))
    cls = np.where(clean >= .5, "ice", np.where(debris >= .5, "debris", np.where(rockish >= .5, "rock", "uncertain")))
    ob, code, sens, nm, union = pass_table(lab, n, xy)
    clim, ctrk, win, chk = insar_limits(code, sens, nm, X, Y, z, slope, ice)
    piv = lambda col: ob.pivot(index="idx", columns=["platform", "track"], values=col)
    st, sw = piv("state"), piv("share_well")
    nw = {p: (st[p] == "well").sum(axis=1).to_numpy() for p in ("Sentinel-1", "NISAR")}
    best = sw.max(axis=1).to_numpy()
    bp = [f"{a} {b}" for a, b in sw.idxmax(axis=1)]
    k = {**{t: share(lab, ctrk[t] >= 2, n) for t in ("19D", "121D", "85A")}, "98A": sw[("NISAR", "98A")].to_numpy()}
    k1, k5, k3 = (share(lab, clim >= i, n) for i in (1, 2, 3))
    inw = share(lab, win, n) >= .5
    ob["unit_id"] = [ids[i - 1] for i in ob.idx]
    lim = np.where(k3 >= .5, 3.0, np.where(k5 >= .5, 5.0, np.nan))
    ds = ((ob.platform == "Sentinel-1") & ob.track.isin(["19D", "121D", "85A"])).to_numpy()
    tl = np.full(len(ob), np.nan)
    tb = np.full(len(ob), "not assessed", object)
    for trk in ("19D", "121D", "85A"):
        m = (ob.track == trk).to_numpy()
        a3, a5 = share(lab, ctrk[trk] >= 3, n), share(lab, ctrk[trk] >= 2, n)
        tl[m] = np.where(a3 >= .5, 3.0, np.where(a5 >= .5, 5.0, np.nan))
        tb[m] = np.where(np.isnan(tl[m]), "too incoherent or hidden to state a limit", np.where(inw, "tested by the InSAR search in this window", "expected from coherence, not tested here"))
    ob["smallest_motion"], ob["smallest_motion_unit"], ob["smallest_motion_basis"] = tl, np.where(ds, "cm/yr, steady, 2015-2025 InSAR", ""), tb
    m = ((ob.track == "98A") & (ob.state == "well")).to_numpy()
    ob.loc[m, ["smallest_motion", "smallest_motion_unit", "smallest_motion_basis"]] = [0.5, "m per 12 or 24-day pair, offsets", "floor of the published NISAR screen; valid only where that screen had data"]
    ob = ob.sort_values(["unit_id", "platform", "track"], ascending=[True, False, True]).drop(columns="idx")
    obs, scar, zones = observations(lab, n, ids, win, clim, st[("NISAR", "98A")].to_numpy(), sw[("NISAR", "98A")].to_numpy(), st[("Sentinel-1", "19D")].to_numpy())
    S = status(ids, obs, nw["Sentinel-1"] + nw["NISAR"], best)
    u = pd.DataFrame(dict(unit_id=ids, lon=lon.round(5), lat=lat.round(5), easting_m=xy[:, 0], northing_m=xy[:, 1], area_km2=px * 9e-4, surface_area_km2=mean(1 / np.cos(np.radians(slope))) * px * 9e-4, steep_high_km2=np.bincount(lab.ravel(), weights=((slope > 30) & (z > 4000)).ravel(), minlength=n + 1)[1:] * 9e-4,
                          elev_min_m=ndi.minimum(z, lab, ix), elev_mean_m=mean(z), elev_max_m=ndi.maximum(z, lab, ix), slope_mean_deg=mean(slope), aspect_deg=a_, aspect_class=[AN[int(((i + 22.5) % 360) // 45)] for i in a_], aspect_agreement=np.hypot(c_, s_),
                          surface_class=cls, glacier_share=g, snow_ice_share=si, bare_share=ba, vegetated_share=ve))
    for p in PASSES:
        a = ("Sentinel-1" if p.startswith("S1") else "NISAR", p.split("_")[1])
        u[f"seen_{'s1' if p.startswith('S1') else 'nisar'}_{a[1]}"] = st[a].to_numpy()
    la = ob[ob.state == "well"].sort_values("last_seen").groupby("unit_id").tail(1).set_index("unit_id")
    la2 = ob[ob.state.isin(["well", "poorly"])].sort_values("last_seen").groupby("unit_id").tail(1).set_index("unit_id")
    la = pd.concat([la, la2[~la2.index.isin(la.index)]]).reindex(ids)
    u = u.assign(n_passes_well_s1=nw["Sentinel-1"], n_passes_well_nisar=nw["NISAR"], best_pass=bp, best_pass_share_well=best, any_pass_share_well=union, in_insar_window=inw, insar_measurable_share=k1, smallest_motion_cm_per_yr=lim,
                 smallest_motion_basis=np.where(np.isnan(lim), "none stated", np.where(inw, "tested in this window", "expected, not tested")), smallest_motion_nisar_m_per_pair=np.where(st[("NISAR", "98A")] == "well", 0.5, np.nan), last_seen=la.last_seen.fillna("").to_numpy(), last_seen_pass=(la.platform + " " + la.track).fillna("").to_numpy(),
                 delay_until_public_days_median=la.delay_days_median.to_numpy(), delay_until_public_days_max=la.delay_days_max.to_numpy())
    no = obs[obs.unit_id != ""]
    u["n_observations"] = u.unit_id.map(no.groupby("unit_id").size()).fillna(0).astype(int)
    u["n_motion_observations"] = u.unit_id.map(no[no.result == "motion"].groupby("unit_id").size()).fillna(0).astype(int)
    u = pd.concat([u, S], axis=1)
    L = looks(k)
    u["exploratory_unseen_weight_slow_low"], u["exploratory_unseen_weight_slow_high"] = np.where(inw, L["slow_low"], 1.0), np.where(inw, L["slow_high"], 1.0)
    out98 = (st[("NISAR", "98A")] == "outside_swath").to_numpy()
    u["exploratory_unseen_weight_fast_low"], u["exploratory_unseen_weight_fast_high"] = np.where(out98, 1.0, L["fast_low"]), np.where(out98, 1.0, L["fast_high"])
    summary = dict(units=n, area_km2=round(float(px.sum() * 9e-4), 1), status=u.status.value_counts().to_dict(), insar_check=chk, scar_units=[ids[i - 1] for i in scar], nisar_zones_in_window=zones)
    # exposure along the flow line
    F = U.flow()
    H, W = F["shape"]
    w = U.window(F["T"], F["shape"])
    ze, mark, dens, settled, (px_, py_, pn_), info = exposure_layers(F)
    low = ndi.minimum_position(z, lab, ix)
    gi = np.array([(a + w[0].start) * W + b + w[1].start for a, b in low])
    order = F["order"]
    dn = {}
    for q, m in mark.items():
        dd, hh = downstream(F["rc"], order, m.ravel(), W)
        dn[q] = (dd[gi], hh[gi])
    d, h = dn["settlement"]
    ok = h >= 0
    hx, hy = F["T"][2] + 30 * (h % W) + 15, F["T"][5] - 30 * (h // W) - 15
    from scipy.spatial import cKDTree
    tr = cKDTree(np.c_[px_, py_])
    q, j = tr.query(np.c_[hx, hy])
    u["path_settlement_km"] = np.where(ok, d / 1000, np.nan)
    u["path_settlement_drop_m"] = np.where(ok, u.elev_mean_m - ze.ravel()[np.maximum(h, 0)], np.nan)
    u["path_settlement_name"] = np.where(ok & (q <= 2000), pn_[j], "")
    u["path_settlement_buildings_150m"] = np.where(ok, ndi.maximum_filter(dens, 9).ravel()[np.maximum(h, 0)].round(), 0).astype(int)
    r, c = np.nonzero(settled)
    ts = cKDTree(np.c_[F["T"][2] + 30 * c + 15, F["T"][5] - 30 * r - 15])
    q, _ = ts.query(xy)
    u["nearest_settlement_straight_km"] = q / 1000
    for i, v in enumerate(("fast", "middle", "slow")):
        u[f"travel_min_{v}"] = np.where(ok, travel(d)[i], np.nan)
    for a in ("river", "road", "bridge", "hydropower", "lake"):
        e, f = dn[a]
        u[f"path_{a}_km"] = np.where(f >= 0, e / 1000, np.nan)
    u["people_within_10km_downstream"] = np.where(ok & (d <= 10000), "yes", "none_mapped")
    cnt, mp = gorkha(lab, n)
    u["gorkha2015_landslide_sources"] = np.where(mp >= .5, cnt, -1)
    u["gorkha2015_mapped_share"] = mp
    ck = pd.read_csv(os.environ["CAT_CHECKS"]) if os.environ.get("CAT_CHECKS") and os.path.exists(os.environ["CAT_CHECKS"]) else pd.DataFrame(columns=["unit_id", "check_type", "result", "checked_by", "checked_on"])
    cg = ck.set_index("unit_id") if len(ck) else ck
    u["check_done"] = [cg.check_type.get(i, "none") if len(ck) else "none" for i in ids]
    u["check_result"] = [cg.result.get(i, "") if len(ck) else "" for i in ids]
    u["checked_by"] = [cg.checked_by.get(i, "") if len(ck) else "" for i in ids]
    u["record_status"], u["status_as_of"], u["catalogue_version"] = "draft", AS_OF, VERSION
    u["provenance"] = "cat_visibility; cmr_asf; rgi7; worldcover2021; overture; roback2017; observations table"
    u["licence"] = "ODbL 1.0 (exposure fields derive from OpenStreetMap); see sources table"
    rd = {"area_km2": 4, "surface_area_km2": 4, "steep_high_km2": 4, "aspect_agreement": 2, "slope_mean_deg": 1, "aspect_deg": 0, "elev_min_m": 0, "elev_mean_m": 0, "elev_max_m": 0, "path_settlement_drop_m": 0}
    fl = u.select_dtypes("float").columns
    u = u.round({c: rd.get(c, 2 if ("share" in c or "km" in c or "weight" in c) else 1) for c in fl if c not in ("lon", "lat")})
    ob = ob.round({c: 2 for c in ob.select_dtypes("float").columns if c.startswith(("share", "mean"))})
    ob = ob[["unit_id"] + [c for c in ob.columns if c != "unit_id"]].reset_index(drop=True)
    summary["exposure_inputs"] = info
    if light:
        return u, obs, summary, lab
    polys = {}
    for geom, v in shapes(lab.astype("int32"), mask=lab > 0, transform=T30):
        polys.setdefault(int(v), []).append(shapely.geometry.shape(geom))
    ge = [shapely.MultiPolygon(polys[i + 1]) for i in range(n)]
    G = gpd.GeoDataFrame(u, geometry=ge, crs=32645)
    u.to_csv(out + "units.csv", index=False)
    obs.to_csv(out + "observations.csv", index=False)
    ob.to_csv(out + "observability.csv", index=False)
    src = pd.DataFrame(SOURCES)
    src.to_csv(out + "sources.csv", index=False)
    if len(ck):
        ck.to_csv(out + "checks.csv", index=False)
    p = out + "slope_catalogue.gpkg"
    if os.path.exists(p):
        os.remove(p)
    G.to_file(p, layer="units", driver="GPKG")
    for a, b in (("observations", obs), ("observability", ob), ("sources", src)) + ((("checks", ck),) if len(ck) else ()):
        gpd.GeoDataFrame(b.assign(geometry=None), geometry="geometry").drop(columns="geometry").pipe(lambda e: pd.DataFrame(e)).pipe(write_table, p, a)
    np.savez_compressed(K + "units.npz", lab=lab, names=np.array(ids), anchor=anc)
    json.dump(summary, open(out + "build_summary.json", "w"), indent=1, default=str)
    print(json.dumps(summary, indent=1, default=str))
    return u, obs, summary, lab


def write_table(df, p, layer):
    import pyogrio
    pyogrio.write_dataframe(df, p, layer=layer, driver="GPKG", append=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "../")
