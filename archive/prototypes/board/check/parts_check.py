"""Pass mark P4: every part has maker, maker's number, data sheet link, rating, stress and price with source and date or 'guess'.
Also: every part on the board is in the list exactly once and the quantity fits. Writes hardware/PARTS.md."""
import csv, os, re, sys
here = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [here, os.path.join(here, "../kicad/gen")]
from compare_pins import netlist
from parts_data import M
rows = list(csv.DictReader(open(os.path.join(here, "../hardware/parts.csv"), encoding="utf-8")))
_, comps = netlist(); bad = []; seen = {}
need = ["maker", "mpn", "datasheet_url", "rating", "stress_in_this_circuit", "price_usd", "price_status"]
for r in rows:
    for k in need:
        if not r[k].strip():
            bad.append((r["refs"], k, "empty"))
    if not r["datasheet_url"].startswith("http"):
        bad.append((r["refs"], "no link"))
    if r["price_status"] != "guess" and not (r["price_source"].startswith("http") and re.match(r"\d{4}-\d\d-\d\d", r["price_date"])):
        bad.append((r["refs"], "price without source or date"))
    refs = re.findall(r"\b[A-Z]+\d+\b", re.sub(r"\(.*?\)", "", r["refs"]))
    r["_refs"] = refs
    for x in refs:
        if x in seen:
            bad.append((x, "twice"))
        seen[x] = r
fitted = {c for c in comps if not c.startswith("TP") and c not in ("JP2", "R41")}
bad += [(c, "not in the list") for c in sorted(fitted - set(seen))] + [(c, "not on the board") for c in sorted(set(seen) - fitted - {"RT1"})]
total = 0
for r in rows:
    n = len([x for x in r["_refs"] if not M.get(x, {}).get("dnp")])
    if int(r["qty"]) != n:
        bad.append((r["refs"], f"quantity {r['qty']}, counted {n}"))
    total += int(r["qty"]) * float(r["price_usd"])
with open(os.path.join(here, "../hardware/PARTS.md"), "w", encoding="utf-8") as o:
    o.write("# Parts of the board\n\nWritten by `python3 check/parts_check.py` from `parts.csv`, which also holds stress, margin and notes. **Nothing has been ordered.** "
            f"Prices for the smallest order, without freight, duty, bare board and assembly.\n\n**Sum of parts for one board, both halves: US${total:.2f}.** Geophone, radar, cells, panel, antenna and boxes are in `sensornode/hardware/PARTS.md`.\n\n"
            "| Parts | Qty | What | Maker's number | Rating | Stress here | Works to | US$ each |\n|---|---|---|---|---|---|---|---|\n")
    for r in rows:
        c = lambda s: s.replace("|", "/").replace("\n", " ")
        price = f"[{float(r['price_usd']):.4g}]({r['price_source']}), {r['price_date']}" if r["price_status"] != "guess" else f"{r['price_usd']} guess"
        o.write(f"| {r['refs']} | {r['qty']} | {c(r['value'])} | [{c(r['mpn'])}]({r['datasheet_url']}), {c(r['maker'])} | {c(r['rating'])} | {c(r['stress_in_this_circuit'])} | {c(r['operating_temperature'])} | {price} |\n")
for b in bad:
    print("FAULT", b)
print(f"{len(rows)} rows, {len(seen)} parts, {sum(r['price_status'] != 'guess' for r in rows)} prices with source, {sum(r['price_status'] == 'guess' for r in rows)} guesses, US${total:.2f} a board, {len(bad)} faults")
sys.exit(bool(bad))
