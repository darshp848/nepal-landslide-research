"""Hand-made tracks (surge paths, antenna), plain supply planes for the autorouter, export to it."""
import os, sys, pcbnew
here = os.path.dirname(os.path.abspath(__file__)); K = os.path.dirname(here)
OX, OY = 50.0, 40.0
mm = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(mm(round(x + OX, 4)), mm(round(y + OY, 4)))
F, B, I1, I2 = pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu
b = pcbnew.LoadBoard(os.path.join(K, "valley-board.kicad_pcb"))


def net(n):
    for name, x in b.GetNetsByName().items():
        if str(name).split("/")[-1] == n:
            return x
    raise KeyError(n)


def track(n, layer, w, *pts):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(mm(w)); t.SetLayer(layer); t.SetNet(net(n)); t.SetLocked(True); b.Add(t)


def via(n, x, y, d=0.6, h=0.3):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(mm(d)); v.SetDrill(mm(h)); v.SetNet(net(n)); v.SetLocked(True); b.Add(v)


def pad(ref, num, k=0):
    q = [p for p in b.FindFootprintByReference(ref).Pads() if p.GetNumber() == str(num)][k].GetPosition()
    return (pcbnew.ToMM(q.x) - OX, pcbnew.ToMM(q.y) - OY)


# ---- surge paths, 1.5 mm and wider, top side
def surge(n, ref, pin, gref, gpin, w=1.5):
    a, c = pad(ref, pin), pad(gref, gpin)
    e = (c[0] - 3.2, c[1])                       # reach the long pad from its outer end
    d = abs(c[1] - a[1])
    track(n, F, w, a, (a[0] + d + (0.0), c[1]), e, c) if d < 6 else None


surge("GEO_P", "J4", 1, "GDT2", 1); surge("GEO_N", "J4", 2, "GDT2", 3)
surge("CAB_A", "J6", 3, "GDT1", 1); surge("CAB_B", "J6", 4, "GDT1", 3)
surge("CAB_A_R", "J12", 3, "GDT3", 1); surge("CAB_B_R", "J12", 4, "GDT3", 3)
track("RADAR_V", F, 1.5, pad("J6", 1), (7.4, 40.4), pad("D3", 1))
track("VCAB_IN_R", F, 1.5, pad("J12", 1), (5.8, 75.2), pad("D13", 1)); 
for n, y in (("EARTH", 17.6), ("EARTH", 51.3), ("EARTH_R", 87.7)):
    track(n, F, 1.6, (15.6, y), (10.4, y))
    for x in (9.6, 10.5, 11.4):
        for dy in (-0.45, 0.45):
            via(n, x, y + dy, 0.8, 0.4)
# ---- the two switching converters: capacitors straight at the pins, on the top side
x, y = pad("U7", 6); c = pad("C6", 1); track("+3V3", F, 0.25, (x, y), (x, y + 0.45)); track("+3V3", F, 1.0, (x, y + 0.95), c)
for dx, dy in ((-1.5, -0.1), (-1.5, 0.75), (1.5, 0.75)):
    via("+3V3", c[0] + dx, c[1] + dy); track("+3V3", F, 0.6, c, (c[0] + dx, c[1] + dy))
x, y = pad("U7", 10); c = pad("C4", 1); track("SYS", F, 0.25, (x, y), (x, y - 0.4)); track("SYS", F, 0.9, (x, y - 0.85), c)
x, y = pad("U8", 10); c = pad("C25", 1); track("VCAB_R", F, 0.25, (x, y), (x, y - 0.35)); track("VCAB_R", F, 0.8, (x, y - 0.75), c)
x, y = pad("U8", 6); c = pad("C26", 1); track("+3V3_R", F, 0.25, (x, y), (x, y + 0.35)); track("+3V3_R", F, 0.8, (x, y + 0.75), c)
# ---- antenna: 0.35 mm over the ground plane 0.21 mm below is 50 ohm (see docs/CALCULATIONS.md)
y = pad("U1", 12)[1]
track("RF_MOD", F, 0.35, pad("U1", 12), pad("C23", 1))
track("RF_ANT", F, 0.35, pad("C23", 2), pad("J5", 1))
l2, d10 = pad("L2", 1), pad("D10", 1)
track("RF_ANT", F, 0.35, l2, (l2[0], y)); track("RF_ANT", F, 0.35, d10, (d10[0], y))


