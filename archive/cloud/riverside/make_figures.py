"""Draw the three figures of riverside.md from the tables beside this script."""
import sys
from pathlib import Path
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from scipy.stats import chi2
HERE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
BL, OR, GY = "#1f5fa8", "#c8551b", "#6B6B6B"
plt.rcParams.update({"font.size": 11, "axes.titlesize": 11, "axes.labelsize": 11, "xtick.labelsize": 9, "ytick.labelsize": 9,
    "legend.fontsize": 10, "legend.frameon": False, "axes.spines.top": False, "axes.spines.right": False, "axes.titlelocation": "left",
    "savefig.dpi": 300, "savefig.bbox": "standard"})

def fig1():
    names = {"RED": "Mudflow, Drift River", "KEN": "Lake flood, Kennicott", "HOO": "Debris flow, White River", "TOU": "Debris flow, South Fork Toutle",
             "COL": "Slide and flow, S. Coldwater", "BHO": "Lake flood, Bhotekoshi", "MON": "Debris flows, Montecito", "ISC": "Debris flow, Ischia"}
    t = pd.read_csv(HERE / "flows.csv"); t = t[(t.part == "sealed") & (t.evidence == "A")].copy()
    t["slow"] = t.id.str.startswith("KEN"); t = t.sort_values(["slow", "loudest_2min_held_x_usual"], ascending=[False, True])
    fig, ax = plt.subplots(figsize=(7.4, 7.8), layout="constrained"); lab = []
    dup = t.id.str[:3] + t.window_start.str[:10]; dup = dup[dup.duplicated(keep=False)].index
    for y, r in enumerate(t.itertuples()):
        v = r.loudest_2min_held_x_usual; ex = r.rang_on_explosion_before_flow is True or str(r.rang_on_explosion_before_flow) == "True"
        yes = r.result_main_rule == "caught"; c = OR if ex else BL
        ax.plot([1, v], [y, y], color="#cccccc", lw=1, zorder=1)
        ax.scatter(v, y, s=50, marker="s" if ex else "o", facecolor=c if yes else "white", edgecolor=c if yes else GY, linewidth=1.4, zorder=3)
        day = "2023-05-15" if r.id.startswith("COL") else r.window_start[:10]
        if r.id.startswith("KEN"): day = r.id[-4:]
        if r.Index in dup: day += r.window_start[10:16].replace("T", " ")
        lab.append(names[r.id[:3]] + " " + day)
    ax.axvline(8, color="k", lw=1, ls="--", zorder=0); ax.set_yticks(range(len(t)), lab); ax.set_xscale("log")
    ax.set_xticks([1, 2, 5, 8, 20, 40], ["1", "2", "5", "8", "20", "40"]); ax.minorticks_off(); ax.set_xlim(.95, 50); ax.set_ylim(-.8, len(t) - .2)
    ax.set_xlabel("Loudest shaking held for 2 minutes, times the usual level")
    n, k, e = len(t), (t.result_main_rule == "caught").sum(), (t.rang_on_explosion_before_flow.astype(str) == "True").sum()
    ax.set_title(f"Caught: {k} of {n} sealed flows, {e} of them on an eruption blast")
    fig.legend(handles=[Line2D([], [], marker="o", ls="", mfc=BL, mec=BL, ms=7, label="caught"), Line2D([], [], marker="s", ls="", mfc=OR, mec=OR, ms=7, label="caught, but rang on the blast"),
        Line2D([], [], marker="o", ls="", mfc="white", mec=GY, ms=7, label="missed"), Line2D([], [], color="k", ls="--", lw=1, label="alarm threshold (8 times)")], loc="outside lower center", ncols=2)
    return fig

