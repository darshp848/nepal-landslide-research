"""Own schematic symbols, drawn here so that the project needs no other library.
Unit: 1 u = 1.27 mm. Library coordinates have y pointing up."""
U = 1.27


def f(v):
    return f"{round(v * U, 4):g}"


def fx(size=1.27, hide=False, just=None):
    j = f" (justify {just})" if just else ""
    return f"(effects (font (size {size} {size})){j}{' (hide yes)' if hide else ''})"


def pin(kind, num, name, x, y, ang, length=2):
    return (f'(pin {kind} line (at {f(x)} {f(y)} {ang}) (length {f(length)}) '
            f'(name "{name}" {fx()}) (number "{num}" {fx(1.0)}))')


def line(*pts, w=0.2, fill="none"):
    return ("(polyline (pts " + " ".join(f"(xy {f(x)} {f(y)})" for x, y in pts) +
            f") (stroke (width {w}) (type default)) (fill (type {fill})))")


def rect(x0, y0, x1, y1, fill="none", w=0.2):
    return (f"(rectangle (start {f(x0)} {f(y0)}) (end {f(x1)} {f(y1)}) "
            f"(stroke (width {w}) (type default)) (fill (type {fill})))")


def circle(x, y, r, fill="none"):
    return f"(circle (center {f(x)} {f(y)}) (radius {f(r)}) (stroke (width 0.2) (type default)) (fill (type {fill})))"


def text(s, x, y, size=1.27):
    return f'(text "{s}" (at {f(x)} {f(y)} 0) {fx(size)})'


class Sym:
    def __init__(self, name, graphics, pins, ref="U", hide_num=False, hide_name=False, power=False, half=(4, 4)):
        self.name, self.graphics, self.ref = name, graphics, ref
        self.pins = pins  # list of (kind, num, name, x, y, ang, length)
        self.hide_num, self.hide_name, self.power, self.half = hide_num, hide_name, power, half

    def sexpr(self, prefix=""):
        n = self.name
        o = [f'(symbol "{prefix}{n}"']
        if self.power:
            o.append("(power)")
        if self.hide_num:
            o.append("(pin_numbers hide)")
        o.append(f"(pin_names (offset 0.6){' hide' if self.hide_name else ''})")
        o.append("(exclude_from_sim no) (in_bom %s) (on_board %s)" % (("no", "no") if self.power else ("yes", "yes")))
        o.append(f'(property "Reference" "{self.ref}" (at 0 {f(self.half[1] + 2)} 0) {fx(hide=self.power)})')
        o.append(f'(property "Value" "{n}" (at 0 {f(-self.half[1] - 2)} 0) {fx()})')
        o.append(f'(property "Footprint" "" (at 0 0 0) {fx(hide=True)})')
        o.append(f'(property "Datasheet" "" (at 0 0 0) {fx(hide=True)})')
        o.append(f'(property "Description" "" (at 0 0 0) {fx(hide=True)})')
        o.append(f'(symbol "{n}_0_1" {" ".join(self.graphics)})')
        o.append(f'(symbol "{n}_1_1" {" ".join(pin(*p) for p in self.pins)})')
        o.append(")")
        return "\n".join(o)


LIB = {}


def add(s):
    LIB[s.name] = s


def box(name, left, right, hw=9, ref="U"):
    """left/right: rows from top to bottom, None or (kind, number, name)."""
    n = max(len(left), len(right))
    pins = []
    for i, p in enumerate(left):
        if p:
            pins.append((p[0], p[1], p[2], -hw - 2, (n - 1) - 2 * i, 0, 2))
    for i, p in enumerate(right):
        if p:
            pins.append((p[0], p[1], p[2], hw + 2, (n - 1) - 2 * i, 180, 2))
    add(Sym(name, [rect(-hw, n + 0.5, hw, -n - 0.5, "background", 0.25)], pins, ref, half=(hw, n + 0.5)))


