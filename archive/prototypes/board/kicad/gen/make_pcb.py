"""Builds the board file from the netlist: outline, parts, rules. Tracks come later.
Run with the python that has pcbnew: /usr/bin/python3 gen/make_pcb.py"""
import os, sys, json, uuid, pcbnew
here = os.path.dirname(os.path.abspath(__file__)); K = os.path.dirname(here)
sys.path[:0] = [here, os.path.join(K, "../check")]
from compare_pins import netlist, parse
from place import PLACE, HOLES, W, CUT, H
from parts_data import M
from sch import uid

mm = pcbnew.FromMM
OX, OY = 50.0, 40.0
V = lambda x, y: pcbnew.VECTOR2I(mm(x + OX), mm(y + OY))


def pro():
    path = os.path.join(K, "valley-board.kicad_pro")
    cls = lambda name, w, c, via, hole, pr: {"name": name, "track_width": w, "clearance": c, "via_diameter": via, "via_drill": hole, "microvia_diameter": 0.3, "microvia_drill": 0.1,
                                             "diff_pair_gap": 0.25, "diff_pair_width": 0.2, "diff_pair_via_gap": 0.25, "bus_width": 12, "wire_width": 6, "line_style": 0, "priority": pr,
                                             "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)"}
    d = {"meta": {"filename": "valley-board.kicad_pro", "version": 3},
         "board": {"design_settings": {"rules": {"min_clearance": 0.15, "min_track_width": 0.15, "min_via_diameter": 0.6, "min_through_hole_diameter": 0.3, "min_hole_to_hole": 0.25, "min_hole_clearance": 0.25,
                                                 "min_copper_edge_clearance": 0.3, "min_via_annular_width": 0.13, "min_silk_clearance": 0.0, "min_text_height": 0.7, "min_text_thickness": 0.1}}},
         "net_settings": {"meta": {"version": 4}, "classes": [cls("Default", 0.2, 0.15, 0.6, 0.3, 2147483647), cls("Power", 0.5, 0.15, 0.7, 0.3, 0), cls("Antenna", 0.35, 0.15, 0.6, 0.3, 1), cls("Surge", 1.5, 0.4, 0.8, 0.4, 2)],
                          "netclass_patterns": [{"netclass": "Antenna", "pattern": n} for n in ("RF_MOD", "/outside/RF_ANT")]}}
    # checks that KiCad leaves out unless told otherwise
    d["erc"] = {"rule_severities": {k: "warning" for k in ("single_global_label", "four_way_junction", "simulation_model_issue", "footprint_filter")}}
    d["board"]["design_settings"]["rule_severities"] = {k: "warning" for k in ("missing_courtyard", "track_not_centered_on_via", "tuning_profile_track_geometries", "footprint_filters_mismatch", "footprint_type_mismatch")}
    json.dump(d, open(path, "w"), indent=1)