def fig2():
    b = pd.read_csv(HERE / "tradeoff_hindsight.csv"); b = b[b.rule == "a"]
    q = pd.read_csv(HERE / "quiet_stations.csv"); q = q[q.part == "sealed"]; t = pd.read_csv(HERE / "flows.csv"); t = t[(t.part == "sealed") & (t.evidence == "A")]
    s = t[~t.id.str.startswith("KEN")]; hit = lambda d: 100 * (d.result_main_rule == "caught").mean(); full = q[q.measured_days >= 60]; s8 = full.false_per_year_wet_rule_b.mean()
    fig, ax = plt.subplots(figsize=(6.4, 4.8), layout="constrained")
    ax.fill_between([5, 12], 80, 102, color="#cfe6cf", zorder=0); ax.axhline(80, color=GY, lw=1, ls=":")
    for col, n, c, m, lb in (("caught_sudden", "n_sudden", BL, "o", f"loudness only, {len(s)} sudden flows"), ("caught_all", "n_all", OR, "s", f"loudness only, all {len(t)} flows")):
        ax.plot(b.false_wet_mean, 100 * b[col] / b[n], marker=m, color=c, ms=5, lw=1.4, ls="-" if m == "o" else "--", label=lb)
    ax.plot(s8, hit(s), marker="*", ms=15, color=BL, mec="k", ls="", label="frozen main rule, sudden flows"); ax.plot(s8, hit(t), marker="P", ms=11, color=OR, mec="k", ls="", label="frozen main rule, all flows")
    ax.set_xscale("log"); ax.set_xlim(5, 900); ax.set_ylim(0, 102); ax.set_xticks([5, 12, 20, 52, 100, 200, 500], ["5", "12", "20", "52", "100", "200", "500"]); ax.minorticks_off(); ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.text(5.4, 90, "needed", fontsize=10); ax.set_xlabel(f"False alarms per year, wet season (mean of {len(full)} stations)"); ax.set_ylabel("Flows caught in time (%)")
    ax.set_title("No loudness setting reaches the pass marks, even in hindsight"); fig.legend(loc="outside lower center", ncols=2)
    return fig

def fig3():
    q = pd.read_csv(HERE / "quiet_stations.csv"); q = q[q.part == "sealed"].sort_values("false_per_year_wet_rule_b"); d = pd.read_csv(HERE / "quiet_days.csv")
    d = d[(d.state == "measured") & d.wet_season]
    cs = [("rain and high water", "#1f5fa8", ""), ("distant earthquake", "#e0a030", "//"), ("people and machines", "#6a4c93", "xx"), ("near earthquake", "#333333", ".."), ("wind", "#7fb069", "\\\\"), ("unknown", "#c9c9c9", "")]
    fig, ax = plt.subplots(figsize=(7.2, 4.6), layout="constrained")
    for y, r in enumerate(q.to_dict("records")):
        f = 365.25 / (d[d.station == r["station"]].measurable_hours.sum() / 24); left = n = 0
        for c, co, h in cs:
            k = r["rule_b_wet: " + c]; n += k
            if k: ax.barh(y, k * f, left=left, height=.62, color=co, hatch=h, edgecolor="white", lw=.5); left += k * f
        lo = 0 if n == 0 else chi2.ppf(.025, 2 * n) / 2; ax.plot([lo * f, chi2.ppf(.975, 2 * n + 2) / 2 * f], [y + .42] * 2, color="k", lw=1.2)
        if n == 0: ax.plot(0, y, marker="|", color="k", ms=12)
    ax.axvline(12, color="k", ls="--", lw=1, zorder=0); ax.axvline(52, color="k", ls=":", lw=1, zorder=0)
    short = {"White River (Mount Hood)": "White River, Hood", "South Fork Toutle River": "S. Fork Toutle", "South Coldwater Creek": "S. Coldwater Creek"}
    ax.set_yticks(range(len(q)), [f"{short.get(r.channel, r.channel)}, {r.km_to_channel:.1f} km" for r in q.itertuples()])
    ax.set_xlabel("False alarms per year at the wet-season rate, main rule"); ax.set_xlim(-2, 275); ax.set_ylim(-.6, len(q) - .3); ax.set_xticks([0, 12, 52, 100, 150, 200, 250])
    z = int((q.false_per_year_wet_rule_b == 0).sum()); ax.set_title(f"False alarms: none at {z} of {len(q)} stations, {q.false_per_year_wet_rule_b.max():.0f} a year at one")
    fig.legend(handles=[Patch(fc=c, hatch=h, ec="white", label=n if n != "unknown" else "no cause found") for n, c, h in cs if q["rule_b_wet: " + n].sum()] + [Line2D([], [], color="k", lw=1.2, label="95 % range"),
        Line2D([], [], color="k", ls="--", lw=1, label='limit for "supported"'), Line2D([], [], color="k", ls=":", lw=1, label='limit for "drop"')], loc="outside lower center", ncols=3)
    return fig

FIGS = {"fig1_sealed_flows.png": fig1, "fig2_tradeoff.png": fig2, "fig3_false_alarms.png": fig3}
if __name__ == "__main__":
    for name, make in FIGS.items():
        fig = make(); fig.savefig(HERE / name); plt.close(fig)
