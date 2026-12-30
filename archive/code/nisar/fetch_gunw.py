"""Read a 40 x 40 km window of every selected GUNW straight from ASF; keep compact copies.
Nothing here inspects the source slope."""
import os
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor

import h5py
import numpy as np
from remote import ROOT, granules, open_h5, read_win

OUT = f"{ROOT}/data/nisar/gunw"
os.makedirs(OUT, exist_ok=True)
CX, CY, HALF = 355400.0, 3130040.0, 20000.0


def win(x, y):
    c = np.where((x >= CX - HALF) & (x < CX + HALF))[0]
    r = np.where((y >= CY - HALF) & (y < CY + HALF))[0]
    return r[0], r[-1] + 1, c[0], c[-1] + 1


def one(g):
    d = g["dates"]
    tag = f"{g['track']}_{d[0]}_{d[2]}_{g['cridv']}_{g['ver']}"
    fn = f"{OUT}/{tag}.npz"
    if os.path.exists(fn):
        return tag + " cached"
    t = time.time()
    h, f = open_h5(g["h5"])
    B = h["science/LSAR/GUNW/grids/frequencyA"]
    out = {}
    U = B["unwrappedInterferogram"]
    x, y = U["xCoordinates"][:], U["yCoordinates"][:]
    w = win(x, y)
    pol = [p.decode() for p in B["listOfPolarizations"][:]][0]
    out["x80"], out["y80"] = x[w[2]:w[3]], y[w[0]:w[1]]
    for n in ("unwrappedPhase", "coherenceMagnitude", "connectedComponents", "ionospherePhaseScreen",
              "ionospherePhaseScreenUncertainty"):
        out[n] = read_win(U[pol][n], f, *w)
    out["mask80"] = read_win(U["mask"], f, *w).astype("u2")
    P = B["pixelOffsets"]
    wp = win(P["xCoordinates"][:], P["yCoordinates"][:])
    for n in ("alongTrackOffset", "slantRangeOffset", "correlationSurfacePeak"):
        out["po_" + n] = read_win(P[pol][n], f, *wp).astype("f4")
    W = B["wrappedInterferogram"]
    xw, yw = W["xCoordinates"][:], W["yCoordinates"][:]
    ww = win(xw, yw)
    out["x20"], out["y20"] = xw[ww[2]:ww[3]], yw[ww[0]:ww[1]]
    z = read_win(W[pol]["wrappedInterferogram"], f, *ww)
    ph = np.angle(z)
    bad = ~np.isfinite(z) | (z == 0)
    ph[bad] = 0
    out["wrapped_i2"] = np.round(ph * 1e4).astype("i2")
    out["wrapped_i2"][bad] = -32768
    c = read_win(W[pol]["coherenceMagnitude"], f, *ww)
    out["coh20_u1"] = np.round(np.nan_to_num(c, nan=0).clip(0, 1) * 250).astype("u1")
    # radar grid cubes at the heights that matter
    R = h["science/LSAR/GUNW/metadata/radarGrid"]
    hh = R["heightAboveEllipsoid"][:]
    kk = np.where((hh >= 1000) & (hh <= 8000))[0][::2]
    xr, yr = R["xCoordinates"][:], R["yCoordinates"][:]
    c = np.where((xr >= CX - HALF - 1200) & (xr <= CX + HALF + 1200))[0]
    r = np.where((yr >= CY - HALF - 1200) & (yr <= CY + HALF + 1200))[0]
    out["rg_h"], out["rg_x"], out["rg_y"] = hh[kk], xr[c], yr[r]
    names = ["wetTroposphericPhaseScreen", "hydrostaticTroposphericPhaseScreen", "perpendicularBaseline",
             "losUnitVectorX", "losUnitVectorY", "incidenceAngle"]
    for n in names:
        kuse = kk if ("Tropo" in n) else kk[len(kk) // 2:len(kk) // 2 + 1]
        ds = R[n]
        rng = []
        for k in kuse:
            for i in {r[0] // 512, r[-1] // 512}:
                for j in {c[0] // 512, c[-1] // 512}:
                    inf = ds.id.get_chunk_info_by_coord((int(k), int(i) * 512, int(j) * 512))
                    if inf.byte_offset is not None and inf.size:
                        rng.append((inf.byte_offset, inf.size))
        f.prefetch(rng)
        out["rg_" + n] = np.stack([ds[int(k), r[0]:r[-1] + 1, c[0]:c[-1] + 1] for k in kuse]).astype("f4")
    idn = h["science/LSAR/identification"]
    out["proc"] = np.bytes_(idn["processingDateTime"][()])
    out["pol"] = np.bytes_(pol)
    out["wavelength"] = 299792458.0 / float(B["centerFrequency"][()])
    with open(fn + ".part", "wb") as fo:
        np.savez_compressed(fo, **out)
    os.replace(fn + ".part", fn)
    mb = f.bytes / 1e6
    h.close()
    return f"{tag} {pol} {out['unwrappedPhase'].shape} {out['wrapped_i2'].shape} read {mb:.0f} MB, {f.nreq} requests, in {time.time() - t:.0f} s"


def main():
    sel = [g for g in granules() if g["type"] == "GUNW" and g["h5"] and g["dates"][2] <= sys.argv[2] and g["dates"][0] >= sys.argv[1]
           and g["cridv"] in sys.argv[3].split(",") and g["ver"] in sys.argv[4].split(",")]
    sel.sort(key=lambda g: (g["dates"][2] <= "20260826", g["dates"][2], g["cridv"]), reverse=True)
    budget, t0 = float(sys.argv[5]), time.time()  # seconds after which no new file is started
    for g in sel:
        d = g["dates"]
        if os.path.exists(f"{OUT}/{g['track']}_{d[0]}_{d[2]}_{g['cridv']}_{g['ver']}.npz"):
            continue
        if time.time() - t0 > budget:
            print("budget used; more files remain", flush=True)
            break
        try:
            print(one(g), flush=True)
        except Exception as e:
            print("FAIL", g["name"], type(e).__name__, str(e)[:200], flush=True)
            traceback.print_exc(limit=2)


main()
