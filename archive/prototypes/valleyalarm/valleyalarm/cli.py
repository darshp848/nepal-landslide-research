"""Command line. Everything is written to files or to the screen; nothing is ever sent."""
from __future__ import annotations

import argparse
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from .config import load_network, load_places, load_rule, rule_for

BANNER = "RESEARCH SOFTWARE, NOT A LIFE-SAFETY SYSTEM. Nothing is sent to anyone."


def _time(s):
    t = datetime.fromisoformat(s.replace("Z", "+00:00"))
    return (t if t.tzinfo else t.replace(tzinfo=timezone.utc)).timestamp()


def _new_folder(path):
    """Records are append-only: a new run never goes into an old one."""
    p = Path(path)
    if (p / "decisions.jsonl").exists():
        sys.exit(f"{p} already holds a record. Choose another --out folder.")
    return p


def _show(rows, t_event=None):
    for r in rows:
        if r["action"] not in ("START", "HEALTH", "WATCH", "DROP", "NOTE", "REFUSED"):
            when = r["time"] if t_event is None else f"+{r['now'] - t_event:5.0f} s"
            print(f"{when}  {r['action']:7s} {r['reason']}")


def demo(a):
    from .engine import Engine, Packet, ValleyRow
    from .simulate import scenario
    from .simulate import sources as S
    net, rule, rng = load_network("hypothetical8"), load_rule(), np.random.default_rng(a.seed)
    fs, t0, t_ev, n = 20.0, 1_800_000_000.0, 2400.0, int(2400 + 60 * a.minutes)
    z = net.zones[0]
    ev = scenario.Event(t_ev, S.landslide(a.volume * 1e6, rng), z.lat, z.lon, zone=z.code, speed_factor=a.speed)
    x = scenario.traces(net, n, fs, [ev], rng)
    vx, truth = scenario.valley(net, load_places(), n, [ev], rng)
    items, k = [], int(5 * fs)
    for code, d in x.items():
        items += [Packet(code, t0 + i / fs, fs, d[i:i + k], t0 + (i + k) / fs + 5) for i in range(0, len(d), k)]
    for code, d in vx.items():
        items += [ValleyRow(code, t0 + i, float(d[i]), t0 + i + 5) for i in np.flatnonzero(np.isfinite(d))]
    e = Engine(net, rule_for(net, rule), simulated=True, out_dir=_new_folder(a.out))
    print(BANNER)
    print(f"SIMULATED collapse of {a.volume:g} million m3 near the {z.name}, SIMULATED ground motion, INVENTED stations.\n")
    for q in sorted(items, key=lambda q: (q.t_avail, q.code)):
        e.feed(q)
    _show(e.recorder.rows, t0 + t_ev)
    print("\nTrue arrival of the flow at the sites, minutes after the collapse:")
    print("  " + ", ".join(f"{c} {(v[0] - t_ev) / 60:.0f}" for c, v in truth.items() if v))
    print(f"\nRecord: {Path(a.out) / 'decisions.jsonl'}   CAP 1.2 drafts (status Test): {Path(a.out) / 'cap'}")
    return 0


def replay(a):
    from .replay import fast_run, features_from_archive, read_valley_file
    from .replay import replay as packets
    net = load_network(a.network)
    rule, t0, t1 = rule_for(net, load_rule(a.rule)), _time(a.start), _time(a.end)
    out = _new_folder(a.out)
    print(BANNER)
    if a.fast:
        e = fast_run(net, rule, features_from_archive(a.archive, net, rule, t0, t1), t0, t1, simulated=False, out_dir=out)
    else:
        e = packets(a.archive, net, rule, t0, t1, out_dir=out, valley=read_valley_file(a.valley) if a.valley else ())
    print(f"REAL recordings, network {net.name}, {a.start} to {a.end}")
    _show(e.recorder.rows)
    count = lambda n: sum(r["action"] == n for r in e.recorder.rows)  # noqa: E731
    print(f"level 1: {count('LEVEL1')}   level 2: {count('LEVEL2')}   cancelled: {count('CANCEL')}   record: {out / 'decisions.jsonl'}")
    return 0


