"""Live sources, tested with stand-ins. No test here opens a connection."""
import numpy as np
import pytest

obspy = pytest.importorskip("obspy")
from valleyalarm.config import load_network, load_rule, rule_for  # noqa: E402
from valleyalarm.engine import Engine, Packet  # noqa: E402
from valleyalarm.live import run_live  # noqa: E402
from valleyalarm.sources import fdsn, seedlink  # noqa: E402

NET = load_network("nepal_open")
T0 = 1_800_000_000.0


class Clock:
    def __init__(self):
        self.t = T0

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.t += s


class FakeFdsn:
    """Has every sample up to 20 s ago; EVN fails once, as real servers do."""

    def __init__(self, clock):
        self.clock, self.calls = clock, 0

    def get_waveforms(self, net, sta, loc, cha, a, b):
        self.calls += 1
        if sta == "EVN" and self.calls < 4:
            raise OSError("server busy")
        a, b = np.ceil(a.timestamp), min(b.timestamp, self.clock() - 20)
        if b <= a:
            return obspy.Stream()
        n = int((b - a) * 10)
        t = obspy.Trace(np.arange(n) + (a - T0) * 10, dict(network=net, station=sta, location=loc, channel=cha, sampling_rate=10.0, starttime=obspy.UTCDateTime(a)))
        return obspy.Stream([t])


def test_polling_gives_every_sample_once_in_order_and_survives_errors():
    c = Clock()
    got = {}
    for p in fdsn.poll(NET, client=FakeFdsn(c), interval_s=15, clock=c, sleep=c.sleep, until=T0 + 300):
        assert p is None or p.t_avail == c()
        if p is not None:
            got.setdefault(p.code, []).append(p)
    assert set(got) == {"NK.KKN..BHZ", "IO.EVN..BHZ"}
    for code, ps in got.items():
        scale = next(s.scale for s in NET.stations if s.code == code)
        for a, b in zip(ps[:-1], ps[1:]):
            assert b.t0 == pytest.approx(a.t0 + len(a.data) / a.fs)
        x = np.concatenate([p.data for p in ps]) * scale
        np.testing.assert_allclose(np.diff(x), 1.0, atol=1e-6)


def test_seedlink_traces_become_packets_in_metres_per_second():
    c = Clock()
    s = NET.stations[0]
    n, sta, loc, cha = s.code.split(".")
    tr = obspy.Trace(np.full(50, s.scale), dict(network=n, station=sta, location=loc, channel=cha, sampling_rate=50.0, starttime=obspy.UTCDateTime(T0 - 4)))
    p = seedlink.to_packet(tr, {s.code: s}, c)
    assert (p.code, p.t0, p.fs, p.t_avail) == (s.code, T0 - 4, 50.0, T0)
    np.testing.assert_allclose(p.data, 1.0)
    tr.stats.station = "OTHER"
    assert seedlink.to_packet(tr, {s.code: s}, c) is None


def test_live_run_uses_the_same_engine_and_keeps_time_when_no_data_come():
    e = Engine(NET, rule_for(NET, load_rule()), simulated=True)
    c = Clock()

    def source():
        yield Packet("NK.KKN..BHZ", T0 - 5, 50.0, np.zeros(250), c())
        for _ in range(20):
            c.sleep(30)
            yield None              # nothing arrived, only time went on

    run_live(source(), e, clock=c)
    late = [r for r in e.recorder.rows if r["action"] == "HEALTH"][-1]
    assert late["blind"] and "KKN" in late["reason"] and late["now"] > T0 + 60
