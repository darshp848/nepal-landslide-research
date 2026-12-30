"""valleyhead: fetch one station-day, turn it into 1-second loudness and onset-sharpness series.
Open data only: EarthScope's sponsored AWS bucket (no account), and European/other FDSN centres."""
import io, os, re, time, json, threading, sys
import numpy as np, requests
from scipy.signal import butter, sosfilt
import warnings; warnings.filterwarnings('ignore')
BK = "https://earthscope-geophysical-data.s3.us-east-2.amazonaws.com"
FD = {'SED': 'https://eida.ethz.ch', 'INGV': 'https://webservices.ingv.it', 'EPOSFR': 'https://ws.resif.fr',
      'GEOFON': 'https://geofon.gfz.de', 'LMU': 'https://erde.geophysik.uni-muenchen.de', 'ORFEUS': 'https://www.orfeus-eu.org',
      'KOERI': 'https://eida-service.koeri.boun.edu.tr', 'GEONET': 'https://service.geonet.org.nz'}
W = os.environ.get('VH_CACHE', '/root/claude-science-work/claude-042486f3/.cache') + '/feat/'
os.makedirs(W, exist_ok=True)
PREF = ['BHZ', 'EHZ', 'SHZ', 'HHZ', 'HNZ', 'ENZ', 'BNZ', 'DHZ', 'DPZ', 'HGZ']
_t = threading.local()
def ses():
    if not hasattr(_t, 's'): _t.s = requests.Session()
    return _t.s
_META = {}
def meta(net, sta):
    """channel epochs with sensitivity, from station metadata"""
    f = f'{W}meta_{net}.{sta}.json'
    if (net, sta) in _META: return _META[net, sta]
    if os.path.exists(f): m = json.load(open(f))
    else:
        m = None
        for base in FD.values():      # EarthScope's own servers are never asked (their daily limit was reached); only the open AWS copy is used
            try: r = ses().get(base + '/fdsnws/station/1/query', params=dict(net=net, sta=sta, cha='?HZ,?NZ,?PZ,?GZ', level='channel', format='text'), timeout=60)
            except Exception: continue
            if r.status_code == 200 and '|' in r.text:
                m = []
                for l in r.text.split('\n')[1:]:
                    p = l.split('|')
                    if len(p) >= 17 and p[0] == net:
                        try: m.append(dict(cha=p[3], loc=p[2], lat=float(p[4]), lon=float(p[5]), elev=float(p[6]), sensor=p[10], scale=float(p[11] or 0), unit=p[13], sr=float(p[14]), start=p[15], end=p[16] or '2599'))
                        except ValueError: pass
                if m: break
        json.dump(m or [], open(f, 'w')); m = m or []
    _META[net, sta] = m
    return m
def scale(net, sta, cha, day):
    m = [x for x in meta(net, sta) if x['cha'] == cha and x['start'][:10] <= day <= x['end'][:10]] or [x for x in meta(net, sta) if x['cha'] == cha]
    return (m[-1]['scale'] or np.nan, 's**2' in m[-1]['unit'].lower() or 's/s' in m[-1]['unit'].lower() or m[-1]['cha'][1] in 'NG') if m else (np.nan, cha[1] in 'NG')
def fetch(dc, net, sta, day, want=None, full=True):
    """raw bytes of one UTC day, or None (no file) / raises after repeated failure"""
    y, j = int(day[:4]), int((np.datetime64(day, 'D') - np.datetime64(day[:4] + '-01-01', 'D')).astype(int)) + 1
    for k in range(4):
        try:
            if dc == 'IRISDMC':
                r = ses().get(f'{BK}/miniseed/{net}/{y}/{j:03d}/{sta}.{net}.{y}.{j:03d}', timeout=120)
                if r.status_code in (403, 404): return None
            else:
                e = str(np.datetime64(day, 'D') + 1); u = FD[dc] + '/fdsnws/dataselect/1/query'
                if want and not full:      # only the four half-hours needed for the usual-noise level
                    r = ses().post(u, data=''.join(f'{net} {sta} * {want} {day}T{h:02d}:00:00 {day}T{h:02d}:30:00\n' for h in (1, 7, 13, 19)), timeout=90)
                else:
                    for c in ([want] if want else ['BHZ', 'EHZ', 'HHZ', 'SHZ', 'HGZ']):
                        r = ses().get(u, params=dict(net=net, sta=sta, cha=c, start=day, end=e), timeout=90)
                        if r.status_code == 200: break
                if r.status_code in (204, 404, 403, 401): return None
                if r.status_code == 429: raise SystemExit('quota: stop')
            if r.status_code == 200: return r.content if len(r.content) > 512 else None
        except requests.RequestException: pass
        time.sleep(2 * (k + 1))
    raise IOError(f'{net}.{sta} {day}')
