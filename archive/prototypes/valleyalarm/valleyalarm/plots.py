"""Draw the figures from the tables in results/. Simulated, planted and real evidence never share a figure unmarked."""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from . import stats
from .simulate.campaign import read_csv

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"        # colour-blind safe in this order
INK, SOFT, GRID = "#191919", "#666666", "#e4e4e4"
NETS = {"hiclimb2003": ("Hi-CLIMB 2003-04, 8 stations", BLUE, "o"), "namaste2015": ("NAMASTE 2015, 8 stations", ORANGE, "s"),
        "nepal_open": ("KKN and EVN 2026, 2 stations", AQUA, "^")}


def share_by_time(trials, times):
    """Share of ALL planted collapses that had raised level 1 by each time."""
    d = [float(t["delay_s"]) for t in trials if t["found"] == "True"]
    return [sum(v <= s for v in d) / len(trials) for s in times]


def pooled_rates(folder, networks, limit):
    k, sm = defaultdict(int), defaultdict(float)
    for n in networks:
        for f in sorted(Path(folder).glob(f"{n}_*_curve.csv")):
            for r in read_csv(f):
                if r["limit"] == limit:
                    k[float(r["value"])] += int(r["level1"])
                    sm[float(r["value"])] += float(r["station_months"])
    out = {}
    for v in sorted(k):
        lo, hi = stats.rate_interval(k[v], sm[v])
        out[v] = dict(level1=k[v], station_months=sm[v], rate=k[v] / sm[v], lo=lo, hi=hi)
    return out


