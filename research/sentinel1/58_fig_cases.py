"""figures/s1slc_coherence_cases.png. Left: usual coherence of every scar the radar sees. Right: last pair before failure against the same weeks of earlier years."""
import csv
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

R = "."
C = f"{R}/data/s1slc/coh"
GREY, ORANGE, TEAL = "#8a8a8a", "#d1495b", "#00798c"
num = lambda x: float(x) if x not in ("", None) else float("nan")  # noqa: E731
name = json.load(open(f"{C}/names.json"))
T = [r for r in csv.DictReader(open(f"{C}/case_table.csv")) if r["usual"]]
E = list(csv.DictReader(open(f"{C}/results_e.csv")))
LT = [r for r in json.load(open(f"{C}/_test_langtang/rule_a.json"))]
fig, ax = plt.subplots(1, 2, figsize=(11.5, 6.4), layout="constrained", width_ratios=[1, 1.35])
a = ax[0]
T.sort(key=lambda r: num(r["usual"]))
for i, r in enumerate(T):
    u = num(r["usual"])
    a.barh(i, u - .2, left=.2, color=TEAL if r["usable_a"] == "True" else "#b9c7cc", height=.7)
a.set_yticks(range(len(T)), [name[r["id"]] for r in T], fontsize=8)
a.axvspan(.28, .35, color="k", alpha=.12, lw=0)
for x, s in ((.45, "Rule A needs"), (.71, "Rule B needs")):
    a.axvline(x, color="k", lw=.9, ls=":")
    a.text(x, len(T) - .4, s, fontsize=7.5, ha="center", va="bottom", bbox=dict(fc="w", ec="none", pad=1))
a.set_ylim(-.8, len(T) + .6)
a.set_xlim(.2, .95)
a.set_xlabel("Usual coherence of the scar, same weeks of earlier years", fontsize=9)
a.set_title(f"{len(T)} scars seen by Sentinel-1: is there anything to lose?", fontsize=10, loc="left")
a.text(.94, 1.2, "grey band: fully changed ground\ndark bars: usable for Rule A", fontsize=7.5, color="#444", va="bottom", ha="right", bbox=dict(fc="w", ec="none", pad=1.5))
b = ax[1]
best = {}
for r in E:
    if name[r["case"]].split()[-1] == r["year"] and r["week"] == "0":
        k = r["case"]
        rank = (r["rule_a_usable"] != "True", num(r["days_before"]))
        if k not in best or rank < best[k][0]:
            best[k] = (rank, r)
L = [("Langtang T121 (discovery)", x, None) for x in LT if x["track"] == 121 and x["pair"] == "20260807_20260819"] + [("Langtang T19 (discovery)", x, None) for x in LT if x["track"] == 19 and x["pair"] == "20260812_20260824"]
S = sorted((v[1] for v in best.values()), key=lambda r: (r["rule_a_usable"] != "True", r["case"]))
S += [r for r in E if r["case"] == "pws_88" and r["track"] == "65" and r["year"] == "2020" and r["week"] == "0"]
name.update(hitardalur_2018="Hitardalur, Jul 2018 (known before)")
lab = lambda r: name[r["case"]] + (", track 65" if r["case"] == "pws_88" and r["track"] == "65" else "")  # noqa: E731
yr = {"2018", "2024", "2025", "2026"}
for i, (who, r, _) in enumerate(L + [(lab(r), r, 0) for r in S]):
    y = -i
    disc = who.startswith("Langtang")
    if disc:
        q = [z["now"] for z in LT if z["track"] == r["track"] and z["pair"][:4] != "2026" and abs(int(z["pair"][4:6]) * 30 + int(z["pair"][6:8]) - int(r["pair"][4:6]) * 30 - int(r["pair"][6:8])) <= 12]
    else:
        q = [num(z["now"]) for z in E if z["case"] == r["case"] and z["track"] == r["track"] and z["week"] == "0" and z["year"] != r["year"]]
        yr |= {z["year"] for z in E if z["case"] == r["case"]}
    u, e = float(r["usual"]), float(r["now"])
    b.plot([u, e], [y, y], "-", color="#d0d0d0", lw=3, zorder=1)
    b.plot(q, [y] * len(q), "o", color=GREY, ms=5, mfc="w", zorder=2, label="earlier years" if i == 0 else None)
    b.plot(u, y, "|", color="k", ms=15, mew=2, zorder=3, label="usual (median)" if i == 0 else None)
    share = num(r.get("share_as_large")) if not disc else r["as_large"] / r["matched"]
    b.plot(e, y, "o", color=ORANGE if u - e >= .1 and share <= .05 else TEAL, ms=9, zorder=4)
    b.text(1.01, y, f"{100 * share:.0f} %" if share == share else "too few", va="center", fontsize=8.5, transform=b.get_yaxis_transform())
n = len(L) + len(S)
b.text(1.01, .75, "similar places\nlosing as much", fontsize=7.5, va="bottom", transform=b.get_yaxis_transform())
b.plot([], [], "o", color=ORANGE, ms=8, label="last pair: 0.10 or more lost, rare elsewhere")
b.plot([], [], "o", color=TEAL, ms=8, label="last pair: small loss, or common elsewhere")
b.axvspan(.28, .35, color="k", alpha=.12, lw=0)
b.set_yticks([-i for i in range(n)], [x[0] for x in L] + [lab(r) + ("" if r["rule_a_usable"] == "True" else " *") for r in S], fontsize=8.5)
b.set_ylim(-n + .4, .7)
b.set_xlim(.2, .95)
b.set_xlabel("Coherence of the scar   (* explored only, not usable for Rule A)", fontsize=9)
b.set_title("Last pair before failure", fontsize=10, loc="left")
b.legend(frameon=False, fontsize=7.5, loc="lower center", bbox_to_anchor=(.5, -.24), ncol=2)
for q in ax:
    for k in ("top", "right"):
        q.spines[k].set_visible(False)
fig.supxlabel(f"Contains modified Copernicus Sentinel data [{', '.join(sorted(yr))}], processed by ASF HyP3.", fontsize=6.5, x=.01, ha="left")
fig.savefig(f"{R}/figures/s1slc_coherence_cases.png", dpi=160)
print("saved", len(T), "bars", n, "rows")
