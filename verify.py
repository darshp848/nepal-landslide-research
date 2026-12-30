"""Recalculate the published comparison from summary tables with Python 3.10+."""
import csv
import math
from datetime import date
from pathlib import Path
from statistics import median

RESULTS = Path(__file__).resolve().parent / "results"


def read(name):
    with (RESULTS / (name + ".csv")).open(encoding="utf8", newline="") as handle:
        return list(csv.DictReader(handle))


def check(ok, label):
    if not ok:
        raise ValueError(label)


def verify():
    population = read("population")
    eligible = [r for r in population if r["quality"] == "OK"]
    selected = {r["site"] for r in eligible if r["selected"] == "True"}
    radar = {r["site"]: r for r in read("radar_context")}
    check(len(population) == len({r["site"] for r in population}) == 195, "population")
    check(len(eligible) == 106 and selected == radar.keys() and len(selected) == 7, "selection")
    for include in (True, False):
        speeds = [float(r["cm_yr"]) for r in eligible if (r["site"] in selected) == include]
        print(f"{len(speeds)} sites, median radar estimate {median(speeds):.4f} cm/year")

    dates = {site: set() for site in selected}
    for label, count, complete in (("initial", 6, {"P397", "P426", "P493"}), ("new", 4, set())):
        rows = read(label + "_site_checks")
        by_pair = {(r["site"], r["pair"]): r for r in rows}
        check(len(rows) == len(by_pair) == 28, label + " pair count")
        usable = []
        both = set()
        for site in sorted(selected):
            context = radar[site]
            site_rows = [by_pair[site, pair] for pair in ("first", "repeat")]
            passed = []
            for row in site_rows:
                start, end = (date.fromisoformat(row[key]) for key in ("start", "end"))
                dates[site].update([start, end])
                years = (end - start).days / 365.25
                speed = float(context["rate_cm_y"])
                horizontal = speed * years * math.cos(math.radians(float(context["slope_deg"])))
                check(years > 0 and abs(horizontal - float(row["projected_cm"])) < 0.006,
                      f"{label} {site} projection")
                if row["quality"] == "OK":
                    check(int(row["target"]) >= 3 and int(row["background"]) >= 8, site)
                    passed.append(row)
                    check(float(row["group90_cm"]) > horizontal, f"{site} reference scale")
                else:
                    check(not row["red_cm"], f"{site} failed match must remain missing")
                check(row["meets_pair_check"] == "False", f"{site} pair decision")
            if len(passed) == 2:
                both.add(site)
                check(all(float(r["red_cm"]) > 0 for r in passed), site + " direction")
            usable.extend(passed)
        check(len(usable) == count and both == complete, label + " completeness")
        projected = median(float(r["projected_cm"]) for r in usable)
        noise = median(float(r["group90_cm"]) for r in usable)
        down = sum(float(r["red_cm"]) > 0 for r in usable)
        print(f"{label}: {len(usable)}/14 usable, {down} downhill, {len(both)} complete sites")
        print(f"  Median projection {projected:.2f} cm, median reference P90 {noise:.2f} cm")
    check(all(len(d) == 8 for d in dates.values()), "date reuse within site")
    event = {r["model"]: float(r["east"]) for r in read("langtang_terrain") if r["year"] == "2026"}
    check(event["median"] < 0 < event["xy"], "event reference sensitivity")
    print("Langtang east component (m):", {k: round(v, 2) for k, v in event.items()})


if __name__ == "__main__":
    verify()
