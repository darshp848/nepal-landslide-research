"""Part B draw: published collapses in High Mountain Asia 2000-2026 and three like slopes each. Fixed program, no picture opened.
Usage: b1_draw.py ROOT cases.csv nepalpast2_events.csv zhong.xlsx"""
import sys, os, json, time, math, requests, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib as L
from a1_draw import terrain
from pyproj import Transformer
from rasterio.transform import from_origin
from concurrent.futures import ThreadPoolExecutor
SEED = 20261225; ROOT = sys.argv[1]; START = '1988-01-01'
geod = lambda lo0, la0, lo, la: 111.195 * np.hypot((np.asarray(lo) - lo0) * np.cos(np.radians(la0)), np.asarray(la) - la0)

# ---- cases: every listed event 2000-2026 not set off by an earthquake; one per slope (2 km), the EARLIEST listed event of 2000 or later is the case,
# so that repeats on the list are never used to pick a slope's date. Date = first day of the listed month (earliest possible).
Z = 'Zhong 2024 list, doi 10.5281/zenodo.14209995'
C = [  # name, ID in the list, earliest event date
 ('Ronti, Chamoli', 1, '2021-02-07'), ('Seti, Annapurna IV', 3, '2012-05-05'), ('Sakkyong', 4, '2015-11-01'), ('Mo Chu', 5, '2015-11-01'), ('Upper Kameng', 7, '2020-08-01'),
 ('Shangchayu, Yazong', 12, '2018-07-01'), ('Tianmo gully', 13, '2007-09-01'), ('Azha glacier', 16, '2014-09-01'), ('Xiachayu', 17, '2020-08-01'), ('Dege', 18, '2016-11-01'),
 ('Hailuogou', 19, '2016-01-01'), ('Yulong', 20, '2004-03-01'), ('Aru', 21, '2016-07-17'), ('Gayari', 24, '2012-04-01'), ('Hunza Nagar', 27, '2009-04-01'), ('Siachen', 28, '2010-09-01'),
 ('Upper Naltar', 29, '2021-07-01'), ('North Terong', 31, '2000-04-01'), ('Shuraki Kapali', 32, '2003-09-01'), ('Degilmoni Poyon', 34, '2019-08-01'), ('Shikorchi', 35, '2001-03-01'),
 ('Shaklysu', 36, '2006-08-01'), ('Amney Machen', 42, '2004-01-01'), ('Sedongpu', 43, '2014-11-01'), ('Zhamunong, Yigong', 44, '2000-04-01'), ('Peilong gully', 45, '2015-08-01'),
 ('Bomi', 46, '2017-05-01'), ('Miyar glacier', 48, '2009-10-01'), ('Dzhuku', 49, '2022-07-01')]
x = pd.read_excel(sys.argv[4]); x.columns = x.iloc[0]; x = x.iloc[1:61].copy()
x = x.rename(columns={'Longitude': 'lon', 'Latitude': 'lat', 'Area': 'src', 'Source volume (10^6 m^3)': 'vol', 'Trigger': 'trig', 'Reference': 'ref'})
rows = []
for nm, i, d in C:
    k = x[x['ID'] == i]
    k = k.iloc[2] if i == 43 else k.iloc[1 if i == 35 else 0]     # Sedongpu 2014 and Shikorchi 2001 stand on their own rows
    rows.append(dict(name=nm, lon=float(k.lon), lat=float(k.lat), date=d, source_area_km2=float(k.src) if pd.notna(k.src) else np.nan, volume_1e6m3=k.vol, source=Z, ref=str(k.ref)))
n = pd.read_csv(sys.argv[3])
for nm, key, d in [('Saldim Peak', 'Saldim', '2017-04-20'), ('Nupchu', 'Nupchu', '2022-08-16'), ('Langtang Lirung', 'Langtang Lirung', '2026-08-26'), ('Chamar', 'Chamar', '2026-10-10')]:
    k = n[n.place.str.startswith(key)].iloc[0]
    rows.append(dict(name=nm, lon=k.lon, lat=k.lat, date=d, source_area_km2=np.nan, volume_1e6m3={'Langtang Lirung': '100~120', 'Chamar': '15~30', 'Saldim Peak': '0.3'}.get(nm, ''), source='nepalpast2_events.csv', ref=k.source))
c = pd.DataFrame(rows)
D = np.array([[geod(a.lon, a.lat, b.lon, b.lat) for b in c.itertuples()] for a in c.itertuples()]); np.fill_diagonal(D, 99); assert D.min() > 4, 'one case per slope'
def top(v):
    try: return float(str(v).split('~')[-1])
    except ValueError: return np.nan
c['volume_top'] = c.volume_1e6m3.map(top)
c['large'] = (c.source_area_km2 >= .25) | (c.volume_top >= 10)
c['nepal'] = c.name.isin(['Seti, Annapurna IV', 'Saldim Peak', 'Nupchu', 'Langtang Lirung', 'Chamar'])
c['cut'] = [str((pd.Timestamp(d) - pd.Timedelta(days=365)).date()) for d in c.date]
# every known collapse of any age or cause, kept 3 km away from like slopes
allc = pd.read_csv(sys.argv[2]); allc = allc[allc.region == 'HMA']
known = np.r_[x[['lon', 'lat']].dropna().astype(float).values, n[['lon', 'lat']].values, allc[['lon', 'lat']].values, c[['lon', 'lat']].values]