# ---- drawing ------------------------------------------------------------------------------------------------------------
def _axes(n=1, size=(6.4, 4.2), top=0.88, **kw):
    """n panels in a row; the strip above `top` is kept for title and subtitle."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9.5, "text.color": INK, "axes.labelcolor": INK, "xtick.color": SOFT, "ytick.color": SOFT, "font.family": "DejaVu Sans"})
    f, ax = plt.subplots(1, n, figsize=size, squeeze=False, layout="constrained", **kw)
    f.get_layout_engine().set(rect=(0, 0, 1, top))
    for a in ax[0]:
        a.spines[["top", "right"]].set_visible(False)
        a.spines[["left", "bottom"]].set_color(GRID)
        a.grid(axis="y", color=GRID, lw=1)
        a.set_axisbelow(True)
        a.tick_params(length=0, which="both", pad=7)
    return f, list(ax[0])


def _title(f, text, sub):
    h = f.get_figheight()
    f.text(0.012, 1 - 0.08 / h, text, fontsize=11.5, fontweight="bold", ha="left", va="top")
    f.text(0.012, 1 - 0.31 / h, sub, fontsize=8.8, color=SOFT, ha="left", va="top")


def _below(a, ncols):
    a.legend(frameon=False, fontsize=8.8, loc="upper center", bbox_to_anchor=(0.5, -0.17), ncols=ncols)


def _plain_log(a, x):
    a.set_xscale("log")
    a.set_xticks(x, [f"{v:g}" for v in x])
    a.minorticks_off()


def _line(a, x, y, colour, marker="o", label=None, lo=None, hi=None):
    if lo is not None:
        a.fill_between(x, lo, hi, color=colour, alpha=0.10, lw=0)
    a.plot(x, y, color=colour, lw=2, marker=marker, ms=7, mec="white", mew=1.5, label=label, solid_capstyle="round", clip_on=False, zorder=3)


def _mark(a, y, text, x=1.0):
    a.axhline(y, color=SOFT, lw=1.5, dashes=(6, 4), zorder=2)
    a.text(x, y, text, transform=a.get_yaxis_transform(), ha="right", va="bottom", fontsize=8.5, color=SOFT)


def _percent(a, top=1.0):
    from matplotlib.ticker import PercentFormatter
    a.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
    a.set_ylim(0, top)


def _volumes(a, v):
    _plain_log(a, v)
    a.set_xlabel("volume of the simulated collapse, million m³ (log scale)")


def _save(f, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    f.savefig(path, dpi=200, facecolor="white")
    import matplotlib.pyplot as plt
    plt.close(f)
    return path


def _col(rows, *names):
    return [[float(r[n]) for r in rows] for n in names]


def miss_by_size(tables, title, sub, path):
    f, (a,) = _axes()
    for t, (label, colour, marker) in tables:
        v, m, lo, hi = _col(read_csv(t), "volume_mm3", "missed_share", "missed_lo", "missed_hi")
        _line(a, v, m, colour, marker, label, lo, hi)
    _volumes(a, v)
    _percent(a)
    a.set_ylabel("missed (no level 1 within 300 s)")
    if len(tables) > 1:
        _below(a, 2)
    _title(f, title, sub)
    return _save(f, path)


def delay(trials, title, sub, path, sizes=(10, 30, 100)):
    f, (a,) = _axes()
    s = list(range(0, 301, 2))
    for v, c in zip(sizes, (AQUA, ORANGE, BLUE)):
        q = [t for t in trials if float(t["volume_mm3"]) == v]
        y = share_by_time(q, s)
        a.plot(s, y, color=c, lw=2, label=f"{v} million m³ (n = {len(q)})")
        a.annotate(f"{v}", (300, y[-1]), xytext=(5, 0), textcoords="offset points", va="center", fontsize=9, color=INK)
    a.axvline(180, color=SOFT, lw=1.5, dashes=(6, 4))
    a.text(183, 0.02, "in time: 180 s", fontsize=8.5, color=SOFT)
    a.set_xlim(0, 300)
    _percent(a)
    a.set_xlabel("seconds after the collapse began")
    a.set_ylabel("share of all collapses with level 1")
    _below(a, 3)
    _title(f, title, sub)
    return _save(f, path)


def trade_off(planted, real, path):
    f, ax = _axes(2, (8.6, 4.6), top=0.85, sharey=True, sharex=True)
    for a, (n, (label, _, _)) in zip(ax, list(NETS.items())[:2]):
        rate = pooled_rates(real, [n], "force")
        rows = [r for t in sorted(planted.glob(f"{n}_*_miss_curve.csv")) for r in read_csv(t) if r["limit"] == "force"]
        for v, c, m in ((10, AQUA, "^"), (30, ORANGE, "s"), (100, BLUE, "o")):
            q = {float(r["value"]): float(r["missed_share"]) for r in rows if float(r["volume_mm3"]) == v}
            x = [rate[k]["rate"] for k in sorted(q)]
            _line(a, x, [q[k] for k in sorted(q)], c, m, f"{v} million m³")
            if 10.5 in q:
                a.plot([rate[10.5]["rate"]], [q[10.5]], "o", ms=13, mfc="none", mec=INK, mew=1.5, zorder=4, clip_on=False)
        _percent(a)
        a.set_title(f"{label}, {rate[10.5]['station_months']:.0f} station-months", fontsize=9.5, loc="left", color=INK)
        a.set_xlabel("false level 1 per station-month (real recordings)")
    ax[0].set_ylabel("missed (simulated collapse in real background)")
    ax[1].legend(frameon=False, fontsize=8.8, loc="upper right")
    ax[0].set_xlim(0, 0.32)
    _title(f, "Fewer false alarms cost missed collapses", "Each point: another lower limit for the force, 10^10 to 10^11.5 N. Ring: frozen rule.\nHeld-out data. The false-alarm axis rests on one or two alarms per network.")
    return _save(f, path)


def false_alarms(real, path):
    f, ax = _axes(3, (9.4, 3.9), top=0.86)
    for a, (n, (label, colour, marker)) in zip(ax, NETS.items()):
        r = pooled_rates(real, [n], "force")
        x = list(r)
        _line(a, x, [q["rate"] for q in r.values()], colour, marker, None, [q["lo"] for q in r.values()], [q["hi"] for q in r.values()])
        a.set_title(f"{label.split(',')[0]}\n{r[10.5]['level1']} level 1 in {r[10.5]['station_months']:.1f} station-months", fontsize=9, loc="left")
        a.set_xlabel("lowest force, log10 N")
        _mark(a, 0.5 if n == "nepal_open" else 0.125, f"pass mark {0.5 if n == 'nepal_open' else 0.125}")
        a.set_ylim(0, 1.05 * max(q["hi"] for q in r.values()))
    ax[0].set_ylabel("level 1 per station-month")
    _title(f, "Level 1 on real recordings, held-out months", "Shaded: exact 95 % interval. Frozen limit: 10.5. Vertical scales differ. The 2026 panel includes one true alarm.")
    return _save(f, path)


def stress(table, path):
    rows = read_csv(table)
    names = [("stations lost", "stations lost, of 8"), ("clock error s", "clock error, s (1 sigma)"), ("data missing", "share of data missing"), ("noise", "noise, times normal")]
    f, ax = _axes(4, (9.4, 3.4), top=0.84, sharey=True)
    for a, (n, label) in zip(ax, names):
        q = [r for r in rows if r["test"] == n]
        m, lo, hi = _col(q, "missed_share", "missed_lo", "missed_hi")
        _line(a, range(len(q)), m, BLUE, "o", None, lo, hi)
        a.set_xticks(range(len(q)), [f"{float(r['setting']):g}" for r in q])
        a.set_xlabel(label)
        _percent(a)
    ax[0].set_ylabel("missed")
    _title(f, "What breaks it", f"SIMULATED: 100 million m³, invented eight-station network, n = {rows[0]['n']} per point.")
    return _save(f, path)


def flow_speed(table, path):
    f, (a,) = _axes()
    r = read_csv(table)
    x, n, l2, w1 = _col(r, "speed_factor", "n", "level2_from_flow", "window_level1")
    w2 = [float(q["window_level2"]) if q["window_level2"] else float("nan") for q in r]
    _line(a, x, [k / m for k, m in zip(l2, n)], BLUE, "o", "flow confirmed (level 2)")
    _line(a, x, w1, ORANGE, "s", "arrival inside the range announced at level 1")
    _line(a, x, w2, AQUA, "^", "arrival inside the range announced at level 2")
    _plain_log(a, x)
    _percent(a, 1.0)
    a.set_xlabel("true travel time / travel time in the table (log scale)")
    a.set_ylabel("share of trials, or of places")
    _below(a, 1)
    _title(f, "If the flow is faster or slower than the table says", f"SIMULATED: 100 million m³, invented valley sensors, n = {int(n[0])} per point.")
    return _save(f, path)


def silence(table, path):
    f, ax = _axes(2, (8.6, 4.2), sharey=True)
    r = [q for q in read_csv(table) if float(q["site_cut_by_quake"]) == 0]
    x, y, lo, hi, m = _col(r, "outages_per_site_day", "agree_share", "lo", "hi", "formula")
    a = ax[0]
    _line(a, x, y, BLUE, "o", "simulated", lo, hi)
    a.plot(x, m, color=ORANGE, lw=2, label="formula", zorder=2)
    _plain_log(a, x)
    a.set_xlabel("ASSUMED outages per site and day (log)")
    a.set_ylabel("false level 1 that reach level 2")
    a.set_title("Random outages", loc="left", fontsize=9.5)
    a.legend(frameon=False, fontsize=8.8, loc="upper left")
    _percent(a, 0.7)
    a = ax[1]
    q = [k for k in read_csv(table) if float(k["site_cut_by_quake"]) > 0]
    for s, c, mk in ((0.2, BLUE, "o"), (0.5, ORANGE, "s")):
        z = [k for k in q if float(k["site_cut_by_quake"]) == s]
        d, y, lo, hi = _col(z, "mean_delay_min", "agree_share", "lo", "hi")
        _line(a, d, y, c, mk, f"cuts {s:.0%} of the sites", lo, hi)
    _plain_log(a, d)
    _percent(a, 0.7)
    a.set_title("Earthquake that also cuts sites", loc="left", fontsize=9.5)
    a.set_xlabel("ASSUMED minutes until a cut site falls silent (log)")
    a.legend(frameon=False, fontsize=8.8, loc="upper right")
    _title(f, "How often a false level 1 and a silent site agree by chance", "SIMULATED, no flow at all. Outage and damage rates are assumptions, not measurements.")
    return _save(f, path)


def draw_all(results):
    R = Path(results)
    P, Q, Z = R / "planted", R / "real", R / "simulated"
    out = []
    planted = [(t, NETS[n]) for n in NETS for t in sorted(P.glob(f"{n}_*_miss.csv"))]
    if planted:
        out.append(miss_by_size(planted, "Small collapses are missed; two stations are not enough", "SIMULATED collapses added to REAL held-out background. Shaded: 95 % interval.", P / "miss_by_size.png"))
        for n in list(NETS)[:2]:
            t = [r for f in sorted(P.glob(f"{n}_*_trials.csv")) for r in read_csv(f)]
            out.append(delay(t, "Time to level 1", f"SIMULATED collapses in REAL background, {NETS[n][0]}.", P / f"delay_{n}.png"))
    if list(Q.glob("*_curve.csv")):
        out.append(false_alarms(Q, Q / "false_alarms.png"))
        if planted:
            out.append(trade_off(P, Q, P / "trade_off.png"))
    if (Z / "miss_by_size.csv").exists():
        label = [(Z / "miss_by_size.csv", ("invented network, 8 stations", BLUE, "o"))]
        out.append(miss_by_size(label, "Missed collapses by size", "SIMULATED: collapses, background and network. Shaded: 95 % interval.", Z / "miss_by_size.png"))
        out.append(delay([t for t in read_csv(Z / "trials.csv") if t["test"] == "size"], "Time to level 1", "SIMULATED: collapses, background and network.", Z / "delay.png"))
        out += [stress(Z / "stress.csv", Z / "stress.png"), flow_speed(Z / "flow_speed.csv", Z / "flow_speed.png"), silence(Z / "silence_by_chance.csv", Z / "silence_by_chance.png")]
    return out
