"""Small FDSN helper: plain HTTP with timeouts, threads and a disk cache."""
import io, os, time, warnings
import requests
warnings.filterwarnings("ignore")
from obspy import read, UTCDateTime as T, Stream, read_inventory
D = "./data/seismic/"
BASE = {"IRIS": "https://service.iris.edu/fdsnws/", "RS": "https://data.raspberryshake.org/fdsnws/", "GFZ": "https://geofon.gfz.de/fdsnws/"}
S = requests.Session()
S.headers["User-Agent"] = "obspy-fdsn-client"
S.mount("https://", requests.adapters.HTTPAdapter(pool_maxsize=16))


def centre(net):
    return "RS" if net == "AM" else "IRIS"


def get(net, sta, loc, cha, t0, t1, c=None, timeout=45, tries=3):
    """returns (raw bytes or None, status text)"""
    p = dict(net=net, sta=sta, loc=loc or "--", cha=cha, start=T(t0).isoformat()[:19], end=T(t1).isoformat()[:19], nodata="204")
    msg = ""
    for k in range(tries):
        try:
            r = S.get(BASE[c or centre(net)] + "dataselect/1/query", params=p, timeout=timeout)
            if r.status_code == 200 and len(r.content) >= 128:
                return r.content, "ok"
            if r.status_code in (204, 404) or r.status_code == 200:
                return None, "nodata"
            msg = f"HTTP {r.status_code} {r.text[:60]!r}"
            if r.status_code in (401, 403):
                return None, msg
        except Exception as e:
            msg = type(e).__name__
        time.sleep(1.5 * (k + 1))
    return None, msg


def stream(*a, **k):
    b, m = get(*a, **k)
    return (read(io.BytesIO(b)) if b else Stream()), m


def resp(net, sta, cha, t="2026-08-26T00:00:00", c=None):
    """cached inventory for one station/channel pattern"""
    fn = f"{D}resp/{net}.{sta}.{cha.replace('?', 'x')}.xml"
    os.makedirs(D + "resp", exist_ok=True)
    if not os.path.exists(fn):
        for k in range(4):
            try:
                r = S.get(BASE[c or centre(net)] + "station/1/query", timeout=45,
                          params=dict(net=net, sta=sta, cha=cha, level="response", start=t[:19], end=t[:10] + "T23:59:59"))
                if r.status_code == 200:
                    open(fn, "wb").write(r.content)
                    break
                if r.status_code == 204:
                    return None
            except Exception:
                pass
            time.sleep(2 * (k + 1))
        else:
            return None
    return read_inventory(fn)
