#!/usr/bin/env python3
"""results/*.json -> docs/RESULTS.md. Every number on that page comes from here."""
import json
import math
import re
from pathlib import Path

import requests
from obspy import UTCDateTime as U
from obspy.geodetics import gps2dist_azimuth
from scipy.stats import beta, chi2

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def poisson(n, years):
    lo = chi2.ppf(0.025, 2 * n) / 2 if n else 0.0
    return n / years, lo / years, chi2.ppf(0.975, 2 * n + 2) / 2 / years


def share(k, n):
    return (beta.ppf(0.025, k, n - k + 1) if k else 0.0), (beta.ppf(0.975, k + 1, n - k) if k < n else 1.0)


def end(b, name):
    return float(re.search(rf"\b{name} (-?[\d.]+)", b["end"])[1])


def quakes_for(b, plan):
    """The earthquakes that fit each alarm: P or S waves or their tail were at the station when it began."""
    known = {f"{x['net']}.{x['sta']}": (x["lat"], x["lon"]) for c in plan["collapses"] + plan["earthquakes"] for x in c["stations"]}
    known.update({"21.UT57": (28.001, 85.567), "21.UT59": (28.006, 85.539)})
    here = known[b["station"]]
    f = ROOT / "cache" / f"quakes_{b['station']}_{b['start']}.json"     # USGS list, one question for each month and size
    if not f.exists():
        listed = {}
        for r, m in ((300, 0), (1500, 5), (20000, 6.5)):
            q = requests.get("https://earthquake.usgs.gov/fdsnws/event/1/query", timeout=60, params=dict(
                format="geojson", latitude=here[0], longitude=here[1], maxradiuskm=r, minmagnitude=m,
                starttime=str(U(b["start"]) - 7200)[:19], endtime=str(U(b["start"]) + b["days"] * 86400)[:19]))
            q.raise_for_status()
            for e in q.json()["features"]:
                listed[e["id"]] = (e["properties"]["time"] / 1000, e["properties"]["mag"], *e["geometry"]["coordinates"])
        f.parent.mkdir(exist_ok=True)
        f.write_text(json.dumps(list(listed.values())))
    events = []
    for t, mag, lon, lat, depth in json.loads(f.read_text()):
        d = gps2dist_azimuth(*here, lat, lon)[0] / 1000
        path = math.hypot(d, depth or 0)
        # Rough and guessed: smaller earthquakes at this distance would hardly shake a station.
        if mag is not None and mag >= 2.2 * math.log10(max(path, 10)) - 1.7:
            events.append((t + path / (8 if d < 1500 else 14) - 15, t + path / 3 + 30, f"M{mag} at {d:.0f} km"))
    begin = [U(b["start"]).timestamp + a["onset"] for a in b["python_alarms"]]
    return [[text for lo, hi, text in events if lo <= t <= hi][:2] for t in begin]


def cell(r):
    if r is None:
        return "-"
    return "missed" if r["alarm_s"] is None else f"{r['alarm_s']:+d} s"