P, I, O, B, PI, PO, OC, NC = "passive", "input", "output", "bidirectional", "power_in", "power_out", "open_collector", "no_connect"

# ---- small parts: horizontal as drawn; pin 1 left
two = lambda a="1", b="2", na="~", nb="~": [(P, a, na, -3, 0, 0, 1), (P, b, nb, 3, 0, 180, 1)]
small = dict(hide_num=True, hide_name=True, half=(2, 1.2))
add(Sym("R", [rect(-2, 0.8, 2, -0.8)], two(), "R", **small))
add(Sym("C", [line((-0.4, 1.5), (-0.4, -1.5), w=0.4), line((0.4, 1.5), (0.4, -1.5), w=0.4), line((-2, 0), (-0.4, 0)), line((0.4, 0), (2, 0))], two(), "C", **small))
add(Sym("CP", [line((-0.4, 1.5), (-0.4, -1.5), w=0.4), line((0.4, 1.5), (0.4, -1.5), w=0.4), line((-2, 0), (-0.4, 0)), line((0.4, 0), (2, 0)),
               line((-1.6, 1.4), (-1.0, 1.4)), line((-1.3, 1.7), (-1.3, 1.1))], two(), "C", **small))
import math
arc = [(-2 + k / 6, 0.7 * abs(math.sin(math.pi * k / 6))) for k in range(25)]
add(Sym("L", [line(*arc)], two(), "L", **small))
DI = [line((1, 1), (1, -1), (-1, 0), (1, 1), fill="outline"), line((-2, 0), (-1, 0)), line((1, 0), (2, 0))]
dp = two("1", "2", "K", "A")
add(Sym("D", DI + [line((-1, 1.1), (-1, -1.1), w=0.3)], dp, "D", **small))
add(Sym("TVS", DI + [line((-1.4, 1.4), (-1, 1.1), (-1, -1.1), (-0.6, -1.4), w=0.3)], dp, "D", **small))
add(Sym("LED", DI + [line((-1, 1.1), (-1, -1.1), w=0.3), line((0, 1.3), (-0.8, 2.3)), line((0.8, 1.3), (0, 2.3))], dp, "D", **small))
add(Sym("TVS_BI", [line((0, 0), (-1.6, 1), (-1.6, -1), (0, 0), fill="outline"), line((0, 0), (1.6, 1), (1.6, -1), (0, 0), fill="outline"),
                   line((-0.4, 1.4), (0, 1.1), (0, -1.1), (0.4, -1.4), w=0.3), line((-2, 0), (-1.6, 0)), line((1.6, 0), (2, 0))], two(), "D", **small))
add(Sym("FUSE", [rect(-2, 0.7, 2, -0.7), line((-2, 0), (2, 0))], two(), "F", **small))
add(Sym("TP", [circle(0, 2, 0.6), line((0, 0), (0, 1.4))], [(P, "1", "~", 0, 0, 90, 0)], "TP", hide_num=True, hide_name=True, half=(1, 2.5)))
add(Sym("LUG", [circle(0, 3, 1), circle(0, 3, 0.4), line((0, 0), (0, 2))], [(P, "1", "~", 0, 0, 90, 0)], "J", hide_num=True, hide_name=True, half=(1, 4)))
add(Sym("SW", [circle(-1.6, 0, 0.3), circle(1.6, 0, 0.3), line((-1.8, 0.9), (1.8, 0.9)), line((0, 0.9), (0, 1.8)), line((-2, 0), (-1.9, 0)), line((1.9, 0), (2, 0))], two(), "SW", **small))
# transistors: gate below, drain left, source right as drawn
FETP = [(P, "3", "D", -4, 0, 0, 2), (P, "2", "S", 4, 0, 180, 2), (I, "1", "G", 0, -4, 90, 2)]
FG = [line((-1.4, -2), (1.4, -2)), line((-2, 0), (-1.2, 0), (-1.2, -1.4)), line((2, 0), (1.2, 0), (1.2, -1.4)), line((-1.7, -1.4), (-0.7, -1.4), w=0.35), line((-0.5, -1.4), (0.5, -1.4), w=0.35),
      line((0.7, -1.4), (1.7, -1.4), w=0.35), line((-1.2, 0), (-1.2, 1.2), (1.2, 1.2), (1.2, 0))]