SD = dict(slope=8., elev=400., ice=.2, relief=250.)
def rock(lo, la):
    for k in range(5):
        try:
            d = requests.get('https://macrostrat.org/api/v2/geologic_units/map', params=dict(lat=round(la, 4), lng=round(lo, 4)), timeout=40).json()['success']['data']
            return d[-1]['lith'] if d else ''
        except Exception: time.sleep(2 * (k + 1))
    return ''
def nscenes(lo, la, cut): return len(L.search(lo, la, START, cut, 60))

def one(i):
    k = c.loc[i]; e = L.utm(k.lon, k.lat); T = Transformer.from_crs(4326, e, always_xy=True); back = Transformer.from_crs(e, 4326, always_xy=True)
    x0, y0 = T.transform(k.lon, k.lat); N = 2734; tr = from_origin(x0 - N * 15, y0 + N * 15, 30, 30)        # 41 km each way
    F = terrain(e, tr, N, N, ['13', '14', '15']); m = N // 2
    me = {v: float(F[v][m, m]) for v in SD}; me['asp'] = float(F['aspect'][m, m]); me['dice'] = float(F['dice'][m, m])
    gy, gx = np.mgrid[70:N - 70:4, 70:N - 70:4]; gy, gx = gy.ravel(), gx.ravel()
    X, Y = tr.c + gx * 30 + 15, tr.f - gy * 30 - 15; d0 = np.hypot(X - x0, Y - y0) / 1000
    ok = (d0 > 5) & (d0 <= 40) & np.isfinite(F['elev'][gy, gx])
    kx, ky = T.transform(known[:, 0], known[:, 1])
    for a, b in zip(kx, ky):
        if np.hypot(a - x0, b - y0) < 5e4: ok &= np.hypot(X - a, Y - b) > 3000
    gy, gx, X, Y, d0 = gy[ok], gx[ok], X[ok], Y[ok], d0[ok]
    da = np.abs((F['aspect'][gy, gx] - me['asp'] + np.pi) % (2 * np.pi) - np.pi) / np.radians(45)
    s = da ** 2
    for v in SD: s = s + ((F[v][gy, gx] - me[v]) / SD[v]) ** 2
    s = np.sqrt(s); cand = []
    for q in np.argsort(s):
        if all(np.hypot(X[q] - X[r], Y[q] - Y[r]) > 4200 for r in cand): cand.append(q)
        if len(cand) == 15: break
    lo, la = back.transform(X[cand], Y[cand]); r0 = rock(k.lon, k.lat); n0 = nscenes(k.lon, k.lat, k.cut)
    rr = [rock(a, b) for a, b in zip(lo, la)]; nn = [nscenes(a, b, k.cut) for a, b in zip(lo, la)]
    tot = np.array([s[q] + (0 if g == r0 else 1.) + abs(np.log((w + 1) / (n0 + 1))) / .2 for q, g, w in zip(cand, rr, nn)])
    o = [dict(set=i, role='case', name=k['name'], lon=k.lon, lat=k.lat, cut=k.cut, rock=r0, scenes=n0, km_from_case=0., mismatch=0., asp_deg=np.degrees(me['asp']) % 360, **{v: me[v] for v in SD})]
    for j in np.argsort(tot)[:3]:
        q = cand[j]; o.append(dict(set=i, role='like', name=f"like slope of {k['name']}", lon=lo[j], lat=la[j], cut=k.cut, rock=rr[j], scenes=nn[j], km_from_case=d0[q], mismatch=tot[j], asp_deg=np.degrees(F['aspect'][gy[q], gx[q]]) % 360, **{v: float(F[v][gy[q], gx[q]]) for v in SD}))
    print(k['name'], flush=True); return o

if __name__ == '__main__':
    with ThreadPoolExecutor(3) as ex: r = pd.DataFrame(sum(ex.map(one, c.index), []))
    # like slopes of different cases must not overlap
    rng = np.random.default_rng(SEED); r = r.sample(frac=1, random_state=SEED).reset_index(drop=True)
    r.insert(0, 'code', [f'H{v}' for v in rng.choice(np.arange(1000, 10000), len(r), replace=False)])
    P = r[['lon', 'lat']].values; far = [min(geod(a[0], a[1], b[0], b[1]) for j, b in enumerate(P) if j != i) for i, a in enumerate(P)]; print('closest pair of slopes, km', round(min(far), 1))
    c.to_csv(ROOT + '/tables/partB_cases.csv', index_label='set'); r.to_csv(ROOT + '/key/partB_key.csv', index=False)
    print(len(c), 'cases;', (r.role == 'like').sum(), 'like slopes'); print(r.groupby('role')[list(SD) + ['scenes', 'mismatch', 'km_from_case']].agg(['mean', 'std']).round(2).T.to_string())
    g = r.groupby('set'); print('same rock class as the case:', round(np.mean([(u[u.role == 'like'].rock == u[u.role == 'case'].rock.iloc[0]).mean() for _, u in g]), 2))