# ---- every ground and 3.3 V pad gets its own way down to its plane, as short as there is room for
import math
from shapely.geometry import Point, LineString, box, Polygon
from shapely.ops import unary_union
SOLID = {"GND", "GND_R", "+3V3"}
sh = lambda x: str(x).split("/")[-1]
KEEP = []


def shapes():
    out = []
    for f in b.GetFootprints():
        for p in f.Pads():
            c = p.GetBoundingBox(); q = (pcbnew.ToMM(c.GetLeft()) - OX, pcbnew.ToMM(c.GetTop()) - OY, pcbnew.ToMM(c.GetRight()) - OX, pcbnew.ToMM(c.GetBottom()) - OY)
            g = box(*q); l = F if p.IsOnLayer(F) else B
            if p.IsOnLayer(l):
                e = p.GetEffectivePolygon(l, pcbnew.ERROR_INSIDE)
                g = unary_union([Polygon([(pcbnew.ToMM(e.Outline(k).CPoint(i).x) - OX, pcbnew.ToMM(e.Outline(k).CPoint(i).y) - OY) for i in range(e.Outline(k).PointCount())]) for k in range(e.OutlineCount())])
            out.append((g, sh(p.GetNetname()) or "-", f.GetReference(), p))
    for t in b.GetTracks():
        a = (pcbnew.ToMM(t.GetStart().x) - OX, pcbnew.ToMM(t.GetStart().y) - OY); e = (pcbnew.ToMM(t.GetEnd().x) - OX, pcbnew.ToMM(t.GetEnd().y) - OY)
        w = pcbnew.ToMM(t.GetWidth(F) if t.GetClass() == "PCB_VIA" else t.GetWidth()) / 2
        out.append(((Point(a) if a == e else LineString([a, e])).buffer(w), sh(t.GetNetname()), "track", t))
    return out


