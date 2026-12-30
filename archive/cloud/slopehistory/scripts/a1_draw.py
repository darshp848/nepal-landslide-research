"""Part A draw: 40 Chugach events, 40 matched empty intervals, 6 teaching examples from Saint Elias.
No picture is opened here; only cloud flags are counted. Writes key/partA_key.csv (the answers)."""
import sys, os, zipfile, glob, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib as L
from concurrent.futures import ThreadPoolExecutor
from pyproj import Transformer
from rasterio.transform import from_origin
from rasterio.features import rasterize
from scipy.ndimage import distance_transform_edt, uniform_filter, maximum_filter, minimum_filter
from scipy.spatial import cKDTree
import shapefile, shapely.geometry as sg
SEED = 20261224; rng = np.random.default_rng(SEED)
OUT = sys.argv[1]; os.makedirs(OUT + '/key', exist_ok=True)

def ice_polys(regions, bbox):
    """outlines of RGI 6.2 whose box touches bbox (lon0, lat0, lon1, lat1)"""
    import io
    Z = zipfile.ZipFile(L.WORK + '/rgi62.zip'); out = []
    for rg in regions:
        if not os.path.exists(f'{L.WORK}/rgi/{rg}.dbf'):
            z = zipfile.ZipFile(io.BytesIO(Z.read([x for x in Z.namelist() if os.path.basename(x).startswith(rg + '_rgi62')][0])))
            for ext in ('shp', 'shx', 'dbf'):
                open(f'{L.WORK}/rgi/{rg}.{ext}', 'wb').write(z.read([x for x in z.namelist() if x.endswith('.' + ext)][0]))
        for s in shapefile.Reader(f'{L.WORK}/rgi/{rg}.shp').iterShapes(bbox=bbox): out.append(sg.shape(s.__geo_interface__))
    return out

def terrain(e, tr, w, h, regions):
    from pyproj import Transformer
    from shapely.ops import transform
    back = Transformer.from_crs(e, 4326, always_xy=True)
    xs = [tr.c, tr.c + w * 30, tr.c, tr.c + w * 30]; ys = [tr.f, tr.f, tr.f - h * 30, tr.f - h * 30]
    lo, la = back.transform(xs, ys); bb = (min(lo), min(la), max(lo), max(la))
    z = L.dem(e, tr, w, h)
    s, a = L.slope_aspect(z)
    f = Transformer.from_crs(4326, e, always_xy=True).transform
    P = [transform(f, g) for g in ice_polys(regions, bb)]
    ice = rasterize([(p, 1) for p in P], (h, w), transform=tr, fill=0, dtype='u1') if P else np.zeros((h, w), 'u1')
    return dict(elev=uniform_filter(z, 3), slope=uniform_filter(s, 3), aspect=a, relief=maximum_filter(z, 67) - minimum_filter(z, 67),
                ice=uniform_filter(ice.astype('f4'), 33), dice=distance_transform_edt(ice == 0) * 30. if P else np.full((h, w), 1e5))

def counts(lon, lat, first, last, by=3, ay=2):
    """clear scenes before and after the interval, inside the display span"""
    d0 = f'{int(first[:4]) - by}{first[4:]}'.replace('02-29', '02-28'); d1 = f'{int(last[:4]) + ay}{last[4:]}'.replace('02-29', '02-28')
    sc = [s for s in L.search(lon, lat, d0, d1, 70) if s['date'] <= first or s['date'] >= last]
    with ThreadPoolExecutor(24) as ex: c = list(ex.map(lambda s: L.clear_frac(s, lon, lat), sc))
    b = sum(q >= .6 for s, q in zip(sc, c) if s['date'] <= first); a = sum(q >= .6 for s, q in zip(sc, c) if s['date'] >= last)
    return b, a

