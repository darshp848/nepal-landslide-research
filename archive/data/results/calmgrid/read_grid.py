"""Reads the grid of warning simulations: how the share warned a week ahead depends on how often, and how strongly,
slopes speed up and calm down again. Writes grid_result.csv and grid.png. No simulation here."""
import csv
import pathlib
import re

H = pathlib.Path(__file__).resolve().parent
CONF = {"sat": "S1 6 d + NISAR 12 d, NISAR delay 5 d", "two": "Two-tier: S1 6 d + NISAR 12 d (delay 5 d), ground after 14 d",
        "ground": "Ground on every slope, daily", "s1": "S1 12 d, delay 2 d"}
rows = []
for f in sorted([*H.glob("out/*/result/*.csv"), *H.glob("out_base/*/result/*.csv")]):
    for r in csv.DictReader(open(f, encoding="utf-8")):
        for k, c in CONF.items():
            if r["config"] == c and float(r["far_target_per_slope_yr"]) == 0.1:
                m = re.match(r"r([\d.]+)_x(\d+)", r["scenario"])
                rows.append(dict(scenario=r["scenario"], calm_per_year=m.group(1) if m else "", size=m.group(2) if m else "", system=k,
                                 warned_7d=100 * float(r["p_warn_7d"]), lo=100 * float(r["p_warn_7d_lo"]), hi=100 * float(r["p_warn_7d_hi"]),
                                 warned_1d=100 * float(r["p_warn_1d"]), false_per_slope_year=float(r["far_per_slope_yr"]),
                                 chance_7d=100 * float(r["chance_creeper_7d"]), sent_out_per_year=r.get("deployments_per_slope_yr", ""),
                                 time_with_ground=r.get("frac_time_ground_creep", ""), K=r["K"]))
with open(H / "grid_result.csv", "w", newline="", encoding="utf-8") as o:
    w = csv.DictWriter(o, rows[0].keys())
    w.writeheader()
    w.writerows(rows)
print(len(rows), "rows,", len({r["scenario"] for r in rows}), "scenarios")
rates = sorted({float(r["calm_per_year"]) for r in rows if r["calm_per_year"]})
sizes = sorted({int(r["size"]) for r in rows if r["size"]})
for k in CONF:
    print("\n" + CONF[k], "| share warned a week ahead (false alarms per slope and year)")
    print("calm-downs a year " + "".join(f"{'x' + str(s):>15}" for s in sizes))
    for q in rates:
        line = f"{q:17g} "
        for s in sizes:
            z = [r for r in rows if r["system"] == k and r["calm_per_year"] and float(r["calm_per_year"]) == q and int(r["size"]) == s]
            line += f"{z[0]['warned_7d']:7.1f} ({z[0]['false_per_slope_year']:.2f})" if z else f"{'':>15}"
        print(line)
    for sc in ("base", "episodes_monitored_sites"):
        z = [r for r in rows if r["system"] == k and r["scenario"] == sc]
        if z:
            print(f"{sc:>26}: {z[0]['warned_7d']:.1f} ({z[0]['false_per_slope_year']:.2f}), sent out {z[0]['sent_out_per_year'][:5]}")