add(Sym("PMOS", FG + [line((-0.5, 1.8), (-0.5, 0.6), (0.6, 1.2), (-0.5, 1.8), fill="outline"), line((0.6, 1.8), (0.6, 0.6), w=0.3)], FETP, "Q", hide_name=False, half=(2, 2)))
add(Sym("NMOS", FG + [line((0.5, 1.8), (0.5, 0.6), (-0.6, 1.2), (0.5, 1.8), fill="outline"), line((-0.6, 1.8), (-0.6, 0.6), w=0.3)], FETP, "Q", half=(2, 2)))
# pair of diodes between two rails, signal in the middle at the origin
add(Sym("BAV199", [line((0, 5), (0, -5)), line((-1, 1.5), (1, 1.5), (0, 3.3), (-1, 1.5), fill="outline"), line((-1, 3.3), (1, 3.3), w=0.3),
                   line((-1, -3.3), (1, -3.3), (0, -1.5), (-1, -3.3), fill="outline"), line((-1, -1.5), (1, -1.5), w=0.3), circle(0, 0, 0.25, "outline")],
        [(P, "1", "A", 0, -6, 90, 1), (P, "2", "K", 0, 6, 270, 1), (P, "3", "~", 0, 0, 0, 0)], "D", hide_name=True, half=(1.5, 5)))
add(Sym("SM712", [rect(-3, 2, 3, -2, "background"), text("TVS", 0, 0)],
        [(P, "1", "IO1", -2, 4, 270, 2), (P, "2", "IO2", 2, 4, 270, 2), (P, "3", "G", 0, -4, 90, 2)], "D", hide_name=True, half=(3, 2)))
add(Sym("GDT3", [rect(-3, 1.6, 3, -1.6, "background"), line((-3, 0), (-1.2, 0), w=0.3), line((3, 0), (1.2, 0), w=0.3), line((0, -1.6), (0, 0.6), w=0.3), circle(-1.9, 0.8, 0.3, "outline"), circle(1.9, 0.8, 0.3, "outline")],
        [(P, "1", "a", -5, 0, 0, 2), (P, "2", "E", 0, -4, 90, 2.4), (P, "3", "b", 5, 0, 180, 2)], "GDT", hide_name=True, half=(3, 2)))
add(Sym("OPTOMOS", [rect(-6, 3, 6, -3, "background"), line((-4, 2), (-4, 0.8)), line((-4.8, 0.8), (-3.2, 0.8), (-4, -0.8), (-4.8, 0.8), fill="outline"), line((-4.8, -0.8), (-3.2, -0.8), w=0.3), line((-4, -0.8), (-4, -2)),
                    line((-6, 2), (-4, 2)), line((-6, -2), (-4, -2)), line((-2.6, 0.6), (-1.2, 0.6)), line((-2.6, -0.4), (-1.2, -0.4)),
                    line((6, 2), (3, 2), (3, 0.8)), line((6, -2), (3, -2), (3, -0.8)), line((3, 0.8), (4.2, -0.6), w=0.3)],
        [(P, "1", "A", -8, 2, 0, 2), (P, "2", "K", -8, -2, 0, 2), (P, "4", "D", 8, 2, 180, 2), (P, "3", "D", 8, -2, 180, 2)], "U", hide_name=True, half=(6, 3)))
add(Sym("SMA", [circle(0, 0, 1.6), circle(0, 0, 0.4, "outline"), line((-2, 0), (-0.4, 0)), line((0, -1.6), (0, -2))],
        [(P, "1", "In", -4, 0, 0, 2), (P, "2", "Ext", 0, -4, 90, 2)], "J", hide_name=True, half=(2, 2)))
