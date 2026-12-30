"""After the autorouter: take its tracks, widen the supply tracks, pour copper with straight, stepped edges.

The copper areas are cut back here, around every foreign pad, track and via, along horizontal, vertical and 45 degree
lines. KiCad's own filler, which would cut round bites, then finds nothing left to cut. tools: shapely."""
import math, os, sys, pcbnew
from shapely.geometry import Polygon, LineString, Point, box, MultiPolygon
from shapely.ops import unary_union
from shapely import affinity, set_precision
here = os.path.dirname(os.path.abspath(__file__)); K = os.path.dirname(here)
OX, OY = 50.0, 40.0
mm, um = pcbnew.FromMM, pcbnew.ToMM
F, B, I1, I2 = pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu
V = lambda x, y: pcbnew.VECTOR2I(mm(round(x + OX, 4)), mm(round(y + OY, 4)))
path = os.path.join(K, "valley-board.kicad_pcb")
b = pcbnew.LoadBoard(path)
if len(sys.argv) > 1:
    byname = {str(k).split("/")[-1]: v for k, v in b.GetNetsByName().items()}
    for ln in open(sys.argv[1]):
        q = ln.split()
        if q[0] == "T":
            t = pcbnew.PCB_TRACK(b); t.SetNet(byname[q[1]]); t.SetLayer(F if q[2] == "0" else B); t.SetWidth(mm(0.2)); t.SetStart(V(float(q[3]), float(q[4]))); t.SetEnd(V(float(q[5]), float(q[6]))); b.Add(t)
        else:
            t = pcbnew.PCB_VIA(b); t.SetNet(byname[q[1]]); t.SetPosition(V(float(q[2]), float(q[3]))); t.SetWidth(mm(0.6)); t.SetDrill(mm(0.3)); b.Add(t)
for z in list(b.Zones()):
    b.Delete(z)
short = lambda n: str(n).split("/")[-1]
XY = lambda p: (um(p.x) - OX, um(p.y) - OY)
GAP = 0.25          # copper area to anything foreign
SQ = dict(cap_style=3, join_style=2)


def octagon(x, y, r):
    """eight straight sides around a circle: 45 degree corners"""
    k = r * math.tan(math.pi / 8)
    return Polygon([(x - r, y - k), (x - k, y - r), (x + k, y - r), (x + r, y - k), (x + r, y + k), (x + k, y + r), (x - k, y + r), (x - r, y + k)])


def pad_shape(p, grow):
    """straight-edged outline around a pad"""
    x, y = XY(p.GetPosition()); bb = p.GetBoundingBox(); w, h = um(bb.GetWidth()) / 2, um(bb.GetHeight()) / 2
    if p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE:
        return octagon(x, y, w + grow)
    cx, cy = XY(bb.GetCenter())
    return box(cx - w - grow, cy - h - grow, cx + w + grow, cy + h + grow)


def square_up(ring):
    """an edge at an odd angle becomes one step, on the side that takes copper away"""
    pts = [(round(x, 3), round(y, 3)) for x, y in list(ring.coords)[:-1]]; i = 0
    while i < len(pts):
        a, c = pts[i], pts[(i + 1) % len(pts)]; dx, dy = abs(a[0] - c[0]), abs(a[1] - c[1])
        if min(dx, dy, abs(dx - dy)) > 0.0015:
            opt = [pts[:i + 1] + [k] + pts[i + 1:] for k in ((a[0], c[1]), (c[0], a[1]))]
            ar = [abs(Polygon(o).area) for o in opt]; outer = ring.is_ccw == EXT[0] if False else True
            pts = opt[ar.index(min(ar) if EXT[0] else max(ar))]; i += 1
        i += 1
    return pts


EXT = [True]


def snapdir(a, c):
    return a[0] == c[0] or a[1] == c[1] or abs(abs(a[0] - c[0]) - abs(a[1] - c[1])) < 0.002


def track_shape(a, c, w, grow):
    r = w / 2 + grow
    if math.dist(a, c) < 1e-6:
        return octagon(*a, r)
    if snapdir(a, c):
        return unary_union([LineString([a, c]).buffer(r, cap_style=2, join_style=2), octagon(*a, r), octagon(*c, r)])
    # any other angle: follow it in straight steps
    n = max(2, int(math.dist(a, c) / 0.4)); pts = [(a[0] + (c[0] - a[0]) * k / n, a[1] + (c[1] - a[1]) * k / n) for k in range(n + 1)]
    return unary_union([box(min(p[0], q[0]) - r, min(p[1], q[1]) - r, max(p[0], q[0]) + r, max(p[1], q[1]) + r) for p, q in zip(pts, pts[1:])])


