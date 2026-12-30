import numpy as np

from valleyalarm.config import load_network, load_places, load_rule
from valleyalarm.engine import Engine, Packet, ValleyRow
from valleyalarm.simulate import scenario
from valleyalarm.simulate import sources as S

T0 = 1_800_000_000.0        # start of every simulated trace
FS = 20.0
NET8 = load_network("hypothetical8")
RULE = load_rule()
SITE = (28.29, 85.53)
QUIET = {s.code: (40.0, 20.0) for s in NET8.stations}
CALM = dict(glitches_per_day=0, bursts_per_day=0, weather=0)


def slide(v=100e6, seed=1, t=2400.0, **kw):
    s = S.landslide(v, np.random.default_rng(seed))
    s.ml_hf = 2.2
    d = dict(lat=SITE[0], lon=SITE[1])
    d.update(kw)
    return scenario.Event(t, s, **d)


def packets(tr, fs=FS, size_s=5.0, latency=5.0, drop=(), clock=None, gaps=()):
    """All packets of all stations in order of arrival."""
    n = int(size_s * fs)
    out = []
    for code, x in tr.items():
        if code in drop:
            continue
        off = (clock or {}).get(code, 0.0)
        for i in range(0, len(x), n):
            t = i / fs
            if any(c == code and a <= t < b for c, a, b in gaps):
                continue
            seg = x[i:i + n]
            out.append(Packet(code, T0 + t + off, fs, seg, T0 + t + len(seg) / fs + latency))
    return sorted(out, key=lambda p: (p.t_avail, p.code))


def valley_rows(vx, latency=5.0):
    out = []
    for code, x in vx.items():
        for i, v in enumerate(x):
            if np.isfinite(v):
                out.append(ValleyRow(code, T0 + i, float(v), T0 + i + latency))
    return sorted(out, key=lambda r: (r.t_avail, r.code))


def play(items, rule=RULE, net=NET8, until=None, **kw):
    e = Engine(net, rule, simulated=True, **kw)
    for p in items:
        if until is not None and p.t_avail > T0 + until:
            break
        e.feed(p)
    return e


def actions(e):
    return [(r["action"], round(r["now"] - T0)) for r in e.recorder.rows if r["action"] not in ("START", "WATCH", "DROP", "HEALTH", "NOTE", "REFUSED")]


def levels(e, name="LEVEL1"):
    return [r for r in e.recorder.rows if r["action"] == name]