def main():
    pro()
    path = os.path.join(K, "valley-board.kicad_pcb")
    if os.path.exists(path):
        os.remove(path)
    b = pcbnew.NewBoard(path)
    b.SetCopperLayerCount(4)
    for l, n in ((pcbnew.In1_Cu, "In1.Cu"), (pcbnew.In2_Cu, "In2.Cu")):
        b.SetLayerName(l, n)
    ds = b.GetDesignSettings()
    ds.SetBoardThickness(mm(1.6))
    pins, comps = netlist()
    raw = parse(open(os.path.join(K, "../out/valley-board.net"), encoding="utf-8").read())
    full = {}
    for sec in raw:
        if sec[0] == "nets":
            for net in sec[1:]:
                nm = [q[1] for q in net[1:] if q[0] == "name"][0]
                for q in net:
                    if isinstance(q, list) and q[0] == "node":
                        e = {r[0]: r[1] for r in q[1:] if len(r) == 2}
                        full[e["ref"], e["pin"]] = nm
    nets = {}
    for nm in sorted(set(full.values())):
        n = pcbnew.NETINFO_ITEM(b, nm); b.Add(n); nets[nm] = n
    missing = [r for r in comps if r not in PLACE]
    assert not missing, missing
    for ref, c in sorted(comps.items()):
        lib, name = M[ref]["fp"].split(":")
        d = os.path.join(K, "lib/valley.pretty") if lib == "valley" else f"/usr/share/kicad/footprints/{lib}.pretty"
        f = pcbnew.FootprintLoad(d, name)
        assert f, (ref, d, name)
        f.SetFPID(pcbnew.LIB_ID(lib, name))
        f.SetReference(ref); f.SetValue(c["value"][0])
        props = {p[0][1]: (p[1][1] if len(p) > 1 else "") for p in [q for q in c.get("fields", []) for q in [q]] if False} if False else {}
        sp = [q[1] for q in c["sheetpath"] if q[0] == "tstamps"][0]
        f.SetPath(pcbnew.KIID_PATH(sp + c["tstamps"][0]))
        f.SetSheetname([q[1] for q in c["sheetpath"] if q[0] == "names"][0]); f.SetSheetfile(os.path.basename("x"))
        for k, key in (("MPN", "mpn"), ("Manufacturer", "maker")):
            if M[ref].get(key):
                f.SetField(k, M[ref][key]); f.GetField(k).SetVisible(False)
        if M[ref].get("ds"):
            f.SetField("Datasheet", M[ref]["ds"]); f.GetField("Datasheet").SetVisible(False)
        f.SetDNP(bool(M[ref]["dnp"]))
        if ref.startswith("TP"):
            f.SetExcludedFromBOM(True)
        else:
            f.SetExcludedFromBOM(ref in ("JP2", "R41"))
        seen_ep = False
        for p in f.Pads():
            num = p.GetNumber()
            k = (ref, num)
            if k in full:
                p.SetNet(nets[full[k]])
        x, y, rot = PLACE[ref]
        b.Add(f)
        f.SetPosition(V(x, y)); f.SetOrientationDegrees(rot)
        f.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8))); f.Reference().SetTextThickness(mm(0.12))
        f.Value().SetVisible(False)
    for i, (x, y) in enumerate(HOLES):
        f = pcbnew.FootprintLoad("/usr/share/kicad/footprints/MountingHole.pretty", "MountingHole_3.2mm_M3")
        f.SetFPID(pcbnew.LIB_ID("MountingHole", "MountingHole_3.2mm_M3")); f.SetReference(f"H{i + 1}"); f.SetValue("M3"); f.Reference().SetVisible(False); f.Value().SetVisible(False)
        f.SetAttributes(f.GetAttributes() | pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        b.Add(f); f.SetPosition(V(x, y))

    def seg(layer, a, c, w=0.1):
        s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_SEGMENT); s.SetStart(V(*a)); s.SetEnd(V(*c)); s.SetLayer(layer); s.SetWidth(mm(w)); b.Add(s)

    def txt(s, x, y, size=1.0, layer=pcbnew.F_SilkS, just=None, rot=0):
        t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetPosition(V(x, y)); t.SetLayer(layer); t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(max(0.12, size * 0.15)))
        t.SetTextAngleDegrees(rot)
        t.SetMirrored(layer == pcbnew.B_SilkS)
        b.Add(t)
    for a, c in (((0, 0), (W, 0)), ((W, 0), (W, H)), ((W, H), (0, H)), ((0, H), (0, 0))):
        seg(pcbnew.Edge_Cuts, a, c)
    seg(pcbnew.Cmts_User, (-4, CUT), (W + 4, CUT), 0.2)
    txt("V-GROOVE, both sides, straight across at 70.0 mm", 50, CUT - 0.0 + 0, 1, pcbnew.Cmts_User)
    for layer in (pcbnew.F_SilkS,):
        for k in range(0, 34):
            seg(layer, (1 + 3 * k, CUT), (2.2 + 3 * k, CUT), 0.12) if 2.2 + 3 * k < 99.5 else None
    from silk import TEXTS, names
    for t in TEXTS:
        txt(*t)
    names(b, OX, OY)
    pcbnew.SaveBoard(path, b)
    print("placed", len(comps), "parts,", len(nets), "nets")


main()