tracks = [t for t in b.GetTracks() if t.GetClass() != "PCB_VIA"]
vias = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]
pads = [p for f in b.GetFootprints() for p in f.Pads()]

# ---------------------------------------------------------------- widen the supply tracks as far as there is room
WIDE = {"SYS": 1.0, "VBAT": 1.0, "BAT_IN": 1.6, "BAT_F": 1.6, "PV_IN": 1.0, "PV_D": 1.0, "+3V3": 0.6, "+3V3_R": 1.0, "RADAR_SW": 1.0, "RADAR_D": 1.0, "RADAR_V": 1.5, "VCAB_R": 1.5, "VCAB_IN_R": 1.5, "V33_LX1": 0.8, "V33_LX2": 0.8,
        "LX1_R": 0.5, "LX2_R": 0.5, "SIREN_1": 1.0, "SIREN_2": 1.0, "SIREN_1F": 1.0, "+3V3_485": 0.5, "+3V0A": 0.4, "GND": 0.5, "GND_R": 0.6, "GEO_P": 0.5, "GEO_N": 0.5, "LDO_IN": 0.4, "CAB_A": 0.6, "CAB_B": 0.6, "CAB_A_R": 0.6, "CAB_B_R": 0.6}
CL = 0.19


HOT = {"GEO_P", "GEO_N", "CAB_A", "CAB_B", "CAB_A_R", "CAB_B_R", "SIREN_1", "SIREN_2", "SIREN_1F"}


PADPOLY = {}
for p in pads:
    for l in (F, B):
        if p.IsOnLayer(l):
            e = p.GetEffectivePolygon(l, pcbnew.ERROR_OUTSIDE)
            PADPOLY[l, id(p)] = [Polygon([XY(e.Outline(k).CPoint(i)) for i in range(e.Outline(k).PointCount())]) for k in range(e.OutlineCount())]


def others(layer, netname, near=None):
    """copper of other nets; wires that can carry a surge count as 0.3 mm fatter, on either side"""
    out = []; e0 = 0.3 if netname in HOT else 0.0
    ex = lambda n: 0.3 if n in HOT or e0 else 0.0
    for p in pads:
        pn = short(p.GetNetname())
        if p.IsOnLayer(layer) and (pn != netname or not pn):
            for q in PADPOLY[layer, id(p)]:
                if near is None or q.distance(near) < 2.5:
                    out.append(q.buffer(ex(pn)))
        if p.GetDrillSize().x and not pn:
            out.append(Point(*XY(p.GetPosition())).buffer(um(p.GetDrillSize().x) / 2 + 0.1))
    for t in tracks:
        tn = short(t.GetNetname())
        if t.GetLayer() == layer and tn != netname:
            q = LineString([XY(t.GetStart()), XY(t.GetEnd())])
            if near is None or q.distance(near) < 2.5:
                out.append(q.buffer(um(t.GetWidth()) / 2 + ex(tn)))
    for v in vias:
        vn = short(v.GetNetname())
        if vn != netname:
            q = Point(*XY(v.GetPosition()))
            if near is None or q.distance(near) < 2.5:
                out.append(q.buffer(um(v.GetWidth(F)) / 2 + ex(vn)))
    return out


GROUP = {}
for t in list(tracks):                    # cut supply tracks in short pieces, so that only the piece at a fine pin stays thin
    n = short(t.GetNetname())
    if n in WIDE and not t.IsLocked() and t.GetLength() > mm(0.6):
        a, c = XY(t.GetStart()), XY(t.GetEnd()); k = max(2, int(math.dist(a, c) / 0.4)); P = [(a[0] + (c[0] - a[0]) * i / k, a[1] + (c[1] - a[1]) * i / k) for i in range(k + 1)]; g = []
        for p0, p1 in zip(P, P[1:]):
            s = pcbnew.PCB_TRACK(b); s.SetNet(t.GetNet()); s.SetLayer(t.GetLayer()); s.SetWidth(t.GetWidth()); s.SetStart(V(*p0)); s.SetEnd(V(*p1)); b.Add(s); tracks.append(s); g.append(s)
        GROUP[id(g)] = g; tracks.remove(t); b.Delete(t)


