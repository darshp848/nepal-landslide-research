"""riverside: fetch one station-day of vertical ground shaking and turn it into 1-second numbers.
Sources: EarthScope's open AWS copy (no account), GEOFON, SED, INGV, GeoNet, SCEDC. EarthScope's own servers are blocked in rs_net.
Per second: L = log10 loudness 1-5 Hz, H = log10 loudness 5-15 Hz (raw counts; only ratios to the usual level are used),
S = sharpness of onset (loudest half second against the ten seconds before it). NaN = could not be measured (gap, frozen sensor, edge)."""
import io, os, sys, time, hashlib, json, warnings
import numpy as np
from scipy.signal import butter, sosfilt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rs_net as net
warnings.filterwarnings('ignore')
CACHE = os.environ['CS_WORKDIR'] + '/.cache/rv/'
BK = 'https://earthscope-geophysical-data.s3.us-east-2.amazonaws.com'
FD = {'SED': 'https://eida.ethz.ch', 'INGV': 'https://webservices.ingv.it', 'GEOFON': 'https://geofon.gfz.de',
      'GEONET': 'https://service.geonet.org.nz', 'SCEDC': 'https://service.scedc.caltech.edu'}
class Refused(Exception): pass
def fetch(dc, n, s, c, day):
    """raw bytes of one UTC day; None when the centre has no file for it"""
    y = int(day[:4]); j = int((np.datetime64(day) - np.datetime64(day[:4] + '-01-01')).astype(int)) + 1
    for k in range(4):
        try:
            if dc == 'AWS': r = net.get(f'{BK}/miniseed/{n}/{y}/{j:03d}/{s}.{n}.{y}.{j:03d}', timeout=120)
            else: r = net.get(FD[dc] + '/fdsnws/dataselect/1/query', timeout=150, params=dict(net=n, sta=s, cha=c, start=day + 'T00:00:00', end=str(np.datetime64(day) + 1) + 'T00:00:00'))
            if r.status_code == 200: return r.content if len(r.content) > 512 else None
            if r.status_code in (204, 404) or (dc == 'AWS' and r.status_code == 403): return None
            if r.status_code in (401, 403, 429): raise Refused(f'{dc} {r.status_code}')
        except (Refused, RuntimeError): raise
        except Exception: pass
        time.sleep(3 * (k + 1))
    raise IOError(f'{dc} {n}.{s} {day}')
def bp(x, lo, hi, sr): return sosfilt(butter(4, [lo, min(hi, .45 * sr)], 'band', fs=sr, output='sos'), x)
def lrms(y, sr, m): return np.log10(np.maximum(np.sqrt((y[:m * sr].reshape(m, sr) ** 2).mean(1)), 1e-6))
def sharp(y, sr, m):
    c = np.concatenate([[0.], np.cumsum(y.astype(np.float64) ** 2)]); s, l = sr // 2, 10 * sr; n = len(y); r = np.zeros(n)
    i = np.arange(l + s, n + 1); r[l + s - 1:] = ((c[i] - c[i - s]) / s) / ((c[i - s] - c[i - s - l]) / l + 1e-9)
    return np.sqrt(np.maximum(r[:m * sr].reshape(m, sr).max(1), 0))
def features(raw, day, pref):
    from obspy import read
    for c in pref:
        try: st = [t for t in read(io.BytesIO(raw), format='MSEED', sourcename=f'*{c}') if t.stats.channel == c and t.stats.npts > 50 and t.stats.sampling_rate >= 39]
        except Exception: continue
        if st: break
    else: return None
    by = {}
    for t in st: by.setdefault((t.stats.location, round(t.stats.sampling_rate)), []).append(t)
    cov = {k: sum(t.stats.npts / k[1] for t in by[k]) for k in by}; best = max(cov.values()); order = ['', '00', '10']
    key = min([k for k in cov if cov[k] >= .5 * best], key=lambda k: (order.index(k[0]) if k[0] in order else 9, k[0], -k[1])); st = by[key]; sr = key[1]; m = 86400   # some stations also file a low-passed copy under L0
    x = np.zeros(m * sr, np.float32); ok = np.zeros(m * sr, bool); t0 = np.datetime64(day).astype('datetime64[s]').astype(int)
    for t in st:
        i = int(round((t.stats.starttime.timestamp - t0) * sr)); d = t.data.astype(np.float64); d = (d - np.median(d[::max(1, len(d) // 20000)])).astype(np.float32)
        a, b = max(i, 0), min(i + len(d), m * sr)
        if b > a: x[a:b] = d[a - i:b - i]; ok[a:b] = True
    sec = x.reshape(m, sr); good = ok.reshape(m, sr).mean(1) >= .99; frozen = sec.max(1) == sec.min(1); good &= ~frozen
    top = np.abs(x).max(); clip = (np.abs(sec) >= .98 * top).sum(1) >= 5 if top > 0 else np.zeros(m, bool)
    bad = ~good; w = bad.copy(); w[:12] = True
    for k in range(1, 13): w[k:] |= bad[:-k]
    w[:-1] |= bad[1:]
    o = dict(L=lrms(bp(x, 1, 5, sr), sr, m), H=lrms(bp(x, 5, 15, sr), sr, m), S=sharp(bp(x, 1, 10, sr), sr, m))
    for k in o: o[k] = o[k].astype(np.float32); o[k][w] = np.nan
    return dict(o, cha=c, sr=sr, loc=key[0], healthy=float((~w).mean()), clip=np.flatnonzero(clip).astype(np.int32))
def day(dc, n, s, d, pref):
    """cached features of a day, or None (no record at the centre)"""
    p = f'{CACHE}{n}.{s}/'; os.makedirs(p, exist_ok=True); f = p + d + '.npz'
    if os.path.exists(f):
        z = np.load(f); return None if 'none' in z else {k: z[k] for k in z}
    raw = fetch(dc, n, s, ','.join(pref), d); o = features(raw, d, pref) if raw else None
    if o is None: np.savez(f, none=1); return None
    o['sha'] = hashlib.sha256(raw).hexdigest()[:16]; np.savez_compressed(f, **o); return o
def span(dc, n, s, days, pref):
    """consecutive days glued together; a missing day is all NaN, never quiet"""
    out = {k: [] for k in 'LHS'}; info = []
    for d in days:
        o = day(dc, n, s, d, pref)
        for k in 'LHS': out[k].append(o[k] if o is not None else np.full(86400, np.nan, np.float32))
        info.append(None if o is None else (f"{o['cha']}/{o['loc']}/{o['sr']}", float(o['healthy']), len(o['clip'])))
    return {k: np.concatenate(v) for k, v in out.items()}, info
