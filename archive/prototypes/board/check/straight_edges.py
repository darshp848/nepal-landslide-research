"""Pass mark P9: walks every filled copper area of the finished board file.
Every edge must be horizontal, vertical or at 45 degrees. Run with /usr/bin/python3 (needs pcbnew)."""
import os, sys, pcbnew
b = pcbnew.LoadBoard(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../kicad/valley-board.kicad_pcb"))
edges = odd = short = 0; worst = []
for z in b.Zones():
    for l in z.GetLayerSet().Seq():
        f = z.GetFilledPolysList(l)
        for k in range(f.OutlineCount()):
            rings = [f.Outline(k)] + [f.Hole(k, h) for h in range(f.HoleCount(k))]
            for r in rings:
                n = r.PointCount()
                for i in range(n):
                    a, c = r.CPoint(i), r.CPoint((i + 1) % n); dx, dy = abs(a.x - c.x), abs(a.y - c.y)
                    edges += 1
                    if min(dx, dy, abs(dx - dy)) > 2000:          # 2 micrometres
                        odd += 1; worst.append((max(dx, dy) / 1e6, z.GetZoneName(), a.x / 1e6 - 50, a.y / 1e6 - 40))
                    if 0 < max(dx, dy) < 60000:
                        short += 1
print(f"{b.GetAreaCount()} areas, {edges} edges, {odd} not straight in the sense of the mark, {short} shorter than 0.06 mm")
for w in sorted(worst, reverse=True)[:8]:
    print("  %.3f mm  %s at %.2f, %.2f" % w)
sys.exit(odd > 0)