def fanout():
    S = shapes(); placed = []; fail = []; first = 0
    for ref, xs in {"U6": [(0, -0.45), (0, 0.45), (-0.6, -1.75), (0.6, -1.75), (0, -2.6), (-0.6, 1.75), (0.6, 1.75), (0, 2.6)], "U7": [(-0.3, -0.65), (0.3, -0.65), (-0.3, 0.65), (0.3, 0.65), (0, 0)]}.items():
        x0, y0 = [pcbnew.ToMM(v) for v in b.FindFootprintByReference(ref).GetPosition()]
        for dx, dy in xs:
            via("GND", x0 - OX + dx, y0 - OY + dy); placed.append((Point(x0 - OX + dx, y0 - OY + dy), "GND"))
    # ground pins beside a heat pad: straight inwards to it, so that the switching pins stay on the top side
    for ref, num in (("U6", 5), ("U7", 2), ("U7", 3), ("U7", 4), ("U7", 8)):
        a = pad(ref, num); c = pad(ref, 11); track("GND", F, 0.2, a, (c[0], a[1])); INWARD.add((ref, str(num)))
    a, c = pad("U8", 3), pad("U8", 8); track("GND_R", F, 0.25, a, c); INWARD.add(("U8", "8"))
    S = shapes(); first = len(S)
    more = [q for want in (("U8", "3"), ("U8", "2"), ("C25", "2"), ("C25", "2"), ("C26", "2"), ("C26", "2"), ("C4", "2"), ("C6", "2"), ("C31", "2")) for q in S if q[2] == want[0] and q[3].GetNumber() == want[1]]
    for turn, (g, n, ref, p) in enumerate(list(S) + more):        # `more`: extra vias where the converters switch
        if (ref, p.GetNumber() if ref != "track" else "") in INWARD:
            continue
        if n not in SOLID or ref == "track" or p.GetDrillSize().x or (ref in ("U6", "U7") and p.GetNumber() in ("11", "")):
            continue
        cx, cy = g.centroid.x, g.centroid.y; x0, y0, x1, y1 = g.bounds
        if n == "+3V3" and (cx < 52.4 or cy > 69):
            continue
        best = None
        for d in (0.42, 0.5, 0.6, 0.75, 0.9, 1.1, 1.4, 1.8, 2.3):
            cand = []
            for k in range(-4, 5):
                fx, fy = cx + k / 4 * (x1 - x0) / 2, cy + k / 4 * (y1 - y0) / 2
                cand += [(fx, y0 - d, abs(k)), (fx, y1 + d, abs(k)), (x0 - d, fy, abs(k)), (x1 + d, fy, abs(k))]
            for vx, vy, k in sorted([(round(q[0], 1), round(q[1], 1), q[2]) for q in cand], key=lambda c: c[2]):
                v = Point(vx, vy).buffer(0.3); ln = LineString([(min(max(vx, x0 + 0.1), x1 - 0.1), min(max(vy, y0 + 0.1), y1 - 0.1)), (vx, vy)])
                if not (0.8 < vx < 99.2 and 0.8 < vy < 99.2) or abs(vy - 70) < 1.0 or any(q[0] < vx < q[2] and q[1] < vy < q[3] for q in KEEP):
                    continue
                w = min(0.5, x1 - x0, y1 - y0); L = ln.buffer(w / 2)
                if any((o.distance(v) < (0.2 if m != n else 0.05)) or (m != n and o.distance(L) < 0.18) for o, m, r, q in S if q is not p):
                    continue
                if any(o.distance(Point(vx, vy)) < 0.85 or (m != n and o.distance(L) < 0.5) for o, m in placed):
                    continue
                vx, vy = round(vx, 1), round(vy, 1)
                best = (vx, vy, w, (min(max(vx, x0 + 0.1), x1 - 0.1), min(max(vy, y0 + 0.1), y1 - 0.1))); break
            if best:
                break
        if not best and turn >= first:
            print("no room for an extra via at", ref); continue
        if not best:
            fail.append((ref, p.GetNumber(), n)); continue
        vx, vy, w, a = best
        track(n, F, w, a, (vx, vy)); via(n, vx, vy); placed.append((Point(vx, vy), n))
        S.append((Point(vx, vy).buffer(0.3), n, "track", None)); S.append((LineString([a, (vx, vy)]).buffer(w / 2), n, "track", None))
        p._done = True; DONE.add((ref, p.GetNumber()))
    print("ways down:", len(placed), "without:", fail)


DONE = set(); INWARD = set()
KEEP += [(0, 8, 14, 63.2), (0, 72, 13, 100), (13, 92, 30.6, 100), (43.4, 47.0, 51.8, 53.8), (44, 53, 62, 62)]
fanout()


# ---------------------------------------------------------------- task for gen/router.cpp
QUIET = ["GEO_P", "GEO_N", "GEO_P1", "GEO_N1", "GEO_T1", "GEO_B1", "AIN0", "AIN1", "AIN2", "VMID", "+3V0A", "LDO_IN"]
EARTHY = ["GEO_P", "GEO_N", "CAB_A", "CAB_B", "CAB_A_R", "CAB_B_R", "RADAR_V", "VCAB_R", "VCAB_IN_R"]
WIDE = ["SYS", "VBAT", "BAT_IN", "BAT_F", "PV_IN", "PV_D", "+3V3_R", "RADAR_SW", "RADAR_D", "RADAR_V", "VCAB_R", "VCAB_IN_R", "SIREN_1", "SIREN_2", "SIREN_1F", "+3V3", "GEO_P", "GEO_N", "V33_LX1", "V33_LX2", "LX1_R", "LX2_R"]
HOT = ["GEO_P", "GEO_N", "CAB_A", "CAB_B", "CAB_A_R", "CAB_B_R", "SIREN_1", "SIREN_2", "SIREN_1F"]
SKIP = {"GND", "GND_R", "EARTH", "EARTH_R", "", "-"}
S = shapes(); full = {}
for f in b.GetFootprints():
    for p in f.Pads():
        full[sh(p.GetNetname())] = str(p.GetNetname())
