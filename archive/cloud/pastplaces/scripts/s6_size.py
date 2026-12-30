# Part C: heat before rockfalls of different size. Method frozen in METHOD_C.md first.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import warnings; warnings.filterwarnings('ignore')
import numpy as np, pandas as pd, urllib.request, time, json, re, io
from concurrent.futures import ThreadPoolExecutor
R = './work/packet/raw/'; P = './work/packet/grids/power/'; os.makedirs(P, exist_ok=True)
BINS = [0, 1e3, 1e5, 1e6, np.inf]; LAB = ['under 1,000 m3', '1,000 to 100,000', '100,000 to 1 million', 'above 1 million']

def lists():
    k = [i for i, l in enumerate(open(R+'par.tab')) if l.startswith('*/')][0]; d = pd.read_csv(R+'par.tab', sep='\t', skiprows=k+1)
    c = list(d.columns); lo, hi = pd.to_numeric(d[c[12]], errors='coerce'), pd.to_numeric(d[c[13]], errors='coerce')
    d = pd.DataFrame(dict(src='Italian Alps', name=d[c[0]], day=pd.to_datetime(d[c[7]], errors='coerce'), end=d[c[8]], tp=d[c[2]], lat=d[c[9]].astype(float), lon=d[c[10]].astype(float), typ=d[c[11]], vol=np.where(hi.notna() & lo.gt(0), np.sqrt(lo*hi), lo)))
    d = d[d.typ.isin(['rockfall', 'blockfall']) & (d.tp == 1) & d.day.notna()]
    y = pd.read_excel(R+'yos.xlsx', sheet_name='Master', header=6); n = lambda s: pd.to_numeric(y[s], errors='coerce')
    y = pd.DataFrame(dict(src='Yosemite', name=y['ID 2011'].astype(str), day=pd.to_datetime(dict(year=n('Year'), month=n('Month'), day=n('Day')), errors='coerce'), lat=37.74, lon=-119.58, typ=y['Type of slope movement'].astype(str), trig=y['Triggering condition(s)'].astype(str), vol=n('Median/best estimate volume')))
    y = y[y.typ.isin(['RF', 'RS']) & y.day.notna() & (y.day >= '1984-01-01') & ~y.trig.str.contains('EQ') & y.vol.notna()]
    g = pd.read_csv('./work/packet/catalogue.csv'); g = g[(g.outcome == 'catastrophic_failure') & g.failure_date.astype(str).str.fullmatch(r'\d{4}-\d\d-\d\d')]
    t = (g.name+' '+g.process_type.fillna('')+' '+g.notes.fillna('').str[:0]).str.lower()
    g = g[~t.str.contains('mine|pit|volcan|krakatau|langtang|tsangbu|bingham')]
    g = pd.DataFrame(dict(src='Large collapses', name=g.name, day=pd.to_datetime(g.failure_date), lat=g.lat, lon=g.lon, typ=g.process_type, vol=g.volume_m3)); g = g[(g.day >= '1984-01-01') & (g.lat.abs() >= 20)]
    a = pd.concat([d, y, g], ignore_index=True)[['src', 'name', 'day', 'lat', 'lon', 'typ', 'vol']]
    a['cls'] = pd.cut(a.vol, BINS, labels=LAB, right=False).astype(object).where(a.vol.notna(), 'volume unknown')
    keep = []
    for _, q in a.sort_values('day').groupby(['src', 'cls']):
        kept = []
        for i, e in q.iterrows():
            if not any(abs((e.day-f.day).days) <= 3 and np.hypot((e.lat-f.lat)*111, (e.lon-f.lon)*111*np.cos(np.radians(e.lat))) <= 50 for f in kept): kept.append(e); keep.append(i)
    return a.loc[sorted(keep)].reset_index(drop=True)

