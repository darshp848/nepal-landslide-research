"""R01 part 4: July arc (wrapped phase, component labels, unwrapped triangle closure) and the track 048 cluster at 85.593 E, 28.234 N."""
import json

import geopandas as gpd
import numpy as np
from pyproj import Transformer
from rasterio.features import geometry_mask
from rasterio.transform import from_origin
from scipy import ndimage as ndi
from skimage.restoration import unwrap_phase

import lib
import rule

CM = 24.196324 / 4 / np.pi
TO = Transformer.from_crs(4326, 32645, always_xy=True)
out = {}

print("== July arc, GUNW layers, 80 m cells inside the scar cluster and its ring")
for crid in ("P05023", "X05026"):
    p = [q for q in lib.pairs("098", crid=(crid,)) if q["d1"] == "20260714"][0]
    o = lib.load(p, wrapped=True)
    T = rule.terrain("098", p["file"])
    a, ok, _ = rule.anomaly(o, T)
    cl, lab = rule.clusters(a, T, 2.0)
    src = lib.source_mask(o["x80"], o["y80"])
    c = [k for k in cl if ((lab == k["id"]) & src).any()][0]
    q = lab == c["id"]
    X, Y = np.meshgrid(o["x80"], o["y80"])
    d = np.hypot(X - X[q].mean(), Y - Y[q].mean())
    ring = (d > 500) & (d < 1500) & ok
    K = o["connectedComponents"]
    print(f" {crid}: cluster {q.sum()} cells; component labels inside {dict(zip(*np.unique(K[q], return_counts=True)))}, ring {dict(zip(*np.unique(K[ring], return_counts=True)))}")
    U = o["unwrappedPhase"]
    print(f"   unwrapped inside {np.median(U[q]):+.2f} rad (10-90 % {np.percentile(U[q], 10):+.2f} to {np.percentile(U[q], 90):+.2f}); ring {np.median(U[ring]):+.2f} rad; difference {np.median(U[q]) - np.median(U[ring]):+.2f} rad")
    w = np.where(o["wrapped_i2"] == -32768, 0, np.exp(1j * o["wrapped_i2"] / 1e4))
    up = lambda m: np.kron(m, np.ones((4, 4), bool))
    zi, zr = w[up(q)].mean(), w[up(ring)].mean()
    print(f"   wrapped (20 m, not unwrapped) inside minus ring {np.angle(zi * np.conj(zr)):+.2f} rad, concentration inside {abs(zi):.2f}, ring {abs(zr):.2f}")
    out[f"arc_{crid}"] = dict(cells=int(q.sum()), unwrapped_diff=float(np.median(U[q]) - np.median(U[ring])), wrapped_diff=float(np.angle(zi * np.conj(zr))))

print("\n== own GSLC interferograms, triangle 2, 14, 26 July (and with 19 August)")
m = np.load(f"{lib.D}/patch_mask.npz")
patch, x, y = m["patch"], m["x"], m["y"]
shp = patch.shape
tr = from_origin(x[0] - 2.5, y[0] + 2.5, 5, 5)
g = gpd.read_file(lib.SRC).to_crs(32645)
sg = g[g.zone.isin(["scar", "path"])].geometry
wide, far = ~geometry_mask(sg.buffer(200), shp, tr), ~geometry_mask(sg.buffer(1500), shp, tr)
rgi = ~geometry_mask(gpd.read_file(f"{lib.D}/rgi7_clip.geojson").geometry, shp, tr)
h, _, _ = lib.dem_on(x, y)
X, Y = np.meshgrid(x, y)
S = {d: np.nan_to_num(np.load(f"{lib.D}/gslc/098_{d}_X05026.npz")["HH"]) for d in ("20260702", "20260714", "20260726", "20260819")}
bx = lambda a: ndi.uniform_filter(a.real, 13) + 1j * ndi.uniform_filter(a.imag, 13)
J, C, UW = {}, {}, {}
for a, b in (("20260702", "20260714"), ("20260714", "20260726"), ("20260702", "20260726"), ("20260726", "20260819"), ("20260714", "20260819")):
    I = bx(S[a] * np.conj(S[b]))
    J[a, b] = I
    C[a, b] = np.abs(I) / np.sqrt(ndi.uniform_filter(np.abs(S[a]) ** 2, 13) * ndi.uniform_filter(np.abs(S[b]) ** 2, 13) + 1e-20)
    k = (slice(None, None, 4), slice(None, None, 4))
    bad = C[a, b][k] < 0.35
    u = np.asarray(unwrap_phase(np.ma.array(np.angle(I[k]), mask=bad)).filled(np.nan), "f8")
    ref = far[k] & ~wide[k] & ~rgi[k] & ~bad
    v = u - np.nanmedian(u[ref])
    UW[a, b] = v
    q = patch[k] & ~bad
    print(f" {a}-{b}: coherence on patch {np.median(C[a, b][patch]):.2f}; patch phase relative to reference: wrapped "
          f"{np.angle(I[patch].sum() * np.conj((I[far & ~wide & ~rgi & (C[a, b] > .5)] / np.abs(I[far & ~wide & ~rgi & (C[a, b] > .5)])).mean())):+.2f} rad, "
          f"independently unwrapped {np.nanmedian(v[q]):+.2f} rad ({np.nanmedian(v[q]) * CM:+.1f} cm), cells {q.sum()}")
