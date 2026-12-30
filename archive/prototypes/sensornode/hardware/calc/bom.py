"""Adds up parts.csv: what one unit, a group of three and a gateway cost. Also writes PARTS.md."""
import csv
from pathlib import Path

ROWS = list(csv.DictReader(open(Path(__file__).parents[1] / "parts.csv", encoding="utf-8")))


def total(group, status=None, leave_out=()):
    return sum(int(r["qty"]) * float(r["unit_price_usd"]) for r in ROWS
               if r["group"] == group and r["ref"] not in leave_out and (status is None or r["price_status"] == status))


GROUPS = [("unit", "One unit"), ("site", "Mounting, for each unit"), ("cheaper", "Cheaper choices, each instead of the part named"),
          ("option", "Options and second sources"), ("gateway", "Gateway, one for each group"), ("gateway option", "Gateway options")]


def parts_page():
    """The parts list as a page people can read."""
    out = ["# Parts list\n", "Written by `hardware/calc/run_all.py` from `parts.csv`. Do not edit by hand. Nothing has been ordered.\n",
           "**checked**: seen on the linked page on 2026-12-24, price for one piece unless the note says otherwise, without freight and duty. "
           "**unverified**: from memory, a search result or an estimate.\n"]
    for key, title in GROUPS:
        out += [f"\n## {title}\n", "| Ref | Qty | What | Part | US$ each | Price | Ratings that matter | Ratings | Note |", "|---|---|---|---|---|---|---|---|---|"]
        for r in ROWS:
            if r["group"] == key:
                part = r["part_number"] or "-"
                shop = r["seller"] or "shop"
                price = f"[{r['price_status']}, {shop}]({r['price_link']})" if r["price_link"] else r["price_status"]
                cells = (r["ref"], r["qty"], r["function"], part, f"{float(r['unit_price_usd']):.2f}", price, r["ratings"], r["ratings_status"], r["note"])
                out.append("| " + " | ".join(c.replace("|", "/") or "-" for c in cells) + " |")
    return "\n".join(out) + "\n"


def main():
    unit, site = total("unit"), total("site")
    cheap = total("unit", leave_out=("BM1", "PV1", "ANT1")) + total("cheaper")
    gate = total("gateway")
    print("| What | US$ | Of this from checked prices |\n|---|---|---|")
    print(f"| One unit as designed | {unit:.0f} | {total('unit', 'checked'):.0f} |")
    print(f"| The same with post, cable and earth rod | {unit + site:.0f} | {total('unit', 'checked'):.0f} |")
    print(f"| One unit with the cheaper geophone, panel and antenna | {cheap:.0f} | "
          f"{total('unit', 'checked', ('BM1', 'PV1', 'ANT1')) + total('cheaper', 'checked'):.0f} |")
    print(f"| Gateway with mobile modem | {gate:.0f} | {total('gateway', 'checked'):.0f} |")
    print(f"| Satellite modem on top | {total('gateway option', leave_out=('GW5',)):.0f} | {total('gateway option', 'checked', ('GW5',)):.0f} |")
    print(f"| **Group: three units, mounting, mobile gateway** | **{3 * (unit + site) + gate:.0f}** | |")
    print("\nWithout freight, customs duty, type approval, tools, spares and labour.")
    big = sorted((r for r in ROWS if r["group"] == "unit"), key=lambda r: -int(r["qty"]) * float(r["unit_price_usd"]))[:4]
    print("The four largest items: " + "; ".join(f"{r['function']} {int(r['qty']) * float(r['unit_price_usd']):.0f}" for r in big) + ".")


if __name__ == "__main__":
    main()