add(Sym("JP3", [circle(-3, 0, 0.5), circle(0, 0, 0.5), circle(3, 0, 0.5), line((-2.5, 0), (-0.5, 0), w=0.6)],
        [(P, "1", "A", -5, 0, 0, 1.5), (P, "2", "C", 0, -3, 90, 2.5), (P, "3", "B", 5, 0, 180, 1.5)], "JP", hide_name=True, half=(3, 1)))


def conn(name, labels, side="R", hw=5):
    rows = [(P, str(i + 1), l) for i, l in enumerate(labels)]
    box(name, rows if side == "L" else [], rows if side == "R" else [], hw, "J")


conn("CONN_SOLAR", ["PANEL+", "PANEL-"])
conn("CONN_CELLS", ["CELL+", "CELL-"])
conn("CONN_NTC", ["NTC", "NTC"])
conn("CONN_GEO", ["PLUS", "MINUS", "SHIELD"])
conn("CONN_CABLE", ["V+", "GND", "A", "B", "SHIELD"], hw=5)
conn("CONN_CABLE_L", ["V+", "GND", "A", "B", "SHIELD"], "L", 5)
conn("CONN_SIREN", ["OUT1", "OUT2"], "L")
conn("CONN_SERVICE", ["GND", "3V3", "RX in", "TX out", "BOOT0", "RESET"], hw=6)
conn("CONN_I2C", ["GND", "3V3", "SCL", "SDA"])
conn("CONN_RADAR", ["3V3", "GND", "radar TX", "radar RX"], "L", 6)
conn("CONN_BOOT", ["BOOT0", "3V3"], "R", 5)
box("CONN_SWD", [(P, "1", "VTref"), (P, "3", "GND"), (P, "5", "GND"), (P, "7", "KEY"), (P, "9", "GND")],
    [(P, "2", "SWDIO"), (P, "4", "SWCLK"), (P, "6", "SWO"), (P, "8", "NC"), (P, "10", "RESET")], 7, "J")

box("BQ25185", [(PI, "10", "IN"), None, None, None, None, None, (P, "6", "TS/MR"), None, (P, "7", "ILIM/VSET"), (P, "8", "ISET"), None],
    [(PO, "1", "SYS"), None, (OC, "9", "STAT1"), None, (OC, "3", "STAT2"), None, (I, "4", "CE"), None, (P, "2", "BAT"), (PI, "5", "GND"), (PI, "11", "EP")])
box("TPS63900", [(PI, "10", "VIN"), (I, "1", "EN"), None, (I, "2", "SEL"), (P, "3", "CFG1"), (P, "4", "CFG2"), None, (P, "5", "CFG3"), None],
    [(PO, "6", "VOUT"), None, (P, "9", "LX1"), None, None, (P, "7", "LX2"), None, (PI, "8", "GND"), (PI, "11", "EP")], 8)
box("TPS7A0230", [(PI, "1", "IN"), None, (I, "3", "EN")], [(PO, "5", "OUT"), (NC, "4", "NC"), (PI, "2", "GND")], 7)
box("TPS2553", [(PI, "1", "IN"), None, (I, "3", "EN"), None, (OC, "4", "FAULT")], [(PO, "6", "OUT"), None, (P, "5", "ILIM"), None, (PI, "2", "GND")], 7)
box("TPS22918", [(PI, "1", "VIN"), None, (I, "3", "ON"), None], [(PO, "6", "VOUT"), (P, "5", "QOD"), (P, "4", "CT"), (PI, "2", "GND")], 7)
box("THVD2450", [(O, "1", "RO"), (I, "2", "~{RE}"), (I, "3", "DE"), (I, "4", "DI")], [(PI, "8", "VCC"), (B, "6", "A"), (B, "7", "B"), (PI, "5", "GND")], 6)
box("W25Q128JVS", [(I, "1", "~{CS}"), (I, "6", "CLK"), (I, "5", "DI"), ("tri_state", "2", "DO")], [(PI, "8", "VCC"), (P, "3", "~{WP}"), (P, "7", "~{HOLD}"), (PI, "4", "GND")], 7)
box("ADS1220PW", [(P, "7", "AIN2"), None, (P, "11", "AIN0"), None, (P, "10", "AIN1"), None, (P, "6", "AIN3"), (P, "9", "REFP0"), (P, "8", "REFN0"), (PI, "5", "AVSS")],
    [(PI, "12", "AVDD"), (PI, "13", "DVDD"), None, (I, "2", "~{CS}"), (I, "1", "SCLK"), (I, "16", "DIN"), ("tri_state", "15", "DOUT"), (O, "14", "~{DRDY}"), (I, "3", "CLK"), (PI, "4", "DGND")], 8)