def live(a):
    from .engine import Engine
    from .live import run_live
    from .sources import fdsn, seedlink
    net = load_network(a.network)
    until = time.time() + 60 * a.minutes
    if a.source == "seedlink":
        if not a.server:
            sys.exit("--server HOST:PORT is needed for SeedLink")
        src = _until(seedlink.listen(net, a.server), until)
    else:
        src = fdsn.poll(net, base=a.server or "EARTHSCOPE", until=until)
    print(BANNER, flush=True)
    e = run_live(src, Engine(net, rule_for(net, load_rule(a.rule)), simulated=False, out_dir=_new_folder(a.out)))
    _show(e.recorder.rows)
    return 0


def _until(source, t):
    for p in source:
        yield p
        if time.time() > t:
            return


def verify(a):
    from .record import verify as check
    try:
        print(f"{check(a.record)} lines, unchanged since they were written")
        return 0
    except ValueError as e:
        print(e)
        return 1


def actions(a):
    from .actions import as_text, load_actions, table
    t = load_actions(a.file)
    rows = table(t["actions"], t["events_per_year"], {1: a.caught1, 2: a.caught2}, {1: a.false1, 2: a.false2})
    print(as_text(t, rows))
    return 0


def simulate(a):
    from .simulate.campaign import run
    run(a.out, trials=a.trials, days=a.days, workers=a.workers)
    return 0


def plots(a):
    from .plots import draw_all
    for p in draw_all(a.results):
        print(p)
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="valleyalarm", description=BANNER)
    s = p.add_subparsers(dest="cmd", required=True)

    q = s.add_parser("demo", help="one simulated collapse, from the first shaking to the flow at a valley sensor")
    q.add_argument("--volume", type=float, default=100, help="million m3")
    q.add_argument("--speed", type=float, default=1.0, help="true travel time / table travel time")
    q.add_argument("--minutes", type=float, default=60)
    q.add_argument("--seed", type=int, default=1)
    q.add_argument("--out", required=True)
    q.set_defaults(run=demo)

    q = s.add_parser("replay", help="run an archive as if it were arriving now")
    q.add_argument("archive", help="SDS tree, folder of miniSEED files or one file")
    q.add_argument("--network", default="nepal_open", help="name or path of a network file")
    q.add_argument("--from", dest="start", required=True)
    q.add_argument("--to", dest="end", required=True)
    q.add_argument("--rule", help="another rule file")
    q.add_argument("--valley", help="JSON lines of valley sensor messages")
    q.add_argument("--fast", action="store_true", help="same decisions, for months of data")
    q.add_argument("--out", required=True)
    q.set_defaults(run=replay)

    q = s.add_parser("live", help="listen to an open data source, write decisions to files")
    q.add_argument("--source", choices=["seedlink", "fdsn"], required=True)
    q.add_argument("--server", help="SeedLink HOST:PORT, or FDSN data centre name")
    q.add_argument("--network", default="nepal_open")
    q.add_argument("--rule")
    q.add_argument("--minutes", type=float, default=60)
    q.add_argument("--out", required=True)
    q.set_defaults(run=live)

    q = s.add_parser("verify", help="check that a decision record was not changed")
    q.add_argument("record")
    q.set_defaults(run=verify)

    q = s.add_parser("actions", help="which action is worth it at which false-alarm rate")
    q.add_argument("--file", help="action table with agreed values; default: placeholders")
    for level, caught, false in ((1, 0.7, 12.0), (2, 0.6, 0.2)):
        q.add_argument(f"--caught{level}", type=float, default=caught, help=f"share of collapses that reach level {level} in time")
        q.add_argument(f"--false{level}", type=float, default=false, help=f"false level {level} per year")
    q.set_defaults(run=actions)

    q = s.add_parser("simulate", help="all simulated curves (about half an hour)")
    q.add_argument("--out", default="results/simulated")
    q.add_argument("--trials", type=int, default=100)
    q.add_argument("--days", type=int, default=60)
    q.add_argument("--workers", type=int, default=4)
    q.set_defaults(run=simulate)

    q = s.add_parser("plots", help="draw the figures from the result tables")
    q.add_argument("--results", default="results")
    q.set_defaults(run=plots)

    a = p.parse_args(argv)
    return a.run(a)


if __name__ == "__main__":
    sys.exit(main())