def power(la, lo):
    la, lo = round(la*2)/2, round(lo/.625)*.625; f = P+f'{la}_{lo}.csv'
    for k in range(6):
        try:
            if not os.path.exists(f):
                b = urllib.request.urlopen(f'https://power.larc.nasa.gov/api/temporal/daily/point?parameters=T2M&community=AG&longitude={lo}&latitude={la}&start=19810101&end=20261130&format=CSV', timeout=120).read(); open(f, 'wb').write(b)
            t = open(f).read(); d = pd.read_csv(io.StringIO(t[t.index('YEAR'):])); s = d.T2M.where(d.T2M > -900); s.index = pd.to_datetime(d.YEAR.astype(str)+d.DOY.astype(str).str.zfill(3), format='%Y%j'); return s
        except Exception as e:
            if os.path.exists(f): os.remove(f)
            err = e; time.sleep(5*(k+1))
    raise err

def u(s, day, w, detrend=True):
    x, yr = [], []
    for y in range(day.year-10, day.year+11):
        for sh in (-7, 0, 7):
            if y == day.year and sh: continue
            try: e = day.replace(year=y)
            except ValueError: e = day.replace(year=y, day=28)
            v = s.reindex(pd.date_range(e+pd.Timedelta(days=sh-w), e+pd.Timedelta(days=sh-1)))
            if v.notna().mean() > .9: x.append(v.mean()); yr.append(y)
    x, yr = np.array(x), np.array(yr); me = yr == day.year
    if me.sum() != 1 or (~me).sum() < 15: return np.nan
    if detrend: b = np.polyfit(yr[~me], x[~me], 1); x = x-np.polyval(b, yr)
    return ((x[~me] < x[me][0]).sum()+.5*(x[~me] == x[me][0]).sum())/(~me).sum()

def run(a):
    key = [(round(p*2)/2, round(q/.625)*.625) for p, q in zip(a.lat, a.lon)]
    with ThreadPoolExecutor(4) as ex: S = dict(zip(set(key), ex.map(lambda k: power(*k), list(set(key)))))
    for w in (7, 30, 90):
        a[f'u{w}'] = [u(S[k], d, w) for k, d in zip(key, a.day)]; a[f'u{w}_trend_left_in'] = [u(S[k], d, w, False) for k, d in zip(key, a.day)]
    return a

def summary(a, seed=5):
    rng = np.random.default_rng(seed); o = []
    for (s, c), q in a.groupby(['src', 'cls']):
        for w in (7, 30, 90):
            for suf in ('', '_trend_left_in'):
                v = q[[f'u{w}{suf}']].assign(y=q.day.dt.year).dropna(); x = v.iloc[:, 0].values; ys = v.y.unique(); g = {y: x[v.y.values == y] for y in ys}
                bs = [np.concatenate([g[y] for y in rng.choice(ys, len(ys))]).mean() for _ in range(5000)] if len(ys) > 2 else [np.nan]
                o.append(dict(list=s, size=c, days=w, trend='left in' if suf else 'removed', n=len(x), years=len(ys), mean_u=x.mean() if len(x) else np.nan, lo=np.percentile(bs, 2.5), hi=np.percentile(bs, 97.5), share_u90=(x >= .9).mean() if len(x) else np.nan))
    f = []
    for nm, m in (('mountains (Italian Alps + large collapses)', a.src != 'Yosemite'), ('Italian Alps only', a.src == 'Italian Alps'), ('Yosemite', a.src == 'Yosemite')):
        for w in (7, 30, 90):
            q = a[m & a.vol.gt(0) & a[f'u{w}'].notna()]; r = pd.Series(np.log(q.vol.values)).rank().values; v = q[f'u{w}'].rank().values; c = np.corrcoef(r, v)[0, 1]
            f.append(dict(events=nm, days=w, n=len(q), rank_corr=c, p=(1+sum(abs(np.corrcoef(rng.permutation(r), v)[0, 1]) >= abs(c) for _ in range(5000)))/5001))
    return pd.DataFrame(o), pd.DataFrame(f)