def join():
    """pieces of one straight track that ended up nearly equal become one again"""
    for g in GROUP.values():
        i = 0
        while i < len(g):
            j = i; w = g[i].GetWidth()
            while j + 1 < len(g) and abs(g[j + 1].GetWidth() - w) <= mm(0.11):
                j += 1; w = min(w, g[j].GetWidth())
            if j > i:
                g[i].SetEnd(g[j].GetEnd()); g[i].SetWidth(w)
                for s in g[i + 1:j + 1]:
                    tracks.remove(s); b.Delete(s)
            i = j + 1


def twin():
    """a second via beside every via that carries supply current"""
    k = 0
    for v in list(vias):
        n = short(v.GetNetname())
        if n not in ("SYS", "VBAT", "PV_D", "VCAB_R", "+3V3_R", "RADAR_SW", "RADAR_D"):
            continue
        x, y = XY(v.GetPosition()); ob = [others(l, n) for l in (F, B)]
        for r in (0.7, 0.8):
            hit = False
            for dx, dy in ((r, 0), (-r, 0), (0, r), (0, -r), (r * .7, r * .7), (-r * .7, r * .7), (r * .7, -r * .7), (-r * .7, -r * .7)):
                q = Point(x + dx, y + dy); L = LineString([(x, y), (x + dx, y + dy)])
                if any(o.distance(q) < 0.5 or o.distance(L) < 0.45 for side in ob for o in side) or any(pad_shape(p, 0).distance(q) < 0.32 for p in pads) or any(math.dist(XY(w.GetPosition()), (x + dx, y + dy)) < 0.6 for w in vias):
                    continue
                w = pcbnew.PCB_VIA(b); w.SetPosition(V(x + dx, y + dy)); w.SetWidth(mm(0.6)); w.SetDrill(mm(0.3)); w.SetNet(v.GetNet()); b.Add(w); vias.append(w)
                for l in (F, B):
                    s = pcbnew.PCB_TRACK(b); s.SetNet(v.GetNet()); s.SetLayer(l); s.SetWidth(mm(0.5)); s.SetStart(V(x, y)); s.SetEnd(V(x + dx, y + dy)); b.Add(s); tracks.append(s)
                k += 1; hit = True; break
            if hit:
                break
    print("second vias:", k)


twin()
thin = {}
for t in sorted(tracks, key=lambda t: -t.GetLength()):
    n = short(t.GetNetname())
    if n not in WIDE or t.IsLocked():
        continue
    a, c = XY(t.GetStart()), XY(t.GetEnd())
    if math.dist(a, c) < 1e-6:
        continue
    d = min((g.distance(LineString([a, c])) for g in others(t.GetLayer(), n, LineString([a, c]))), default=9)
    d = min(d, *(min(abs(q[0]), abs(100 - q[0]), abs(q[1]), abs(100 - q[1]), abs(70 - q[1])) - 0.4 + CL for q in (a, c)))
    w = math.floor(min(WIDE[n], 2 * (d - CL)) * 20) / 20
    if w > um(t.GetWidth()) + 0.01:
        t.SetWidth(mm(w))
    thin[n] = min(thin.get(n, 9), um(t.GetWidth()))
join()
print("narrowest track of each supply net:", {k: round(v, 2) for k, v in sorted(thin.items())})

# ---------------------------------------------------------------- vias that tie the ground areas together, 4 mm apart where free
for v in list(vias):                    # vias that change to no other track are left over from joining branches
    n = short(v.GetNetname()); c = Point(*XY(v.GetPosition()))
    if n in ("GND", "GND_R", "+3V3", "EARTH", "EARTH_R"):
        continue
    L = {t.GetLayer() for t in tracks if short(t.GetNetname()) == n and LineString([XY(t.GetStart()), XY(t.GetEnd())]).distance(c) < 0.05}
    for p in pads:
        if short(p.GetNetname()) == n and pad_shape(p, 0).distance(c) < 0.05:
            L |= {l for l in (F, B) if p.IsOnLayer(l)}
    if len(L) < 2:
        vias.remove(v); b.Delete(v)