def main():
    ev = json.loads((ROOT / "results/events.json").read_text())
    plan = json.loads((HERE / "plan.json").read_text())
    bg = [json.loads(f.read_text()) for f in sorted((ROOT / "results/background").glob("*.json"))]
    ran = [b for b in bg if not b.get("failed") and not b.get("crashed")]
    planned, crashed = sum(b["want"] for b in plan["background"]), [b for b in bg if b.get("crashed")]
    assert len(bg) == planned, f"{len(bg)} of {planned} background months have a result"
    out = []
    p = out.append

    col = [e for e in ev if e["kind"] == "collapse"]
    eq = [e for e in ev if e["kind"] == "earthquake"]
    cu, eu = [e for e in col if e["first"]], [e for e in eq if e["first"]]
    recs = [r for e in ev for r in (e["first"], e["second"]) if r]
    n_c = sum(len(r["c_alarms"]) for r in recs) + sum(len(b["c_alarms"]) for b in ran)
    diffs = [abs(x - y["t"]) for b in ran for x, y in zip(b["c_alarms"], b["python_alarms"])] + \
            [abs(x - y) for r in recs for x, y in zip(r["c_alarms"], r["python_alarms"])]
    same_ev = all(r["same"] for r in recs)
    same_bg = all(len(b["c_alarms"]) == len(b["python_alarms"]) and all(abs(x - y["t"]) <= 1 for x, y in zip(b["c_alarms"], b["python_alarms"])) for b in ran)
    m1 = same_ev and same_bg
    m2 = not crashed and all(r["exit_code"] == 0 for r in recs) and all(b["exit_code"] == 0 and end(b, "max_health_gap_ms") <= 605000 and end(b, "max_silence_ms") <= 3000 and
             end(b, "max_episode_s") <= 901 and end(b, "waiting") == 0 and
             end(b, "faults") == 0 for b in ran) and any(b["safe"] for b in ran)
    sent = [x for r in recs for x in r["sent_ms"]] + [x for b in ran for x in b["sent_ms"]]
    fit = (HERE.parent / "results/fit.txt").read_text().strip()
    lat = re.search(r"worst (\d+) ms", fit)
    free = re.search(r"free (\d+)% and (\d+)%", fit)
    power = re.search(r"at -20 C: (\d+) days", (ROOT / "hardware/POWER.md").read_text())

    p("# Results\n\nWritten by `replay/report.py`; do not edit by hand. Marks: [PASS_MARKS.md](PASS_MARKS.md), set before the first result.\n")
    p("**The replay checks the code, not the idea.** The recordings are few, many come from one volcano, and most collapses are "
      "known because instruments heard them. Whether the rule is any good is for the study `valleyhead`.\n")
    p("## Pass marks\n\n| Mark | Result | |\n|---|---|---|")
    ok = lambda b: "**passed**" if b else "**FAILED**"
    p(f"| M1 C and Python decide alike, within 1 s | {ok(m1)} | {len(recs)} event recordings and {len(ran)} background months, {n_c} alarms, "
      f"largest difference {max(diffs, default=0)} s |")
    p(f"| M2 Thirty days of real noise: no crash, no stuck state, no lost sign of life | {ok(m2)} | {len(ran)} months at {len({b['station'] for b in ran})} stations, "
      f"{sum(b['safe'] for b in ran)} of them with memory and overflow checks. Longest time between signs of life "
      f"{max(end(b, 'max_health_gap_ms') for b in ran) / 1000:.1f} s (limit 605), longest time without a decision "
      f"{max(end(b, 'max_silence_ms') for b in ran) / 1000:.2f} s (limit 3), longest episode {max(end(b, 'max_episode_s') for b in ran):.0f} s (limit 900) |")
    p(f"| M3 Message has left within 5 s | {ok(int(lat[1]) <= 5000 and max(sent) <= 5000)} | Worst {int(lat[1]) / 1000:.1f} s in 1,000 trials with others "
      f"talking 20 % of the time; worst {max(sent) / 1000:.1f} s in {len(sent)} replayed alarms |")
    p(f"| M4 At least 20 % of program and working memory free | {ok(int(free[1]) >= 20 and int(free[2]) >= 20)} | {free[1]} % and {free[2]} % free, "
      "**with a guessed allowance** for the hardware layer that nobody has written |")
    p(f"| M5 Fourteen days without sun at -20 C | {ok(int(power[1]) >= 14)} | {power[1]} days by calculation, with cells that are not recharged |")

    caught = [e for e in cu if e["first"]["alarm_s"] is not None]
    anyc = [e for e in cu if e["first"]["alarm_s"] is not None or (e["second"] and e["second"]["alarm_s"] is not None)]
    lo, hi = share(len(caught), len(cu))
    p(f"\n## Collapses\n\n**{len(caught)} of {len(cu)} raised an alarm at the first station** ({len(caught) / len(cu):.0%}, 95 % interval {lo:.0%} to {hi:.0%}, "
      f"which treats them as independent; {sum('Iliamna' in e['place'] for e in cu)} of the {len(cu)} are from one volcano). "
      f"Without the records with a flat top: {sum(e['first']['flat_top'] <= 0.15 for e in caught)} of {sum(e['first']['flat_top'] <= 0.15 for e in cu)}. "
      f"With either of two stations: {len(anyc)}. {len(col) - len(cu)} more had no usable open record.\n")
    p("Time: seconds from the listed start, which can be wrong by a minute. *Decision*: seconds from the first loud second to the alarm. "
      "*Flat top*: share of samples at the recorder's limit in the loudest 10 s; above about 15 % the recorder was probably overloaded and the signal looks longer than it was.\n")
    p("| Collapse | Million m3 | Station, km | Alarm | Decision, s | Peak, um/s | Times usual | Flat top | Second station | Seconds shifted |\n|---|---|---|---|---|---|---|---|---|---|")
    for e in cu:
        r, s = e["first"], e["second"]
        dec = f"{r['decision_after_onset_s']}" if r["alarm_s"] is not None else "-"
        shift = [x is not None for x in r["shifted_alarm_s"]]
        p(f"| {e['place']} {e['t'][:10]} | {e['volume_Mm3'] or '?'} | {r['sta']}, {r['km']} | {cell(r)} | {dec} | {r['peak_um_s']:.2g} | "
          f"{r['peak_um_s'] / r['background_um_s']:.0f} | {r['flat_top']:.0%} | {(s['sta'] + ', ' + str(s['km']) + ' km: ' + cell(s)) if s else '-'} | "
          f"{'same' if all(x == (r['alarm_s'] is not None) for x in shift) else f'{sum(shift)} of 3 alarm'} |")
    p("\nNo usable record: " + "; ".join(f"{e['place']} {e['t'][:10]} ({', '.join(u['sta'] + ' ' + u['why'] for u in e['unusable'][:2])})" for e in col if not e["first"]) + ".")

    two = [e for e in cu if e["pair"]]
    early = lambda e: min((r["alarm_s"] for r in (e["first"], e["second"]) if r["alarm_s"] is not None), default=None)
    yes = [e for e in two if e["pair"]["agreed_s"] is not None]
    p(f"\n### Two stations, both records through two linked stations\n\n**They agreed in {len(yes)} of {len(two)} collapses.** "
      f"At least one of the two gave an alarm in {sum(early(e) is not None for e in two)}.\n")
    p("| Collapse | Stations | First alarm | Agreed |\n|---|---|---|---|")
    for e in two:
        g = lambda v: "none" if v is None else f"{v:+d} s"
        p(f"| {e['place']} {e['t'][:10]} | {e['first']['sta']}, {e['second']['sta']}, {e['second']['km_from_first']} km apart | {g(early(e))} | {g(e['pair']['agreed_s'])} |")

    rang = [e for e in eu if e["first"]["alarm_s"] is not None]
    clip = [e for e in rang if e["first"]["flat_top"] > 0.15]
    p(f"\n## Near earthquakes\n\n**{len(rang)} of {len(eu)} raised a false alarm**; {len(clip)} of these on a record with a flat top. "
      f"Without such records: {len(rang) - len(clip)} of {sum(e['first']['flat_top'] <= 0.15 for e in eu)}. "
      f"{len(eq) - len(eu)} more had no usable record. Different stations can share an earthquake.\n")
    p("| Earthquake | km away, depth | Station | Alarm | Peak, um/s | Seconds in the broad top | Quake-shaped | Flat top |\n|---|---|---|---|---|---|---|---|")
    for e in eu:
        r = e["first"]
        x = r.get("episode") or {}
        p(f"| M{e['mag']} {e['t'][:10]} | {e['km']:.0f}, {e['depth']:.0f} | {r['sta']} | {'**' + cell(r) + '**' if r['alarm_s'] is not None else 'none'} | "
          f"{r['peak_um_s']:.2g} | {x.get('top_best', '-')} | {'yes' if x.get('quake_shaped') else 'no'} | {r['flat_top']:.0%} |")

    years = sum(b["days"] * b["coverage"] for b in ran) / 365.25
    n = sum(len(b["python_alarms"]) for b in ran)
    rate, a, z = poisson(n, years)
    q = [quakes_for(b, plan) for b in ran]
    nq = sum(bool(x) for y in q for x in y)
    r2 = poisson(n - nq, years)
    p(f"\n## False alarms on real noise\n\n**{n} alarms in {years:.2f} station-years: {rate:.0f} for each station and year, 95 % interval {a:.0f} to {z:.0f}.** "
      f"{nq} of them fit a listed earthquake in time, distance and rough size (at most: some fit by chance); without those {r2[0]:.0f} a year ({r2[1]:.0f} to {r2[2]:.0f}). No collapse is known to me for these days, "
      "but nobody has checked the rest: a real, harmless rockfall would be counted as false here. The interval assumes that alarms come independently; "
      "they cluster by station, so the true uncertainty is wider.\n")
    p("**The average hides the point: it is the place that counts.**\n\n| Station | Months | Alarms | A year, 95 % interval |\n|---|---|---|---|")
    for st in sorted({b["station"] for b in ran}):
        mine = [b for b in ran if b["station"] == st]
        k, y = sum(len(b["python_alarms"]) for b in mine), sum(b["days"] * b["coverage"] for b in mine) / 365.25
        x = poisson(k, y)
        p(f"| {st} | {len(mine)} | {k} | {x[0]:.0f} ({x[1]:.0f} to {x[2]:.0f}) |")
    p("")
    p("| Station | Start | Data | Alarms | Fit an earthquake | Usual noise, um/s | With shifted seconds | Whole station |\n|---|---|---|---|---|---|---|---|")
    for b, x in zip(ran, q):
        p(f"| {b['station']} | {b['start']} | {b['coverage']:.0%} | {len(b['python_alarms'])} | {sum(bool(y) for y in x)} | {b['background_um_s']:.3f} | "
          f"{', '.join(str(len(y)) for y in b['shifted_alarms'])} | {len(b['node_alarms'])} |")
    gone = [f"{b['station']} {d}" for b in bg for d in b["skipped_for_gaps"]]
    p(f"\nStart days passed over because more than 10 % of the data were missing: {len(gone)} ({'; '.join(gone)}).")
    fails = [b["station"] for b in bg if b.get("failed")]
    if fails:
        p(f"**Planned but not run, because no planned start day had enough data:** {', '.join(fails)}. Spot checks of H0510 and H0655 found no open data at all.")
    busy = [b for b in ran if len(b["python_alarms"]) > 20]
    for b in busy:
        t = [(U(b["start"]) + a["onset"] + 5.75 * 3600).hour for a in b["python_alarms"]]
        p(f"\n{b['station']}, {b['start']}: {sum(6 <= h < 19 for h in t)} of {len(t)} alarms came between 06:00 and 19:00 Nepal time. People, vehicles or machines are the likely cause (inferred, not checked). A list of them is in `results/background/`.")
    p("\nEvery alarm at the other stations, with the earthquake that fits it:\n\n| Station | Day and time | Peak, um/s | Seconds in the broad top | Earthquake |\n|---|---|---|---|---|")
    for b, x in zip(ran, q):
        if b in busy:
            continue
        for al, y in zip(b["python_alarms"], x):
            p(f"| {b['station']} | {str(U(b['start']) + al['onset'])[:19]} | {al['peak_um_s']:.2g} | {al['top_s']} | {', '.join(y) or '-'} |")

    others = sum(r["other_alarms"] for r in recs)
    p(f"\nIn the {len(recs)} days before the events above there were {others} further alarms. They are not in the rate, because days next to a collapse or on an active volcano are not ordinary days.")
    if crashed:
        p(f"\n**Crashed months:** {crashed}")
    p("\n## Processor\n\n```\n" + fit + "\n```")
    (ROOT / "docs/RESULTS.md").write_text("\n".join(out) + "\n")
    print("\n".join(out)[:200000])


if __name__ == "__main__":
    main()
