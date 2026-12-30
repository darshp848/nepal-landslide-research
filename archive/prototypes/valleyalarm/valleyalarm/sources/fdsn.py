"""Ask an FDSN data centre again and again for what is new. Simple, but often minutes late: for tests, not for alarms."""
import time

from ..engine import Packet


def poll(network, client=None, base="EARTHSCOPE", interval_s=30.0, back_s=600.0, clock=time.time, sleep=time.sleep, until=float("inf")):
    from obspy import UTCDateTime
    if client is None:
        from obspy.clients.fdsn import Client
        client = Client(base, user_agent="valleyalarm-research")
    have = {s.code: clock() - back_s for s in network.stations}
    while clock() < until:
        for s in network.stations:
            try:
                st = client.get_waveforms(*s.code.split("."), UTCDateTime(have[s.code]), UTCDateTime(clock()))
            except Exception:           # no data yet, or the server is busy: ask again next time
                continue
            for t in sorted(st, key=lambda q: q.stats.starttime):
                a, fs = t.stats.starttime.timestamp, t.stats.sampling_rate
                i = max(0, int(round((have[s.code] - a) * fs)))
                if i < t.stats.npts:
                    have[s.code] = a + t.stats.npts / fs
                    yield Packet(s.code, a + i / fs, fs, t.data[i:] / s.scale, clock())
        yield None
        sleep(interval_s)
