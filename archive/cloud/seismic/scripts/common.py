"""Shared helpers: FDSN requests over HTTP with timeouts, retries and a disk cache."""
import io, os, time, warnings, threading, hashlib
import numpy as np, requests
warnings.filterwarnings("ignore")
from obspy import read, UTCDateTime as T, Stream, read_inventory
from obspy.geodetics import gps2dist_azimuth
CACHE = os.path.join(os.environ.get("CS_WORKDIR", "."), ".cache", "seis")
os.makedirs(CACHE, exist_ok=True)
LAT, LON = 28.288, 85.527
OT = T("2026-08-26T02:52:10")
BASE = {"IRIS": "https://service.iris.edu/fdsnws/", "GFZ": "https://geofon.gfz.de/fdsnws/",
        "RS": "https://data.raspberryshake.org/fdsnws/"}
S = requests.Session()
S.mount("https://", requests.adapters.HTTPAdapter(pool_maxsize=12))
_sem = {k: threading.Semaphore(6) for k in BASE}

def raw(net, sta, loc, cha, t0, t1, c="IRIS", timeout=90, tries=4):
    """(bytes or None, status); 'nodata' and errors are kept apart"""
    t0, t1 = T(t0), T(t1)
    key = f"{net}.{sta}.{loc or '--'}.{cha.replace('?','x').replace('*','x')}.{t0.strftime('%Y%m%dT%H%M%S')}.{int(t1-t0)}"
    fn = f"{CACHE}/{net}.{sta}/{key}.mseed"
    if os.path.exists(fn):
        b = open(fn, "rb").read()
        return (b, "ok") if b else (None, "nodata")
    p = dict(net=net, sta=sta, loc=loc or "--", cha=cha, start=t0.isoformat()[:19], end=t1.isoformat()[:19], nodata="204")
    msg = ""
    for k in range(tries):
        try:
            with _sem[c]:
                r = S.get(BASE[c] + "dataselect/1/query", params=p, timeout=timeout)
            if r.status_code == 200 or r.status_code in (204, 404):
                b = r.content if r.status_code == 200 and len(r.content) >= 128 else b""
                os.makedirs(os.path.dirname(fn), exist_ok=True)
                open(fn + ".tmp", "wb").write(b); os.replace(fn + ".tmp", fn)
                return (b, "ok") if b else (None, "nodata")
            msg = f"HTTP {r.status_code}"
            if r.status_code in (401, 403): return None, msg
        except Exception as e:
            msg = type(e).__name__
        time.sleep(2 * (k + 1))
    return None, msg

def stream(*a, **k):
    b, m = raw(*a, **k)
    return (read(io.BytesIO(b)) if b else Stream()), m

def inv(net, sta, c="IRIS"):
    fn = f"{CACHE}/resp_{net}.{sta}.xml"
    if not os.path.exists(fn):
        for k in range(4):
            r = S.get(BASE[c] + "station/1/query", params=dict(net=net, sta=sta, level="response"), timeout=90)
            if r.status_code == 200:
                open(fn, "wb").write(r.content); break
            time.sleep(2 * (k + 1))
        else:
            raise RuntimeError(f"no response {net}.{sta} {r.status_code}")
    return read_inventory(fn)