def load(raw, day, want=None):
    """best vertical channel as float32 array on a regular grid + mask; returns (cha, sr, x, ok)"""
    from obspy import read
    st = None
    for c in ([want] if want else PREF):
        try: s = read(io.BytesIO(raw), format='MSEED', sourcename=f'*{c}')
        except Exception: continue
        s = [t for t in s if t.stats.channel == c and t.stats.sampling_rate >= 20 and t.stats.npts > 10]
        if s: st = s; break
    if not st: return None
    by = {}
    for t in st: by.setdefault((t.stats.location, round(t.stats.sampling_rate)), []).append(t)
    key = max(by, key=lambda k: sum(t.stats.npts / k[1] for t in by[k])); st = by[key]; sr = key[1]
    n = 86400 * sr; x = np.zeros(n, np.float32); ok = np.zeros(n, bool)
    t0 = np.datetime64(day, 'D').astype('datetime64[us]').astype(np.int64) / 1e6
    for t in st:
        i = int(round((t.stats.starttime.timestamp - t0) * sr)); d = t.data.astype(np.float32); d = d - np.median(d[::max(1, len(d) // 20000)])
        a, b = max(i, 0), min(i + len(d), n)
        if b > a: x[a:b] = d[a - i:b - i]; ok[a:b] = True
    return c, sr, x, ok
def bp(x, lo, hi, sr): return sosfilt(butter(4, [lo, min(hi, .45 * sr)], 'band', fs=sr, output='sos').astype(np.float64), x)
def rms1(y, sr, n=None):
    m = len(y) // sr; return np.sqrt(np.mean((y[:m * sr].reshape(m, sr)) ** 2, axis=1))
def sharp(y, sr):
    """per second: largest jump of 0.5-s power over the 10 s before it"""
    c = np.concatenate([[0.], np.cumsum(y.astype(np.float64) ** 2)]); s, l = sr // 2, 10 * sr; n = len(y)
    r = np.zeros(n, np.float32); i = np.arange(l + s, n + 1)
    r[l + s - 1:] = ((c[i] - c[i - s]) / s) / ((c[i - s] - c[i - s - l]) / l + 1e-12)
    m = n // sr; return np.sqrt(r[:m * sr].reshape(m, sr).max(axis=1))
def features(cha, sr, x, ok, sc, acc):
    x = x / (sc if sc == sc and sc else 1.)
    a = bp(x, 1, 5, sr); w = bp(x, 1, 10, sr); c = bp(x, 5, 15, sr) if sr >= 40 else None
    if acc:   # strong-motion channel: integrate to velocity
        f = lambda y: None if y is None else sosfilt(butter(2, .5, 'high', fs=sr, output='sos'), np.cumsum(y) / sr)
        a, w, c = f(a), f(w), f(c)
    m = len(x) // sr; g = ok[:m * sr].reshape(m, sr).mean(1)
    lg = lambda y: np.log10(np.maximum(rms1(y, sr), 1e-13)).astype(np.float32)
    A = lg(a); C = lg(c) if c is not None else np.full(m, np.nan, np.float32); S = sharp(w, sr).astype(np.float32)
    bad = g < .99; bad = bad | np.concatenate([[False] * 2, bad[:-2]]) | np.concatenate([bad[1:], [False]])
    for q in (A, C, S): q[bad] = np.nan
    return A, C, S
def day(dc, net, sta, d, want=None, full=True):
    """features of a day, cached. full=False keeps only four half-hour medians (for the usual-noise level)"""
    k = f'{W}{net}.{sta}/'; os.makedirs(k, exist_ok=True)
    f = f"{k}{d}{'' if full else '_n'}{'.' + want if want else ''}.npz"
    if os.path.exists(f):
        z = np.load(f); return None if 'none' in z else {q: z[q] for q in z}
    raw = fetch(dc, net, sta, d, want, full); r = load(raw, d, want) if raw else None
    if r is None: np.savez(f, none=1); return None
    cha, sr, x, ok = r; sc, acc = scale(net, sta, cha, d)
    if full:
        A, C, S = features(cha, sr, x, ok, sc, acc)
        o = dict(A=A, C=C, S=S.astype(np.float16), cha=cha, sr=sr, cover=ok.mean(), sc=sc)
    else:
        aa, cc = [], []; seg = 1800 * sr
        for h in (1, 7, 13, 19):
            i = h * 3600 * sr
            if ok[i:i + seg].mean() < .5: continue
            A, C, _ = features(cha, sr, x[i:i + seg], ok[i:i + seg], sc, acc); aa.append(np.nanmedian(A[20:])); cc.append(np.nanmedian(C[20:]))
        o = dict(nA=np.array(aa), nC=np.array(cc), cha=cha, sr=sr, cover=ok.mean(), sc=sc)
    np.savez(f, **o); return o
def noise(dc, net, sta, d, cha, back=(4, 12, 20, 28)):
    """usual loudness: median over half-hours sampled on 4 of the days in the window before day d"""
    v, w = [], []
    for b in back:
        e = str(np.datetime64(d, 'D') - b); o = day(dc, net, sta, e, want=cha, full=False)
        if o is not None and len(o['nA']): v += list(o['nA']); w += list(o['nC'])
    if len(v) < 6: return None
    return float(np.median(v)), float(np.nanmedian(w)) if np.isfinite(w).any() else np.nan, len(v)