if __name__ == '__main__':
    allc = pd.read_csv(sys.argv[2])
    c = allc[allc.region == 'CHU'].reset_index(drop=True)
    e = 32606; T = Transformer.from_crs(4326, e, always_xy=True); c['X'], c['Y'] = T.transform(c.lon.values, c.lat.values)
    x0, x1, y0, y1 = c.X.min() - 12000, c.X.max() + 12000, c.Y.min() - 12000, c.Y.max() + 12000
    tr = from_origin(x0, y1, 30, 30); w, h = int((x1 - x0) / 30), int((y1 - y0) / 30)
    F = terrain(e, tr, w, h, ['01']); print('terrain', w, h, 'ice share', F['ice'].mean())
    V = ['slope', 'elev', 'ice', 'relief']
    ci = ((y1 - c.Y) // 30).astype(int).values, ((c.X - x0) // 30).astype(int).values
    for v in V + ['dice']: c[v + '_m'] = F[v][ci]
    # draw of events: shuffled, one per place (1 km)
    pick = []
    for i in rng.permutation(len(c)):
        if all(np.hypot(c.X[i] - c.X[j], c.Y[i] - c.Y[j]) > 1000 for j in pick): pick.append(i)
        if len(pick) == 40: break
    # pool of places: 90 m grid cells inside the surveyed ground (within 8 km of any listed event)
    gy, gx = np.mgrid[1:h:3, 1:w:3]; gy, gx = gy.ravel(), gx.ravel(); X, Y = x0 + gx * 30 + 15, y1 - gy * 30 - 15
    d, _ = cKDTree(c[['X', 'Y']]).query(np.c_[X, Y]); m = (d < 8000) & (F['slope'][gy, gx] >= 15) & (F['dice'][gy, gx] <= 1000)
    gy, gx, X, Y = gy[m], gx[m], X[m], Y[m]; pool = np.c_[[F[v][gy, gx] for v in V]].T; sd = c[[v + '_m' for v in V]].std().values
    fd, ld = c['first'].map(L.days).values, c['last'].map(L.days).values
    used, rows = [], []
    back = Transformer.from_crs(e, 4326, always_xy=True)
    for i in pick:
        k = c.loc[i]; f, l = fd[i], ld[i]
        near = (ld > f - 3 * 366) & (fd < l + 2 * 366)          # events that could show in the same pictures
        ok = np.ones(len(X), bool)
        for j in np.where(near)[0]: ok &= np.hypot(X - c.X[j], Y - c.Y[j]) > 3500
        for u in used: ok &= np.hypot(X - u[0], Y - u[1]) > 2500
        ok &= np.hypot(X - k.X, Y - k.Y) > 5000
        dist = np.sqrt((((pool - k[[v + '_m' for v in V]].values.astype(float)) / sd) ** 2).sum(1)); dist[~ok] = 1e9
        cand = []
        for q in np.argsort(dist):                               # five best places, at least 2 km apart
            if all(np.hypot(X[q] - X[r], Y[q] - Y[r]) > 2000 for r in cand): cand.append(q)
            if len(cand) == 5: break
        b0, a0 = counts(k.lon, k.lat, k['first'], k['last'])
        best = None
        for q in cand:
            lo, la = back.transform(X[q], Y[q]); b, a = counts(lo, la, k['first'], k['last'])
            sc = abs(np.log((b + 1) / (b0 + 1))) + abs(np.log((a + 1) / (a0 + 1))) + .5 * dist[q]
            if best is None or sc < best[0]: best = (sc, q, lo, la, b, a)
        _, q, lo, la, b, a = best; used.append((X[q], Y[q]))
        rows.append(dict(kind='event', pair=k.id, lon=k.lon, lat=k.lat, first=k['first'], last=k['last'], area_km2=k.area_km2, nb=b0, na=a0, **{v: k[v + '_m'] for v in V}))
        rows.append(dict(kind='empty', pair=k.id, lon=lo, lat=la, first=k['first'], last=k['last'], area_km2=np.nan, nb=b, na=a, **{v: F[v][gy[q], gx[q]] for v in V}))
        print(len(used), 'pairs', flush=True)
    r = pd.DataFrame(rows).sample(frac=1, random_state=SEED).reset_index(drop=True)
    r.insert(0, 'code', [f'A{n:03d}' for n in rng.choice(np.arange(100, 1000), len(r), replace=False)])
    r.to_csv(OUT + '/key/partA_key.csv', index=False)
    # teaching examples, Saint Elias only
    s = allc[(allc.region == 'STE') & (allc.year >= 1990)].reset_index(drop=True); s['gap'] = s['last'].map(L.days) - s['first'].map(L.days)
    ev = pd.concat([s[(s.area_km2 >= .5) & (s.gap <= 40)].sample(2, random_state=SEED), s[s.area_km2.between(.15, .5) & (s.gap <= 40)].sample(2, random_state=SEED)])
    ex = [dict(kind='event', lon=k.lon, lat=k.lat, first=k['first'], last=k['last'], area_km2=k.area_km2) for _, k in ev.iterrows()]
    Ts = Transformer.from_crs(4326, 32607, always_xy=True); s['X'], s['Y'] = Ts.transform(s.lon.values, s.lat.values)
    for _, k in s.sample(frac=1, random_state=SEED + 1).iterrows():
        yr = int(k['first'][:4]) + 6
        if yr > 2017: continue
        f, l = f'{yr}-06-25', f'{yr}-07-20'
        X_, Y_ = Ts.transform(k.lon, k.lat); nr = np.hypot(s.X - X_, s.Y - Y_) < 3500
        if ((s['last'][nr].map(L.days) > L.days(f) - 1100) & (s['first'][nr].map(L.days) < L.days(l) + 740)).any(): continue
        ex.append(dict(kind='empty', lon=k.lon, lat=k.lat, first=f, last=l, area_km2=np.nan))
        if len(ex) == 6: break
    ex = pd.DataFrame(ex); ex.insert(0, 'code', [f'EX{n+1}' for n in range(len(ex))]); ex.to_csv(OUT + '/key/examples_key.csv', index=False)
    n = r.groupby('kind')[V + ['nb', 'na']].agg(['mean', 'std']).round(2); print(n.T.to_string()); print('large', (r.area_km2 >= .5).sum())