parent = list(range(len(S)))


def find(i):
    while parent[i] != i:
        parent[i] = parent[parent[i]]; i = parent[i]
    return i


lay = []
for g, n, ref, o in S:
    if ref == "track":
        lay.append(2 if o.GetClass() == "PCB_VIA" else 0 if o.GetLayer() == F else 1)
    else:
        lay.append(2 if o.IsOnLayer(F) and o.IsOnLayer(B) else 0 if o.IsOnLayer(F) else 1 if o.IsOnLayer(B) else 9)
idx = {}
for i, s in enumerate(S):
    idx.setdefault(s[1], []).append(i)
for n, li in idx.items():
    if n in SKIP:
        continue
    for i in li:
        for j in li:
            if i < j and lay[i] != 9 and lay[j] != 9 and (lay[i] == lay[j] or 2 in (lay[i], lay[j])) and S[i][0].distance(S[j][0]) < 0.01:
                parent[find(i)] = find(j)
    if n == "+3V3":                       # everything that reaches the plane is one piece already
        plane = [i for i in li if (lay[i] == 2 and S[i][0].centroid.x > 52.4)]
        for i in plane:
            parent[find(i)] = find(plane[0])
with open(sys.argv[1], "w") as o:
    for i, (g, n, ref, x) in enumerate(S):
        if lay[i] == 9:
            continue
        if ref != "track" and x.GetShape() == pcbnew.PAD_SHAPE_CIRCLE:
            g = g.centroid.buffer(g.bounds[2] / 2 - g.bounds[0] / 2, 4)
        if g.geom_type != "Polygon":
            g = g.convex_hull
        grow = 0.35 if n in ("RF_MOD", "RF_ANT") else 0.31 if n in HOT else 0.0
        if ref == "track" and x.GetClass() == "PCB_VIA":     # tracks shall end in the middle of a via
            c0 = g.centroid; grow += (g.bounds[2] - g.bounds[0]) / 2 - 0.06; g = Polygon([(c0.x - .06, c0.y - .06), (c0.x + .06, c0.y - .06), (c0.x + .06, c0.y + .06), (c0.x - .06, c0.y + .06)])
        c = list(g.simplify(0.005).exterior.coords)[:-1]
        netless = n == "-"
        if ref.startswith("H") and ref[1:].isdigit():
            grow = 1.8; 
        o.write(f"S {n if not netless else 'NC%d' % i} {lay[i]} {find(i)} {grow} {len(c)} " + " ".join(f"{a:.4f} {e:.4f}" for a, e in c) + "\n")
    Z = [(2, 0, 8, 13.2, 63.2, 3, EARTHY), (2, 0, 72, 13, 100, 3, EARTHY), (2, 13, 92, 30.6, 100, 3, []), (2, 0, 69.2, 100, 70.8, 3, []), (2, 43.6, 47.4, 51.6, 53.4, 3, []),
         (1, 84, 9.5, 100, 18, 1, []), (0, 86.6, 14.5, 92, 18, 3, []), (0, 86.6, 9, 90.2, 13, 3, []),
         (2, 13, 0, 43.8, 35.6, 3, QUIET), (2, 0, 0, 13.4, 8, 3, []),
         (0, 43, 54, 62, 69, 3, ["SIREN_1", "SIREN_2", "SIREN_1F", "PV_IN"]), (1, 43, 53, 62, 69, 3, ["SIREN_1", "SIREN_2", "SIREN_1F"])]
    for l, x0, y0, x1, y1, k, ok in Z:
        o.write(f"Z {l} {x0} {y0} {x1} {y1} {k} {len(ok)} {' '.join(ok)}\n")
    for n in HOT:
        o.write(f"H {n}\n")
    for n in WIDE:
        o.write(f"W {n}\n")
    for n in sorted(idx):
        if n not in SKIP:
            o.write(f"R {n}\n")
pcbnew.SaveBoard(os.path.join(K, "valley-board.kicad_pcb"), b)
print("router task written")
