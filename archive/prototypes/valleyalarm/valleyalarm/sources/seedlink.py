"""Continuous feed from a SeedLink server, through ObsPy. The usual way to get data within seconds."""
import queue
import threading
import time

from ..engine import Packet


def to_packet(trace, stations, clock=time.time):
    """ObsPy trace in counts -> Packet in m/s, or None if the station is not ours."""
    s = stations.get(trace.id)
    return None if s is None else Packet(s.code, trace.stats.starttime.timestamp, trace.stats.sampling_rate, trace.data / s.scale, clock())


def listen(network, server, clock=time.time, quiet_s=2.0):
    """server: host:port. Yields packets as they come, None after quiet_s seconds without one."""
    from obspy.clients.seedlink.easyseedlink import create_client
    stations, q = {s.code: s for s in network.stations}, queue.Queue()

    def got(trace):
        p = to_packet(trace, stations, clock)
        if p is not None:
            q.put(p)

    client = create_client(server, on_data=got)
    for code in stations:
        n, s, loc, c = code.split(".")
        client.select_stream(n, s, loc + c)
    thread = threading.Thread(target=client.run, daemon=True)
    thread.start()
    while thread.is_alive() or not q.empty():
        try:
            yield q.get(timeout=quiet_s)
        except queue.Empty:
            yield None
