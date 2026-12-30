"""Printed text on the board: (text, x, y, size). Reference names are placed by names() below."""
import pcbnew
from shapely.geometry import box
TEXTS = [
    ("VALLEY UNIT  main half", 25, 65.0, 1.1), ("rev A, not built, not a warning system", 25, 67.0, 0.8),
    ("GEOPHONE  + - shield", 7.4, 8.2, 0.8), ("EARTH", 13.4, 28.2, 0.8), ("cable J6 from the top: V G A B shield", 25.5, 62.6, 0.8),
    ("SIREN 12 V only", 49.1, 68.4, 0.8), ("+ PANEL -", 62.9, 68.4, 0.8), ("+ CELLS 3.2 V -", 76.6, 68.4, 0.8), ("CELL NTC", 87.0, 63.6, 0.8),
    ("G V SCL SDA", 60.4, 0.9, 0.7), ("G V RX TX BOOT RST", 75.4, 0.9, 0.7), ("BOOT", 88.7, 0.9, 0.7), ("ANT 868", 95.5, 19.2, 0.8), ("TEST", 80, 34.6, 0.9),
    ("cut along the groove", 79, 72.2, 0.8), ("cable J12 from the top: V G A B shield", 77, 97.4, 0.8), ("3V3", 76.0, 78.0, 0.8), ("GND", 76.0, 80.54, 0.8), ("radar TX", 77.4, 83.08, 0.8), ("radar RX", 77.4, 85.62, 0.8),
    ("Check the radar's pin order first", 78, 89.5, 0.8), ("EARTH", 28.6, 92.4, 0.8), ("R41 bridge, cut to test", 24.0, 33.3, 0.7), ("RADAR HALF rev A", 76, 93.5, 1.0),
]


def names(b, OX, OY):
    mm = pcbnew.ToMM
    B = lambda i, g=0.0: (lambda q: box(mm(q.GetLeft()) - g, mm(q.GetTop()) - g, mm(q.GetRight()) + g, mm(q.GetBottom()) + g))(i.GetBoundingBox())
    block = []
    for f in b.GetFootprints():
        for p in f.Pads():
            block.append(B(p, 0.1))
        for g in f.GraphicalItems():
            if g.GetLayer() == pcbnew.F_SilkS and g.GetClass() == "PCB_SHAPE":
                block.append(B(g, 0.1) if g.GetShape() == pcbnew.SHAPE_T_SEGMENT or g.GetShape() == pcbnew.SHAPE_T_POLY else B(g, 0))
    for d in b.GetDrawings():
        if d.GetClass() == "PCB_TEXT" and d.GetLayer() == pcbnew.F_SilkS:
            block.append(B(d, 0.1))
    block.append(box(OX, OY + 69, OX + 100, OY + 71))
    bad = []
    for f in sorted(b.GetFootprints(), key=lambda f: f.GetReference()):
        r = f.Reference()
        if not r.IsVisible():
            continue
        r.SetKeepUpright(True)
        c = f.GetCourtyard(pcbnew.F_CrtYd).BBox(); x0, y0, x1, y1 = mm(c.GetLeft()), mm(c.GetTop()), mm(c.GetRight()), mm(c.GetBottom()); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        ok = False
        for size in (0.8, 0.7):
            r.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size), pcbnew.FromMM(size))); r.SetTextThickness(pcbnew.FromMM(0.12 if size > 0.75 else 0.11))
            for ang in (0, 90):
                r.SetTextAngleDegrees(ang); r.SetHorizJustify(0); r.SetVertJustify(0)
                q = r.GetBoundingBox(); w, h = mm(q.GetWidth()) / 2, mm(q.GetHeight()) / 2
                cand = [(cx, y0 - h + 0.15 - d) for d in (0, .3)] + [(cx, y1 + h - 0.15 + d) for d in (0, .3)] + [(x0 - w - d, cy) for d in (0, .3)] + [(x1 + w + d, cy) for d in (0, .3)]
                cand += [(cx, cy)] + [(X, Y) for X in (x0 + w, x1 - w, x0 - w, x1 + w, cx) for Y in (y0 - h, y1 + h, y0 + h, y1 - h, cy)] + [(cx, y0 - h - 1), (cx, y1 + h + 1), (x0 - w - 1, cy), (x1 + w + 1, cy)]
                for x, y in cand:
                    t = box(x - w, y - h, x + w, y + h)
                    if x - w < OX + 0.4 or x + w > OX + 99.6 or y - h < OY + 0.4 or y + h > OY + 99.6 or any(t.intersects(o) for o in block):
                        continue
                    r.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))); block.append(t); ok = True; break
                if ok:
                    break
            if ok:
                break
        if not ok:
            bad.append(f.GetReference()); r.SetVisible(False)
    print("names without room (see the assembly drawing):", bad)
