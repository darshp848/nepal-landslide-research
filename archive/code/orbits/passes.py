"""Which radar satellites pass usefully over the Langtang area? Public orbits (CelesTrak), 16 days, broadside geometry.
usage: python -X utf8 code/orbits/passes.py
Angle ranges and look sides are the makers' published nominal values, typed by hand: check before relying on one.
Slope test per unit mean slope and facing: no layover, no shadow, not badly squeezed, >= 0.3 of downslope motion along the line of sight.
Terrain that blocks the view from afar is not modelled, so shares are for comparing satellites, not absolute."""
import csv, math, re, sys
import numpy as np
from sgp4.api import Satrec, jday
LAT, LON, H = 28.288, 85.527, 5.6
DAYS, STEP = 16, 20.0
# name: (pattern, min incidence, max incidence, sides, band, repeat days as published or None)
SPEC = {
 "Sentinel-1 C/D": (r"^SENTINEL-1[CD]", 29, 46, "R", "C"), "NISAR": (r"^NISAR", 33, 47, "L", "L"),
 "ALOS-2": (r"^ALOS-2", 8, 70, "R", "L"), "ALOS-4": (r"^ALOS-4", 8, 70, "RL", "L"), "SAOCOM-1": (r"^SAOCOM", 18, 50, "R", "L"),
 "LuTan-1": (r"^LUDI TANCE 1", 20, 46, "RL", "L"), "RADARSAT Constellation": (r"^RCM", 19, 58, "R", "C"),
 "TerraSAR-X, TanDEM-X, PAZ": (r"^(TERRASAR-X|TANDEM-X|PAZ)", 20, 45, "R", "X"), "COSMO-SkyMed (both generations)": (r"^(COSMO-SKYMED|CSG)", 20, 60, "R", "X"),
 "ICEYE": (r"^ICEYE", 20, 40, "RL", "X"), "Capella": (r"^CAPELLA", 25, 50, "RL", "X"), "Umbra": (r"^UMBRA", 15, 60, "RL", "X"),
 "iQPS": (r"^QPS", 15, 45, "RL", "X"), "Synspective StriX": (r"^STRIX", 15, 45, "RL", "X"), "KOMPSAT-5": (r"KOMPSAT-5", 20, 55, "R", "X"),
}


def tles():
    L = [x.rstrip("\n") for x in open("data/orbits/active.tle")]
    return [(L[i].strip(), L[i + 1], L[i + 2]) for i in range(0, len(L) - 2, 3)]


def target():
    a, e2 = 6378.137, 6.69437999014e-3
    p, l = math.radians(LAT), math.radians(LON); n = a / math.sqrt(1 - e2 * math.sin(p) ** 2)
    r = np.array([(n + H) * math.cos(p) * math.cos(l), (n + H) * math.cos(p) * math.sin(l), (n * (1 - e2) + H) * math.sin(p)])
    E = np.array([-math.sin(l), math.cos(l), 0]); U = np.array([math.cos(p) * math.cos(l), math.cos(p) * math.sin(l), math.sin(p)])
    return r, E, np.cross(U, E), U


T, E, N, U = target()


def passes(l1, l2):
    """Broadside passes: day, incidence, azimuth from satellite to ground, side, ascending, signed distance."""
    s = Satrec.twoline2rv(l1, l2); jd, fr = jday(2026, 12, 24, 0, 0, 0)
    t = np.arange(0, DAYS * 86400, STEP); f = fr + t / 86400
    e, r, v = s.sgp4_array(np.full(len(t), jd), f)
    if e.any():
        return []
    d = jd - 2451545.0 + f; g = np.radians((280.46061837 + 360.98564736629 * d) % 360); c, q = np.cos(g), np.sin(g)
    R = np.stack([c * r[:, 0] + q * r[:, 1], -q * r[:, 0] + c * r[:, 1], r[:, 2]], 1)
    V = np.gradient(R, STEP, axis=0); D = R - T; x = (D * V).sum(1); k = np.flatnonzero((x[:-1] < 0) & (x[1:] >= 0)); out = []
    for i in k:
        w = x[i] / (x[i] - x[i + 1]); m = D[i] + w * (D[i + 1] - D[i]); u = m / np.linalg.norm(m); up = u @ U
        if up < math.cos(math.radians(72)):
            continue
        inc = math.degrees(math.acos(up)); az = math.degrees(math.atan2(-(u @ E), -(u @ N))) % 360      # from the satellite towards the ground
        vg = V[i]; head = math.degrees(math.atan2(vg @ E, vg @ N)) % 360; side = "R" if 0 < (az - head) % 360 < 180 else "L"
        out.append((t[i] / 86400, inc, az, side, vg @ N > 0, math.copysign(inc, 1 if side == "R" else -1)))
    return out