for t in (("20260702", "20260714", "20260726"), ("20260714", "20260726", "20260819")):
    a, b, c = t
    z = J[a, b] * J[b, c] * np.conj(J[a, c])
    w = np.angle((z[patch] / np.abs(z[patch])).mean())
    r = far & ~wide & ~rgi & (C[a, c] > .5)
    wr = np.angle((z[r] / np.abs(z[r])).mean())
    k = (slice(None, None, 4), slice(None, None, 4))
    cu = UW[a, b] + UW[b, c] - UW[a, c]
    q = patch[k] & np.isfinite(cu)
    print(f" closure {t}: wrapped, patch {w:+.2f} rad, reference {wr:+.2f} rad; unwrapped closure on patch {np.nanmedian(cu[q]) if q.any() else np.nan:+.2f} rad "
          f"({np.nanmedian(cu[q]) / 2 / np.pi if q.any() else np.nan:+.2f} cycles), cells {q.sum()}")
    out["closure_" + "_".join(t)] = dict(wrapped_patch=float(w), wrapped_ref=float(wr), unwrapped=float(np.nanmedian(cu[q])) if q.any() else None)

print("\n== track 048 cluster at 85.593 E, 28.234 N")
cx, cy = TO.transform(85.593, 28.234)
for p in lib.pairs("048"):
    o = lib.load(p, wrapped=True)
    T = rule.terrain("048", p["file"])
    a, ok, _ = rule.anomaly(o, T)
    cl, lab = rule.clusters(a, T, 2.0)
    X, Y = np.meshgrid(o["x80"], o["y80"])
    if p["d1"] == "20260711":
        d = np.hypot(X - cx, Y - cy)
        i = lab[np.unravel_index(np.where(lab > 0, d, 1e9).argmin(), d.shape)]
        core = lab == i
        print(" cluster cells", core.sum(), "at", X[core].mean().round(), Y[core].mean().round())
        CORE = core
for p in lib.pairs("048"):
    o = lib.load(p, wrapped=True)
    T = rule.terrain("048", p["file"])
    a, ok, _ = rule.anomaly(o, T)
    X, Y = np.meshgrid(o["x80"], o["y80"])
    d = np.hypot(X - X[CORE].mean(), Y - Y[CORE].mean())
    ring = (d > 500) & (d < 1500) & ok
    edge = ndi.binary_dilation(CORE, iterations=3) & ~ndi.binary_dilation(CORE, iterations=1) & ok
    U, K = o["unwrappedPhase"], o["connectedComponents"]
    w = np.where(o["wrapped_i2"] == -32768, 0, np.exp(1j * o["wrapped_i2"] / 1e4))
    up = lambda q: np.kron(q, np.ones((4, 4), bool))
    zi, zr, ze = w[up(CORE)].mean(), w[up(ring)].mean(), w[up(edge)].mean() if edge.any() else np.nan
    print(f" {p['d1']}-{p['d2']}: anomaly {np.nanmedian(a[CORE]):+.1f} cm/12 d; unwrapped minus ring {np.median(U[CORE]) - np.median(U[ring]):+.1f} rad; "
          f"wrapped minus ring {np.angle(zi * np.conj(zr)):+.2f} rad (concentration {abs(zi):.2f}/{abs(zr):.2f}); wrapped minus edge {np.angle(zi * np.conj(ze)):+.2f}; "
          f"components in {dict(zip(*np.unique(K[CORE], return_counts=True)))}, ring majority {np.bincount(K[ring]).argmax()}; coherence {np.median(o['coherenceMagnitude'][CORE]):.2f}")
    out[f"t048_{p['d1']}"] = dict(anom=float(np.nanmedian(a[CORE])), unwrapped=float(np.median(U[CORE]) - np.median(U[ring])), wrapped=float(np.angle(zi * np.conj(zr))))
json.dump(out, open(f"{lib.D}/r01_arc_048.json", "w"), indent=1)