box("TPS63802", [(PI, "10", "VIN"), (I, "1", "EN"), None, (I, "2", "MODE"), None, (O, "5", "PG"), None, None, (PI, "3", "AGND")],
    [(PO, "6", "VOUT"), None, (P, "9", "L1"), None, None, (P, "7", "L2"), None, (P, "4", "FB"), (PI, "8", "GND")], 8)
box("RAK3172-T", [(PI, "24", "VDD"), None, (I, "22", "NRST"), (I, "21", "BOOT0"), None, (B, "7", "PA13 SWDIO"), (B, "8", "PA14 SWCLK"), None,
                  (B, "2", "PA2"), (B, "1", "PA3"), None, (B, "9", "PA12"), (B, "10", "PA11"), None, (B, "27", "PB12"), (B, "25", "PA10"), None,
                  (PI, "11", "GND"), (PI, "17", "GND"), (PI, "18", "GND"), (PI, "23", "GND"), (PI, "28", "GND")],
    [(B, "12", "RF"), None, (B, "15", "PA5"), (B, "13", "PA7"), (B, "14", "PA6"), (B, "16", "PA4"), (B, "29", "PA0"), (B, "6", "PA1"), None,
     (B, "4", "PB6"), (B, "5", "PB7"), (B, "19", "PA8"), (B, "20", "PA9"), (B, "3", "PA15"), None, (B, "32", "PB3"), (B, "30", "PB5"), (B, "31", "PB4"), None, (B, "26", "PB2"), None, None], 12)

for n in ("+3V3", "+3V0A", "+3V3_485", "SYS", "VBAT", "+3V3_R", "VCAB_R"):
    add(Sym(n, [line((0, 0), (0, 1.6)), line((-0.8, 1.6), (0.8, 1.6), w=0.4)], [(PI, "1", n, 0, 0, 90, 0)], "#PWR", True, True, True, (1, 1)))
for n in ("GND", "GND_R"):
    add(Sym(n, [line((0, 0), (0, -1)), line((-1.2, -1), (1.2, -1), (0, -2), (-1.2, -1))], [(PI, "1", n, 0, 0, 270, 0)], "#PWR", True, True, True, (1, 1)))
for n in ("EARTH", "EARTH_R"):
    add(Sym(n, [line((0, 0), (0, -1)), line((-1.2, -1), (1.2, -1), w=0.3), line((-0.8, -1.5), (0.8, -1.5), w=0.3), line((-0.4, -2), (0.4, -2), w=0.3)],
            [(PI, "1", n, 0, 0, 270, 0)], "#PWR", True, True, True, (1, 1)))
add(Sym("PWR_FLAG", [line((0, 0), (0, 1), (-0.8, 1.6), (0, 2.2), (0.8, 1.6), (0, 1))], [(PO, "1", "pwr", 0, 0, 90, 0)], "#FLG", True, True, True, (1, 1)))


def library():
    return "(kicad_symbol_lib (version 20231120) (generator \"valley\")\n" + "\n".join(s.sexpr() for s in LIB.values()) + "\n)\n"
