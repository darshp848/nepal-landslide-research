"""Two footprints KiCad does not have, from the makers' drawings."""
import os, uuid
out = os.path.join(os.path.dirname(__file__), "../lib/valley.pretty")
NS = uuid.UUID("6f1d0c1e-0000-4000-8000-56414c4c4559")
os.makedirs(out, exist_ok=True)


def fp(name, descr, pads, body, court, ref_y, extra=""):
    u = lambda s: str(uuid.uuid5(NS, name + s))
    def rect(layer, x0, y0, x1, y1, w):
        return "".join(f'\n (fp_line (start {a} {b}) (end {c} {d}) (stroke (width {w}) (type solid)) (layer "{layer}") (uuid "{u(layer + str(k))}"))'
                       for k, (a, b, c, d) in enumerate([(x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)]))
    t = f'(footprint "{name}" (version 20240108) (generator "valley") (layer "F.Cu") (descr "{descr}") (attr smd)'
    t += f'\n (property "Reference" "REF**" (at 0 {-ref_y} 0) (layer "F.SilkS") (uuid "{u("r")}") (effects (font (size 1 1) (thickness 0.15))))'
    t += f'\n (property "Value" "{name}" (at 0 {ref_y} 0) (layer "F.Fab") (uuid "{u("v")}") (effects (font (size 1 1) (thickness 0.15))))'
    t += rect("F.Fab", *body, 0.1) + rect("F.CrtYd", *court, 0.05) + extra
    for n, x, y, w, h in pads:
        t += f'\n (pad "{n}" smd rect (at {x} {y}) (size {w} {h}) (layers "F.Cu" "F.Mask" "F.Paste") (uuid "{u("p" + n)}"))'
    open(os.path.join(out, name + ".kicad_mod"), "w").write(t + "\n)\n")


silk = lambda s, a, b, c, d: f'\n (fp_line (start {a} {b}) (end {c} {d}) (stroke (width 0.12) (type solid)) (layer "F.SilkS") (uuid "{uuid.uuid5(NS, s)}"))'
# TI drawing 4223750/D (DLA0010A), example board layout
pads = [(str(i + 1), -0.9, -1 + 0.5 * i, 0.6, 0.25) for i in range(5)]
pads += [("6", 0.75, 1, 0.9, 0.25), ("7", 0.75, 0.5, 0.9, 0.25), ("8", 0.55, 0, 1.3, 0.25), ("9", 0.75, -0.5, 0.9, 0.25), ("10", 0.75, -1, 0.9, 0.25)]
fp("Texas_DLA0010A_VSON-HR-10_2x3mm_P0.5mm", "TI DLA0010A, 2 x 3 mm, drawing 4223750/D", pads, (-1, -1.5, 1, 1.5), (-1.45, -1.75, 1.45, 1.75), 2.6,
   silk("a", -1, -1.62, 1, -1.62) + silk("b", -1, 1.62, 1, 1.62) + silk("c", -1.35, -1.3, -1.35, -1.55))
# Bourns 2036-xx-SM data sheet, recommended pad layout: pads 1.6 x 5.6, step 3.3, overall 8.2
fp("GDT_Bourns_2036-xx-SM", "Bourns 2036-xx-SM three-electrode gas discharge tube", [("1", -3.3, 0, 1.6, 5.6), ("2", 0, 0, 1.6, 5.6), ("3", 3.3, 0, 1.6, 5.6)],
   (-3.65, -2.5, 3.65, 2.5), (-4.35, -3.05, 4.35, 3.05), 4, silk("d", -4.2, -3.1, 4.2, -3.1) + silk("e", -4.2, 3.1, 4.2, 3.1))
# Dorabo DB128V-5.08: drawing asks for 1.6 mm holes; body 5.0 mm behind and 5.2 mm in front of the pins
def block(n):
    name = f"Dorabo_DB128V-5.08_{n}P"; u = lambda s: str(uuid.uuid5(NS, name + s)); x0, x1 = -2.54, 5.08 * (n - 1) + 2.54
    t = f'(footprint "{name}" (version 20240108) (generator "valley") (layer "F.Cu") (descr "Dorabo DB128V-5.08 screw terminal, wires enter from below in this view") (attr through_hole)'
    t += f'\n (property "Reference" "REF**" (at {(x0 + x1) / 2} -6 0) (layer "F.SilkS") (uuid "{u("r")}") (effects (font (size 1 1) (thickness 0.15))))'
    t += f'\n (property "Value" "{name}" (at {(x0 + x1) / 2} 6.2 0) (layer "F.Fab") (uuid "{u("v")}") (effects (font (size 1 1) (thickness 0.15))))'
    for lay, a, w in (("F.Fab", 0, 0.1), ("F.SilkS", 0.11, 0.12), ("F.CrtYd", 0.4, 0.05)):
        for k, (a0, b0, a1, b1) in enumerate([(x0 - a, -5 - a, x1 + a, -5 - a), (x1 + a, -5 - a, x1 + a, 5.2 + a), (x1 + a, 5.2 + a, x0 - a, 5.2 + a), (x0 - a, 5.2 + a, x0 - a, -5 - a)]):
            t += f'\n (fp_line (start {a0:.2f} {b0:.2f}) (end {a1:.2f} {b1:.2f}) (stroke (width {w}) (type solid)) (layer "{lay}") (uuid "{u(lay + str(k))}"))'
    t += f'\n (fp_line (start -1 4.4) (end 1 4.4) (stroke (width 0.3) (type solid)) (layer "F.SilkS") (uuid "{u("m")}"))'
    for i in range(n):
        t += f'\n (pad "{i + 1}" thru_hole {"rect" if i == 0 else "circle"} (at {5.08 * i:.2f} 0) (size 2.8 2.8) (drill 1.6) (layers "*.Cu" "*.Mask") (uuid "{u("p" + str(i))}"))'
    t += f'\n (model "${{KICAD10_3DMODEL_DIR}}/TerminalBlock_Phoenix.3dshapes/TerminalBlock_Phoenix_MKDS-1,5-{n}-5.08_1x{n:02d}_P5.08mm_Horizontal.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))'
    open(os.path.join(out, name + ".kicad_mod"), "w").write(t + "\n)\n")


for n in (2, 3, 5):
    block(n)
# Toshiba TLP241A, lead form LF1 (tape code TP1): pads 1.6 x 1.5 mm, 8.7 mm between centres, pitch 2.54
fp("Toshiba_LF1_SMD-4_P2.54mm", "Toshiba lead form LF1, 4 pins, pads 8.7 mm apart", [("1", -4.35, -1.27, 1.6, 1.5), ("2", -4.35, 1.27, 1.6, 1.5), ("3", 4.35, 1.27, 1.6, 1.5), ("4", 4.35, -1.27, 1.6, 1.5)],
   (-3.2, -2.35, 3.2, 2.35), (-5.4, -2.6, 5.4, 2.6), 3.6, silk("f", -3.2, -2.45, 3.2, -2.45) + silk("g", -3.2, 2.45, 3.2, 2.45) + silk("h", -5.1, -2.3, -4.0, -2.3))