def stitch():
    k = 0; holes = [(XY(v.GetPosition()), 0.3) for v in vias] + [(XY(p.GetPosition()), um(p.GetDrillSize().x)) for p in pads if p.GetDrillSize().x]
    no = [box(0, 8, 14.2, 63.6), box(0, 8, 25, 25.5), box(0, 45.5, 25, 57.5), box(0, 82.5, 25, 93), box(0, 72, 13.4, 100), box(13, 92, 31, 100), box(43, 47, 62.5, 69), box(0, 69, 100, 71)] + [box(h[0][0] - 3.8, h[0][1] - 3.8, h[0][0] + 3.8, h[0][1] + 3.8) for h in holes if abs(h[1] - 3.2) < 0.01]
    obst = {n: [g for l in (F, B) for g in others(l, n)] + [Polygon([(q[0] - .3, q[1] - .3)] * 3) for q in ()] for n in ("GND", "GND_R")}
    own = [pad_shape(p, 0) for p in pads]
    hot = ("GEO_P", "GEO_N", "CAB_A", "CAB_B", "CAB_A_R", "CAB_B_R", "EARTH", "EARTH_R")
    surge = [pad_shape(p, 0) for p in pads if short(p.GetNetname()) in hot] + [LineString([XY(t.GetStart()), XY(t.GetEnd())]).buffer(um(t.GetWidth()) / 2) for t in tracks if short(t.GetNetname()) in hot]
    line = [(x, 12.6) for x in (87.6, 89.8, 93.6, 95.2)] + [(x, 14.9) for x in (87.6, 89.6, 91.4, 95.2)]
    for x, y in line + [(2 + 4 * i, 2 + 4 * j) for i in range(25) for j in range(25)]:
        n = "GND" if y < 70 else "GND_R"; q = Point(x, y)
        if any(z.contains(q) for z in no) or any(o.distance(q) < 0.3 + GAP + 0.05 for o in obst[n]) or any(o.distance(q) < 0.36 for o in own) or any(o.distance(q) < 1.15 for o in surge) or any(math.dist((x, y), h) < r / 2 + 0.15 + 0.45 for h, r in holes) or not (1 < x < 99 and 1 < y < 99):
            continue
        v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3)); v.SetNet([o for m, o in b.GetNetsByName().items() if short(m) == n][0]); b.Add(v); vias.append(v); holes.append(((x, y), 0.3)); k += 1
    print("stitching vias:", k)


stitch()
# ---------------------------------------------------------------- copper areas
AREAS = [  # net, layer, rectangle(s)
    ("GND", F, [(14, 0.6, 99.4, 69.3), (0.6, 0.6, 14, 8.2), (0.6, 63.4, 14, 69.3)]), ("GND", B, [(14, 0.6, 99.4, 69.3), (0.6, 0.6, 14, 8.2), (0.6, 63.4, 14, 69.3)]), ("GND", I1, [(0.6, 0.6, 99.4, 69.3)]),
    ("GND", I2, [(0.6, 0.6, 51.4, 69.3)]), ("+3V3", I2, [(52, 0.6, 99.4, 69.3)]),
    ("EARTH", F, [(0.6, 8.8, 12.6, 62.8), (12.6, 27.5, 13.6, 34.5)]), ("EARTH", B, [(0.6, 8.8, 12.6, 62.8), (12.6, 27.5, 13.6, 34.5)]),
    ("GND_R", F, [(13.4, 70.7, 99.4, 91.8), (31.4, 91.8, 99.4, 99.4)]), ("GND_R", B, [(13.4, 70.7, 99.4, 91.8), (29.4, 91.8, 99.4, 99.4)]), ("GND_R", I1, [(0.6, 70.7, 99.4, 99.4)]), ("GND_R", I2, [(0.6, 70.7, 99.4, 99.4)]),
    ("EARTH_R", F, [(0.6, 72.2, 12.6, 99.4), (12.6, 92.6, 30.6, 99.4)]), ("EARTH_R", B, [(0.6, 72.2, 12.6, 99.4), (12.6, 92.6, 28.6, 99.4)]),
]
EXTRA = {"EARTH": 0.8, "EARTH_R": 0.8, "SIREN_1": 2.5, "SIREN_2": 2.5, "SIREN_1F": 2.5, "GEO_P": 0.8, "GEO_N": 0.8, "CAB_A": 0.8, "CAB_B": 0.8, "CAB_A_R": 0.8, "CAB_B_R": 0.8}
SPOKE, THERM = 0.6, 0.35
NOTHERM = {"J8", "J14"}
netobj = {}
for name, x in b.GetNetsByName().items():
    netobj[short(name)] = x
