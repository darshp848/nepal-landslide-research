"""Compares the exported netlist with check/pin_table.csv, which was written from the data sheets
without sight of the schematic. Usage: python3 check/compare_pins.py  -> exit 1 on any difference."""
import csv, os, re, sys
here = os.path.dirname(os.path.abspath(__file__))


def parse(t):
    tok = re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+', t)
    st = [[]]
    for k in tok:
        if k == "(":
            st.append([])
        elif k == ")":
            x = st.pop(); st[-1].append(x)
        else:
            st[-1].append(k.strip('"'))
    return st[0][0]


def netlist(path=os.path.join(here, "../out/valley-board.net")):
    n = parse(open(path, encoding="utf-8").read())
    pins, comps = {}, {}
    for sec in n:
        if sec[0] == "nets":
            for net in sec[1:]:
                d = {q[0]: q[1] for q in net[1:] if isinstance(q, list) and len(q) == 2}
                nodes = [q for q in net if isinstance(q, list) and q[0] == "node"]
                name = d["name"].split("/")[-1]
                for q in nodes:
                    e = {r[0]: r[1] for r in q[1:] if len(r) == 2}
                    pins[e["ref"], e["pin"]] = "NC" if name.startswith("unconnected-") else name
        if sec[0] == "components":
            for c in sec[1:]:
                e = {r[0]: r[1:] for r in c[1:]}
                comps[e["ref"][0]] = e
    return pins, comps


if __name__ == "__main__":
    pins, comps = netlist()
    want = {}
    for r in csv.DictReader(open(os.path.join(here, "pin_table.csv"), encoding="utf-8")):
        want[r["ref"], r["pin"]] = r["net"]
    bad = 0
    for k, net in sorted(want.items()):
        got = pins.get(k, "(no such pin)")
        if got != net:
            bad += 1; print("DIFFERENT", k, "table:", net, "netlist:", got)
    refs = {r for r, _ in want}
    count = {}
    for (r, p) in pins:
        count[r] = count.get(r, 0) + 1
    for (r, p), net in sorted(pins.items()):
        if (r in refs or count[r] >= 3) and (r, p) not in want:
            bad += 1; print("NOT IN TABLE", r, p, net)
    print(f"{len(want)} pins in the table, {len(refs)} parts, {bad} differences")
    sys.exit(bad > 0)
