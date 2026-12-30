"""recheck, item 1: my own glue between open archives and the UNCHANGED valleyalarm software (written without calling any na_*.py).
Differences on purpose: gain = published instrument sensitivity (netalarm: response evaluated at 1 Hz); own downloader, own live-time count.
Needs PKT (unpacked packet) and RC (cache folder) in the environment."""
import os, sys, io, json, time, math, hashlib, warnings, threading, concurrent.futures as cf
import numpy as np, pandas as pd, requests, obspy
from obspy import UTCDateTime as U
warnings.filterwarnings("ignore"); sys.dont_write_bytecode = True
PKT = os.environ.get("PKT", "./work/pkt"); RC = os.environ.get("RC", "./work/cache"); os.makedirs(RC, exist_ok=True)
sys.path.insert(0, PKT + "/valleyalarm")
from valleyalarm.config import Network, Station, load_rule, rule_for
from valleyalarm.features import StationFeatures
from valleyalarm.replay import fast_run, set_arrival
RULE = load_rule(); assert RULE.sha256.startswith("95ac1e84c1ac9755")
DC = {"EARTHSCOPE": "https://service.earthscope.org", "GEOFON": "https://geofon.gfz.de", "ORFEUS": "https://www.orfeus-eu.org", "ETH": "https://eida.ethz.ch",
      "INGV": "https://webservices.ingv.it", "RESIF": "https://ws.resif.fr", "BGR": "https://eida.bgr.de", "LMU": "https://erde.geophysik.uni-muenchen.de",
      "NOA": "https://eida.gein.noa.gr", "KOERI": "https://eida.koeri.boun.edu.tr", "UIB": "https://eida.geo.uib.no", "ICGC": "https://ws.icgc.cat",
      "GEONET": "https://service.geonet.org.nz", "IPGP": "https://ws.ipgp.fr"}
TL = threading.local()
def http(url, params=None, data=None, timeout=240, tries=4):
    """bytes; b'' = the server says no data; None = the server failed"""
    if not hasattr(TL, "s"): TL.s = requests.Session(); TL.s.headers["User-Agent"] = "recheck research, polite"
    for i in range(tries):
        try:
            r = TL.s.post(url, data=data, timeout=timeout) if data else TL.s.get(url, params=params, timeout=timeout)
            if r.status_code == 200: return r.content
            if r.status_code in (204, 400, 401, 403, 404, 413): return b""
        except Exception: pass
        time.sleep(2 * 2 ** i)
    return None
def km(a, b, c, d):
    a, b, c, d = map(math.radians, (a, b, c, d))
    return 6371.0 * 2 * math.asin(math.sqrt(math.sin((c - a) / 2) ** 2 + math.cos(a) * math.cos(c) * math.sin((d - b) / 2) ** 2))
def code(s): return f"{s['net']}.{s['sta']}.{s['loc']}.{s['cha']}"
def gain(s, t):
    """(broadband?, counts per m/s) from the published response valid at time t"""
    fn = f"{RC}/gain/{code(s)}_{s['dc']}_{U(t).strftime('%Y%m%d')}.json"; os.makedirs(RC + "/gain", exist_ok=True)
    if os.path.exists(fn): return json.load(open(fn))
    b = http(DC[s["dc"]] + "/fdsnws/station/1/query", dict(network=s["net"], station=s["sta"], location=s["loc"] or "--", channel=s["cha"], starttime=str(U(t) - 60)[:19], endtime=str(U(t) + 60)[:19], level="response"))
    if b is None: return None
    out = [False, 0.0]
    if b:
        try:
            r = obspy.read_inventory(io.BytesIO(b))[0][0][0].response; q = float(r.instrument_sensitivity.value)
            try: a = np.abs(r.get_evalresp_response_for_frequencies([0.02, 1.0], output="VEL")); ratio = a[0] / a[1]
            except Exception:
                p = r.get_paz(); g = lambda f: abs(np.prod([2j*np.pi*f - z for z in p.zeros]) / np.prod([2j*np.pi*f - z for z in p.poles])); ratio = g(.02) / g(1.)
            out = [bool(q > 0 and ratio >= 0.7), q]
        except Exception: pass
    json.dump(out, open(fn, "w")); return out
def fetch(stations, a, b):
    """dict code -> Stream (empty = no data) or None (server failure). One POST per data centre."""
    out = {}
    for dc in {s["dc"] for s in stations}:
        S = [s for s in stations if s["dc"] == dc]
        body = "\n".join(f"{s['net']} {s['sta']} {s['loc'] or '--'} {s['cha']} {str(U(a))[:23]} {str(U(b))[:23]}" for s in S)
        d = http(DC[dc] + "/fdsnws/dataselect/1/query", data=body.encode())
        try: st = obspy.read(io.BytesIO(d)) if d else obspy.Stream()
        except Exception: st = obspy.Stream()
        for s in S: out[code(s)] = None if d is None else st.select(network=s["net"], station=s["sta"], location=s["loc"], channel=s["cha"])
    return out
def features(st, scale):
    f = None
    for tr in sorted(st, key=lambda q: q.stats.starttime):
        if tr.stats.sampling_rate < 20 or tr.stats.npts < 2: continue
        if f is None: f = StationFeatures(tr.stats.sampling_rate, RULE.features)
        if abs(tr.stats.sampling_rate - f.fs) > 1e-3: continue
        f.push(tr.stats.starttime.timestamp, np.asarray(tr.data, float) / scale)
    if f is None or len(f) <= 900: return None
    set_arrival(f, 5.0, 5.0); return f
def ok_at(f, t):
    i = int(t - f.t0); return bool(0 <= i < len(f) and f.col("ok")[i])
def run(name, centre, stations, F, t0, t1):
    net = Network(str(name), True, tuple(centre), 200, [Station(code(s), s["lat"], s["lon"], 1.0) for s in stations])
    rows = fast_run(net, rule_for(net, RULE), {code(s): F[code(s)] for s in stations}, t0, t1, simulated=False).recorder.rows
    gone = {r["incident"] for r in rows if r["action"] == "CANCEL"}
    return [dict(now=float(r["now"]), t0=float(r["t0"]), withdrawn=r["incident"] in gone, lat=r["position"]["lat"], lon=r["position"]["lon"], r90=r["position"]["r90_km"], index=r["position"]["index"], logF=r["position"]["log_force"], n_lp=r["position"]["n_lp"], n_hf=r["position"]["n_hf"]) for r in rows if r["action"] == "LEVEL1"]
def live_seconds(F, t0, t1, n=3):
    c = np.zeros(int(t1 - t0), np.int16)
    for f in F.values():
        i = int(f.t0 - t0); o = f.col("ok"); a, b = max(0, i), min(len(c), i + len(o))
        if b > a: c[a:b] += o[a - i:b - i]
    return int((c >= n).sum())