report = []
prios = {"EARTH": 3, "EARTH_R": 3, "GND": 1, "GND_R": 1, "+3V3": 2}
done = {}
for n, layer, rects in AREAS:
    area = unary_union([box(*r) for r in rects])
    cut = []
    for f in b.GetFootprints():
        for p in f.Pads():
            pn = short(p.GetNetname()); hole = um(p.GetDrillSize().x)
            on = p.IsOnLayer(layer)
            if pn == n and pn:
                if on and hole and f.GetReference() not in NOTHERM and layer in (F, B, I1, I2):
                    x, y = XY(p.GetPosition()); r = max(um(p.GetSize().x), um(p.GetSize().y)) / 2
                    ring = box(x - r - THERM, y - r - THERM, x + r + THERM, y + r + THERM).difference(box(x - r + 0.05, y - r + 0.05, x + r - 0.05, y + r - 0.05))
                    cross = unary_union([box(x - SPOKE / 2, y - r - 1, x + SPOKE / 2, y + r + 1), box(x - r - 1, y - SPOKE / 2, x + r + 1, y + SPOKE / 2)])
                    cut.append(ring.difference(cross))
                continue
            g = max(GAP, EXTRA.get(n, 0) if pn not in ("GND", "GND_R", "") or n.startswith("EARTH") else 0, EXTRA.get(pn, 0))
            if on:
                cut.append(pad_shape(p, g))
            elif hole:
                cut.append(octagon(*XY(p.GetPosition()), hole / 2 + max(g, 0.3)))
    for t in tracks:
        tn = short(t.GetNetname())
        if t.GetLayer() == layer and tn != n:
            g = max(GAP, EXTRA.get(tn, 0), EXTRA.get(n, 0))
            if tn in ("RF_MOD", "RF_ANT"):
                g = 0.5
            cut.append(track_shape(XY(t.GetStart()), XY(t.GetEnd()), um(t.GetWidth()), g))
    for v in vias:
        vn = short(v.GetNetname())
        if vn != n:
            cut.append(octagon(*XY(v.GetPosition()), um(v.GetWidth(F)) / 2 + max(GAP, EXTRA.get(vn, 0), EXTRA.get(n, 0))))
    if layer in (F, B):                                      # mounting holes: room for the screw head
        for f in b.GetFootprints():
            if f.GetReference().startswith("H"):
                cut.append(octagon(*XY(f.GetPosition()), 3.4))
    if n == "GND":                                           # nothing under the light coupler's gap
        cut.append(box(44, 47.8, 51.2, 53.4))
    a = area.difference(unary_union(cut)); a = set_precision(a, 0.001)
    # drop slivers thinner than 0.25 mm, keeping straight edges
    a = a.buffer(-0.125, join_style=2, mitre_limit=3).buffer(0.125, join_style=2, mitre_limit=3)
    a = a.intersection(area).difference(unary_union(cut)); a = set_precision(a, 0.001)
    parts = [g for g in (a.geoms if hasattr(a, "geoms") else [a]) if g.geom_type == "Polygon" and g.area > 0.5]
    # keep only pieces with a via or a pin through the board; surface pads have their own way down
    links = [Point(*XY(v.GetPosition())) for v in vias if short(v.GetNetname()) == n] + [pad_shape(p, 0) for p in pads if short(p.GetNetname()) == n and p.IsOnLayer(layer) and p.GetDrillSize().x]
    kept = [g for g in parts if any(g.intersects(l) for l in links)]
    done[n, layer] = kept
    for g in kept:
        z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(netobj[n]); z.SetAssignedPriority(prios[n])
        z.SetMinThickness(mm(0.025)); z.SetLocalClearance(mm(0.15)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_NEVER)
        z.SetZoneName(f"{n} {b.GetLayerName(layer)}")
        o = z.Outline()
        for k, ring in enumerate([g.exterior] + list(g.interiors)):
            if k == 0:
                o.NewOutline()
            else:
                o.NewHole()
            EXT[0] = k == 0
            for x, y in square_up(ring):
                o.Append(V(x, y), -1, k - 1 if k else -1) if k == 0 else o.Append(V(x, y), 0, k - 1)
        b.Add(z)
    report.append((n, b.GetLayerName(layer), len(kept), round(sum(g.area for g in kept))))
for r in report:
    print("area", r)
for z in b.Zones():                      # the area is already cut to shape: use it as it is, corners included
    q = pcbnew.SHAPE_POLY_SET(z.Outline()); q.Fracture()
    z.SetFilledPolysList(z.GetLayer(), q); z.SetIsFilled(True); z.SetNeedRefill(False)
pcbnew.SaveBoard(path, b)
