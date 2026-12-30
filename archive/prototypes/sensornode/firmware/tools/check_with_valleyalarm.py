#!/usr/bin/env python3
"""Feeds the gateway's site lines to the alarm software's own reader and its rule for two sensors in order.

    check_with_valleyalarm.py PATH_TO_valleyalarm sites.jsonl KEY true_speed_m_s

PATH_TO_valleyalarm is a checkout of the valleyalarm folder. Needs numpy and scipy. Not part of `make test`,
because the alarm software lives on another branch.
"""
import sys
from datetime import datetime, timezone
from types import SimpleNamespace

path, file, key, speed = sys.argv[1], sys.argv[2], sys.argv[3].encode(), float(sys.argv[4])
sys.path.insert(0, path)
from valleyalarm.config import ValleySensor, load_rule  # noqa: E402
from valleyalarm.sensor_message import Reader  # noqa: E402
from valleyalarm.valley import Site, order_key  # noqa: E402

rule = load_rule()
names = ["n1-u1", "n1-u2", "n1-u3"]
place = [SimpleNamespace(zone="Z", km=10.0 + i, lo_min=1, hi_min=60, name=n) for i, n in enumerate(names)]
sites = {n: Site(ValleySensor(n, "Z", 10.0 + i, "geophone"), rule, place) for i, n in enumerate(names)}
reader, refused, first = Reader({n: key for n in names}), 0, None
count = 0
for raw in open(file, "rb"):
    raw, count = raw.strip(), count + 1
    text = raw.split(b'"t":"')[1][:20].decode()
    now = datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
    try:
        m = reader.read(raw, now)
    except ValueError as e:
        refused += 1
        print("refused:", e, raw)
        continue
    sites[m["site"]].message(m, now)
    found = order_key(list(sites.values()), now, rule.valley.order_speed_ms)
    if found and first is None:
        first = found
        print(f"{text}: two sensors in order, {found[0].s.code} then {found[2].s.code}, "
              f"{found[4]:.1f} m/s (true {speed:g})")
print(f"{count} lines, {refused} refused by the alarm software's reader")
sys.exit(1 if refused or first is None else 0)