def good(slope, aspect, inc, az, need=.3):
    """True where the unit is imaged cleanly and downslope motion shows."""
    s, a, th, ph = np.radians(slope), np.radians(aspect), math.radians(inc), math.radians(az)
    fore = np.arctan(np.tan(s) * np.cos(a - ph - math.pi))                       # tilt towards the radar
    los = np.array([-math.sin(th) * math.sin(ph), -math.sin(th) * math.cos(ph), math.cos(th)])
    sens = np.cos(s) * np.sin(a) * los[0] + np.cos(s) * np.cos(a) * los[1] - np.sin(s) * los[2]
    return (fore < th) & (fore > -(math.pi / 2 - th)) & (np.sin(th - fore) >= .3) & (np.abs(sens) >= need)


if __name__ == "__main__":
    A = tles(); un = list(csv.DictReader(open("data/cloud/catalogue/catalogue_all/units.csv", encoding="utf-8")))
    sl = np.array([float(u["slope_mean_deg"]) for u in un]); asp = np.array([float(u["aspect_deg"]) for u in un]); ar = np.array([float(u["steep_high_km2"] or 0) for u in un])
    hid = np.array([int(float(u["n_passes_well_s1"] or 0)) + int(float(u["n_passes_well_nisar"] or 0)) == 0 for u in un]); cls = np.array([u["aspect_class"] for u in un])
    dist = np.array([math.hypot((float(u["lon"]) - LON) * 98, (float(u["lat"]) - LAT) * 111) for u in un]); near = np.argsort(dist)[:4]
    print(len(un), "units,", round(ar.sum()), "km2 steep and high; hidden from Sentinel-1 and NISAR", round(100 * ar[hid].sum() / ar.sum()), "%")
    for i in near: print("  near the scar:", un[i]["unit_id"], round(dist[i], 2), "km, slope", sl[i], "faces", asp[i], "well seen by S1/NISAR passes:", un[i]["n_passes_well_s1"], un[i]["n_passes_well_nisar"])
    scar_s, scar_a = (float(x) for x in sys.argv[1:3]) if len(sys.argv) > 2 else (sl[near[0]], asp[near[0]])
    rows = []; allgood = {}
    for name, (pat, lo, hi, sides, band) in SPEC.items():
        S = [(n, a, b) for n, a, b in A if re.search(pat, n)]; P, rep = [], []
        for n, a, b in S:
            p = [q for q in passes(a, b)]; ok = [q for q in p if lo <= q[1] <= hi and q[3] in sides]; P += [(n,) + q for q in ok]
            for q in ok:                                                          # days until the same satellite is back within 0.2 degrees of the same view
                z = [w[0] - q[0] for w in p if w[4] == q[4] and w[0] > q[0] + .5 and abs(w[5] - q[5]) < .2]
                if z: rep.append(round(min(z)))
        if not P:
            print(name, len(S), "no usable pass"); continue
        geo = {(round(q[2] / .5) * .5, round(q[3] / 3) * 3) for q in P}; g = np.zeros(len(un), bool); strict = g.copy()
        for inc, az in geo: g |= good(sl, asp, inc, az); strict |= good(sl, asp, inc, az, .5)
        allgood[name] = g; sc = [q for q in P if good(np.array([scar_s]), np.array([scar_a]), q[2], q[3])[0]]
        incl = sorted({round(float(b[8:16])) for _, _, b in S}); az = sorted({round(q[3] / 10) * 10 % 360 for q in P})
        rows.append(dict(name=name, band=band, satellites=len(S), inclinations=" ".join(map(str, incl)), passes_per_day=round(len(P) / DAYS, 2), look_directions=" ".join(map(str, az)),
            repeat_days=min(rep) if rep else "", repeat_typical=int(np.median(rep)) if rep else "", scar_views_per_day=round(len(sc) / DAYS, 2),
            steep_ground_seen_pct=round(100 * ar[g].sum() / ar.sum()), strict_pct=round(100 * ar[strict].sum() / ar.sum()), of_hidden_pct=round(100 * ar[g & hid].sum() / ar[hid].sum())))
    rows.sort(key=lambda r: -r["of_hidden_pct"])
    with open("data/orbits/passes.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, rows[0]); w.writeheader(); w.writerows(rows)
    for r in rows: print(" | ".join(f"{v}" for v in r.values()))
    b = allgood["Sentinel-1 C/D"] | allgood["NISAR"]
    print("check: this simple model says hidden from both", round(100 * ar[~b].sum() / ar.sum()), "%; agrees with the pixel study for", round(100 * (b != hid).mean()), "% of units")
    print("hidden ground by facing:", {c: round(100 * ar[hid & (cls == c)].sum() / ar[hid].sum()) for c in sorted(set(cls))})
