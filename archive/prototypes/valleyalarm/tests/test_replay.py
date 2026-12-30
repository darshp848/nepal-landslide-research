"""Replay of an archive must equal a live run, and the fast path must equal the slow one."""
import json

import numpy as np
import pytest
from helpers import CALM, FS, NET8, QUIET, RULE, SITE, T0, packets, play, slide

from valleyalarm.replay import archive_packets, fast_run, features_from_arrays, read_valley_file, replay
from valleyalarm.sensor_message import encode, make
from valleyalarm.simulate import scenario
from valleyalarm.simulate import sources as S

obspy = pytest.importorskip("obspy")
LAT = 5.0


def tr(events, n=3600, seed=0):
    return scenario.traces(NET8, n, FS, events, np.random.default_rng(seed), levels=QUIET, **CALM)


def decisions(e):
    return [r for r in ({k: v for k, v in r.items() if k not in ("seq", "hash", "prev", "cap_file")} for r in e.recorder.rows) if r["action"] not in ("HEALTH", "START")]


def write_archive(root, x, sds=True):
    for code, d in x.items():
        n, s, loc, c = code.split(".")
        t = obspy.Trace((d * 1e9).astype("i4"), header=dict(network=n, station=s, location=loc, channel=c, sampling_rate=FS, starttime=obspy.UTCDateTime(T0)))
        if sds:
            p = root / str(t.stats.starttime.year) / n / s / f"{c}.D"
            p.mkdir(parents=True)
            t.write(str(p / f"{code}.D.{t.stats.starttime.year}.{t.stats.starttime.julday:03d}"), format="MSEED")
        else:
            t.write(str(root / f"{code}.mseed"), format="MSEED")


@pytest.fixture(scope="module")
def world():
    return tr([slide()])


@pytest.fixture(scope="module")
def net_counts():
    import copy
    n = copy.deepcopy(NET8)
    for s in n.stations:
        s.scale = 1e9
    return n


@pytest.mark.parametrize("sds", [True, False])
def test_replay_of_an_archive_gives_the_live_decisions(tmp_path, world, net_counts, sds):
    write_archive(tmp_path / "a", world, sds) if (tmp_path / "a").mkdir() is None else None
    whole = {k: np.round(v * 1e9) / 1e9 for k, v in world.items()}
    live = play(packets(whole, latency=LAT), net=NET8)
    e = replay(tmp_path / "a", net_counts, RULE, T0, T0 + 3600, packet_s=5.0, latency_s=LAT)
    assert [r["action"] for r in decisions(e)] == [r["action"] for r in decisions(live)]
    a, b = ([r for r in decisions(q) if r["action"] == "LEVEL1"][0] for q in (e, live))
    assert a["now"] == b["now"] and a["position"] == b["position"]


def test_replay_stopped_early_knows_nothing_more(tmp_path, world, net_counts):
    write_archive(tmp_path, world)
    a = replay(tmp_path, net_counts, RULE, T0, T0 + 3600)
    b = replay(tmp_path, net_counts, RULE, T0, T0 + 2470)
    n = len(b.recorder.rows)
    assert a.recorder.rows[:n] == b.recorder.rows


def test_packets_come_in_order_of_arrival_and_never_before_their_data(tmp_path, world, net_counts):
    write_archive(tmp_path, world)
    last = 0
    for p in archive_packets(tmp_path, net_counts, T0, T0 + 600, 5.0, LAT):
        assert p.t_avail >= last
        assert p.t_avail >= p.t0 + len(p.data) / p.fs + LAT - 1e-6
        last = p.t_avail


@pytest.mark.parametrize("ev", ["slide", "quake", "two", "none"])
def test_fast_path_equals_packet_by_packet(ev):
    e = dict(slide=[slide()], quake=[scenario.Event(2400.0, S.earthquake(5.2, 10.0, np.random.default_rng(3)), *SITE)],
             two=[slide(), slide(seed=7, t=3000.0, lat=28.53, lon=84.94)], none=[])[ev]
    x = tr(e, 4200)
    slow = play(packets(x, latency=LAT))
    slow.advance(T0 + 4200)
    fast = fast_run(NET8, RULE, features_from_arrays(x, FS, T0, RULE, packet_s=5.0, latency_s=LAT), T0, T0 + 4200)
    assert decisions(fast) == decisions(slow)


def test_valley_file_with_receive_times(tmp_path):
    f = tmp_path / "v.jsonl"
    rows = [dict(received=T0 + 10, msg=json.loads(encode(make("VT1", 1, T0 + 5, "OK", 1.0)))), dict(received=T0 + 3, msg=json.loads(encode(make("VT1", 0, T0, "OK", 1.0))))]
    f.write_text("\n".join(map(json.dumps, rows)))
    out = read_valley_file(f)
    assert [round(t - T0) for t, _ in out] == [3, 10] and isinstance(out[0][1], bytes)
