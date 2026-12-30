"""Small writer for KiCad schematics: parts, wires, labels; junctions are found by itself."""
import uuid
from symlib import LIB, U

NS = uuid.UUID("6f1d0c1e-0000-4000-8000-56414c4c4559")
uid = lambda *a: str(uuid.uuid5(NS, "/".join(map(str, a))))
ROOT = uid("root")
PRJ = "valley-board"


def f(v):
    return f"{round(v * U, 4):g}"


def fx(size=1.27, hide=False, just=None, bold=False):
    j = f" (justify {just})" if just else ""
    return f"(effects (font (size {size} {size}){' (bold yes)' if bold else ''}){j}{' (hide yes)' if hide else ''})"


def turn(x, y, rot):
    """library point (y up) to sheet offset (y down)"""
    x, y = {0: (x, y), 90: (-y, x), 180: (-x, -y), 270: (y, -x)}[rot]
    return x, -y


PAPER = {"A4": '"A4"', "A3w": '"User" 420 250'}


class Sheet:
    pwr = 0

    def __init__(self, name, title, page, paper, meta):
        self.name, self.title, self.page, self.paper, self.meta = name, title, page, paper, meta
        self.uuid = uid("sheet", name)
        self.items, self.wires, self.parts, self.pinpts, self.labels = [], [], {}, [], []

    # ---- parts
    def part(self, ref, sym, x, y, rot=0, value=None, tx=None):
        s = LIB[sym]
        self.parts[ref] = (s, x, y, rot)
        m = self.meta.get(ref, {})
        value = value or m.get("value") or sym
        dnp = m.get("dnp", False)
        for p in s.pins:
            dx, dy = turn(p[3], p[4], rot)
            self.pinpts.append((x + dx, y + dy))
        hw, hh = s.half
        if s.power:
            rp, vp, j = (x, y), (x, y + (3.4 if s.name.startswith(("GND", "EARTH")) else -2.6)), None
            if rot in (90, 270):
                right = (rot == 90) == s.name.startswith(("GND", "EARTH"))
                vp, j = (x + (4.5 if right else -4.5), y), None
            elif rot == 180:
                vp = (x, y + 2.8)
        elif tx:
            rp, vp, j = (x + tx[0], y + tx[1]), (x + tx[0], y + tx[1] + 1.7), "left"
        elif rot in (90, 270) and hh < 4:
            rp, vp, j = (x + hh + 0.8, y - 0.8), (x + hh + 0.8, y + 0.9), "left"
        else:
            rp, vp, j = (x, y - hh - 1.1), (x, y + hh + 1.2), None
        if s.name in ("TP", "LUG", "SMA") and not tx:
            rp, vp, j = (x + 1.6, y - (hh if rot == 0 else -hh) + 0.4), (x + 1.6, y - (hh if rot == 0 else -hh) + 2), "left"
        # text angle: KiCad turns field text with the symbol
        ta = 90 if rot in (90, 270) else 0
        if rot == 270 and j == "left":
            j = "left"
        if rot in (180,) and j == "left":
            j = "right"
        u = uid(self.name, ref)
        o = [f'(symbol (lib_id "valley:{sym}") (at {f(x)} {f(y)} {rot}) (unit 1) (exclude_from_sim no) '
             f'(in_bom {"no" if s.power or s.name in ("TP", "JP3") or ref == "R41" else "yes"}) (on_board {"no" if s.power else "yes"}) (dnp {"yes" if dnp else "no"}) (uuid "{u}")']
        o.append(f'(property "Reference" "{ref}" (at {f(rp[0])} {f(rp[1])} {ta}) {fx(1.1, s.power, j)})')
        o.append(f'(property "Value" "{value}{" (not fitted)" if dnp else ""}" (at {f(vp[0])} {f(vp[1])} {ta}) {fx(1.1, s.name == "PWR_FLAG", j)})')
        for k, v in (("Footprint", m.get("fp", "")), ("Datasheet", m.get("ds", "")), ("Description", m.get("desc", "")), ("MPN", m.get("mpn", "")), ("Manufacturer", m.get("maker", ""))):
            if k in ("MPN", "Manufacturer") and (s.power or not v):
                continue
            o.append(f'(property "{k}" "{v}" (at {f(x)} {f(y)} 0) {fx(hide=True)})')
        for p in s.pins:
            o.append(f'(pin "{p[1]}" (uuid "{uid(self.name, ref, p[1])}"))')
        o.append(f'(instances (project "{PRJ}" (path "/{ROOT}/{self.uuid}" (reference "{ref}") (unit 1)))))')
        self.items.append("\n".join(o))
        return self

    def p(self, ref, pin):
        s, x, y, rot = self.parts[ref]
        for q in s.pins:
            if q[1] == str(pin) or q[2] == pin:
                dx, dy = turn(q[3], q[4], rot)
                return (x + dx, y + dy)
        raise KeyError((ref, pin))

    def power(self, net, x, y, rot=0):
        Sheet.pwr += 1
        self.part(f"#PWR{Sheet.pwr:03d}", net, x, y, rot, net)

    def flag(self, x, y, rot=0):
        Sheet.pwr += 1
        self.part(f"#FLG{Sheet.pwr:03d}", "PWR_FLAG", x, y, rot)

    # ---- wires; points joined by straight lines, corners given by the caller
    def w(self, *pts):
        for a, b in zip(pts, pts[1:]):
            if a == b:
                continue
            assert a[0] == b[0] or a[1] == b[1], (self.name, a, b)
            self.wires.append((a, b))

    def nc(self, *pts):
        for x, y in pts:
            self.items.append(f'(no_connect (at {f(x)} {f(y)}) (uuid "{uid(self.name, "nc", x, y)}"))')

    def lab(self, net, x, y, ang=0, shape="passive"):
        j = {0: "left", 180: "right", 90: "left", 270: "right"}[ang]
        self.labels.append((x, y))
        self.items.append(f'(global_label "{net}" (shape {shape}) (at {f(x)} {f(y)} {ang}) (fields_autoplaced yes) {fx(1.1, just=j)} (uuid "{uid(self.name, "gl", net, x, y)}") '
                          f'(property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at 0 0 0) {fx(hide=True)}))')

    def loc(self, net, x, y):
        self.labels.append((x, y))
        self.items.append(f'(label "{net}" (at {f(x)} {f(y)} 0) (fields_autoplaced yes) {fx(1.0, just="left bottom")} (uuid "{uid(self.name, "ll", net, x, y)}"))')

    def note(self, s, x, y, size=1.27, bold=False):
        s = s.replace("\n", "\\n")
        self.items.append(f'(text "{s}" (exclude_from_sim no) (at {f(x)} {f(y)} 0) {fx(size, just="left top", bold=bold)} (uuid "{uid(self.name, "t", x, y)}"))')

    def frame(self, x0, y0, x1, y1, title):
        self.items.append(f'(rectangle (start {f(x0)} {f(y0)}) (end {f(x1)} {f(y1)}) (stroke (width 0.15) (type dash) (color 120 120 120 1)) (fill (type none)) (uuid "{uid(self.name, "r", x0, y0)}"))')
        self.note(title, x0 + 1, y0 + 1, 1.8, True)

    # ---- short cuts
    def shunt(self, ref, sym, x, y, to="GND", flip=False):
        """vertical part, upper end on (x,y), lower end on a ground sign; diodes: cathode up"""
        self.part(ref, sym, x, y + 3, 270 if not flip else 90)
        if to:
            self.power(to, x, y + 6)

    def pull(self, ref, sym, x, y, rail):
        """vertical part, lower end on (x,y), upper end on a supply sign"""
        self.part(ref, sym, x, y - 3, 270)
        self.power(rail, x, y - 6)

    def out(self):
        # junctions
        ends = {}
        for a, b in self.wires:
            for q in (a, b):
                ends[q] = ends.get(q, 0) + 1
        for q in self.pinpts:
            ends[q] = ends.get(q, 0) + 1
        inner = lambda q, a, b: (a[0] == b[0] == q[0] and min(a[1], b[1]) < q[1] < max(a[1], b[1])) or (a[1] == b[1] == q[1] and min(a[0], b[0]) < q[0] < max(a[0], b[0]))
        j = []
        for q, n in ends.items():
            through = any(inner(q, a, b) for a, b in self.wires)
            if n >= 3 or (through and n >= 1):
                j.append(q)
        used = sorted({s.name for s, *_ in self.parts.values()})
        o = [f'(kicad_sch (version 20231120) (generator "eeschema") (generator_version "8.0") (uuid "{self.uuid if self.name != "root" else ROOT}") (paper {PAPER[self.paper]})',
             f'(title_block (title "{self.title}") (date "2026-12-24") (rev "A, for review") (company "Research prototype. Not a warning system.") (comment 1 "Not built, not measured. Order nothing before a person has reviewed it."))',
             "(lib_symbols " + "\n".join(LIB[n].sexpr("valley:") for n in used) + ")"]
        o += [f'(junction (at {f(x)} {f(y)}) (diameter 0) (color 0 0 0 0) (uuid "{uid(self.name, "j", x, y)}"))' for x, y in sorted(j)]
        o += [f'(wire (pts (xy {f(a[0])} {f(a[1])}) (xy {f(b[0])} {f(b[1])})) (stroke (width 0) (type default)) (uuid "{uid(self.name, "w", a, b, k)}"))' for k, (a, b) in enumerate(self.wires)]
        o += self.items
        return o
