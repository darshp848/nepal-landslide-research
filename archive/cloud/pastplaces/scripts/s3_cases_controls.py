# Step 3: cases, random controls, background ground and features. No model is fitted here.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import warnings; warnings.filterwarnings('ignore')
import numpy as np, pandas as pd, geopandas as gpd, json, glob, os, shapely, xarray as xr
from affine import Affine
from pyproj import Transformer
from rasterio.features import rasterize
from scipy import ndimage as ndi
from scipy.stats import norm
R = './work/packet/raw/'; E = './work/packet/ext/'; G = './work/packet/grids/'
OUT = './work/results/pastplaces/frozen/'; os.makedirs(OUT, exist_ok=True)
SEED = 20261224; STEEP = 30.0; NEAR_ICE = 1000.0; N_CTRL = 50; EDGE_T = -2.0; LAPSE = -0.006; SIG = 4.0
REGS = ['STE', 'GLBA', 'CHU']   # the surveys with located sources; HMA (catalogue, not a survey) is built in s3b
TERR = ['slope', 'slope250', 'relief1k', 'tpi1k', 'curv', 'north', 'east', 'elev_z', 'rk_meta', 'rk_plut', 'rk_volc']
SIMPLE = ['slope', 'elev_z']
CLIM = ['pf_height', 'warm30', 'thaw_days', 'rain_thaw', 'dh0010', 'dist_thin', 'dist_ice', 'icefrac']
SHAKE = ['lnpga20']

def loadg(r):
    j = json.load(open(G+r+'.json')); return dict(np.load(G+r+'.npz')), Affine(*j['T']), j['crs']

def rc(T, x, y): return ((T.f-np.asarray(y))/90).astype(int), ((np.asarray(x)-T.c)/90).astype(int)

def cases(reg, crs):
    """Source point = centre of the part of the mapped outline within 300 m of the headscarp point (Alaska).
    (The Asian list of Liu 2021 is left out: its points mark deposits or valley landslides, not sources.)"""
    if reg == 'STE':
        p = gpd.read_file(R+'x_ste/StEliasRockAvalanches/StEliasRockAvalanches/StEliasRockAvalanches.shp')
        h = gpd.read_file(R+'x_ste/StEliasRockAvHS/StEliasRockAvHS/StEliasRockAvHS.shp').set_index('RA').geometry
        d = [pd.to_datetime(s.split('-'), format='mixed', errors='coerce') for s in p.EventDate]
        o = gpd.GeoDataFrame(dict(id=['STE%03d' % i for i in p.RA], first=[x[0] for x in d], last=[x[-1] for x in d],
                                  year=p.ImageYear.astype(int), area_km2=p.Area.astype(float)), geometry=p.geometry.values, crs=p.crs)
        hs = gpd.GeoSeries([h[i] for i in p.RA], crs=p.crs)
    elif reg == 'GLBA':
        p = gpd.read_file(R+'x_zen/GLBA_RAinventory_1984-2020/GLBA_RAinventory_1984-2020.shp').to_crs(32608).reset_index(drop=True)
        gd = sorted(glob.glob(R+'x_glba16/**/*.gdb', recursive=True))[-1]
        gb = gpd.read_file(gd, layer='Rock_avalanche_polygons').to_crs(32608); mm = gpd.read_file(gd, layer='min_max_elevation').to_crs(32608)
        mm = mm[mm.Max_Elevation_m.notna()].set_index('RA_Id').geometry
        pts = gpd.GeoSeries(gpd.points_from_xy(p.Long, p.Lat), crs=4326).to_crs(32608)
        hs = []
        for i in p.index:   # listed coordinates of the 24 older events are in the wrong order; take the USGS original
            if p.Inventory[i].startswith('BK'):
                k = int(np.argmin([a.centroid.distance(p.geometry[i].centroid)+abs(a.area-p.geometry[i].area)/1e3 for a in gb.geometry]))
                hs.append(mm[gb.RA_Id[k]])
            else: hs.append(pts[i])
        hs = gpd.GeoSeries(hs, crs=32608)
        def dt(c):   # two date styles in the published file
            u = pd.to_datetime(c.str.extract(r'(\d\d-\d\d-\d{4})')[0], format='%d-%m-%Y', errors='coerce')
            return u.fillna(pd.to_datetime(c.str.extract(r'(\d{4}-\d\d-\d\d)')[0], errors='coerce'))
        la, fi = dt(p.Visible.astype(str)), dt(p.Not_visibl.astype(str))
        o = gpd.GeoDataFrame(dict(id=['GLB%03d' % int(i) for i in p.OBJECTID], first=fi, last=la, year=la.dt.year, area_km2=p.Area_km2.astype(float)), geometry=p.geometry, crs=32608)
    elif reg == 'CHU':
        p = gpd.read_file(R+'x_chu/RockAvalanches/RockAvalanches/RockAvalanches.shp').reset_index(drop=True)
        hs = gpd.GeoSeries(gpd.points_from_xy(p.Longitude, p.Latitude), crs=4326).to_crs(p.crs)
        o = gpd.GeoDataFrame(dict(id=['CHU%03d' % (i+1) for i in p.index], first=pd.to_datetime(p.Latest_Abs, errors='coerce'), last=pd.to_datetime(p.Earliest_O, errors='coerce'),
                                  year=pd.to_datetime(p.Earliest_O).dt.year, area_km2=p.Affected_A.astype(float)), geometry=p.geometry, crs=p.crs)
    src, note = [], []
    for a, h in zip(o.geometry, hs):
        a = shapely.make_valid(a); n = ''
        if a.distance(h) > 200:   # listed point is not on its own outline
            n = 'listed point %.0f m from outline; nearest outline point used' % a.distance(h); h = shapely.ops.nearest_points(a, h)[0]
        q = a.intersection(h.buffer(300)); src.append(q.centroid if q.area > 0 else h); note.append(n)
    o['note'] = note; s = gpd.GeoSeries(src, crs=o.crs).to_crs(crs); o = o.to_crs(crs); o['sx'] = s.x.values; o['sy'] = s.y.values
    return o

def area(reg, crs, cs):
    if reg == 'STE':   # no outline published: hull of the mapped events, widened to the published 3700 km2
        h = cs.union_all().convex_hull; lo, hi = 0, 20000
        for _ in range(40):
            m = (lo+hi)/2; lo, hi = (m, hi) if h.buffer(m).area < 3700e6 else (lo, m)
        return h.buffer(lo)
    if reg == 'GLBA': return gpd.read_file(sorted(glob.glob(R+'x_glba16/**/*.gdb', recursive=True))[-1], layer='study_area_extent').to_crs(crs).union_all()
    if reg == 'CHU': return gpd.read_file(R+'x_chu/StudyArea/StudyArea/StudyArea.shp').to_crs(crs).union_all()

def berkeley(b):   # calendar-year mean anomalies around a box
    v = xr.open_dataset(E+'be.nc').temperature.sel(latitude=slice(b[1]-1, b[3]+1), longitude=slice(b[0]-1, b[2]+1)).load()
    v['time'] = np.floor(v.time.values).astype(int); return v.groupby('time').mean()

def rocks(reg, crs, T, shape, box):
    f = glob.glob(E+'glim/*.gdb')[0]; lay = gpd.list_layers(f).name[0]
    b = gpd.GeoSeries([shapely.box(*box)], crs=4326).segmentize(.1)
    g = gpd.read_file(f, layer=lay, bbox=b).to_crs(crs)
    cl = g.xx.str.lower().map(dict(mt=2, pa=3, pb=3, pi=3, va=4, vb=4, vi=4, ss=1, sm=1, sc=1, su=1, py=1, ev=1)).fillna(0).astype(int)
    a = rasterize(((x, int(v)) for x, v in zip(g.geometry, cl) if v > 0), out_shape=shape, transform=T, fill=0, dtype='uint8')
    i = ndi.distance_transform_edt(a == 0, return_distances=False, return_indices=True); return a[i[0], i[1]]

class Feat:
    def __init__(s, reg, grids=None, clim=None, be=None, quakes=True):
        import s1_grids
        s.reg = reg; s.g, s.T, s.crs = grids or loadg(reg); s.H, s.W = s.g['elev'].shape
        s.g['rock'] = rocks(reg, s.crs, s.T, (s.H, s.W), s1_grids.BOX[reg])
        s.e1 = s1_grids.fmean(s.g['elev'], 500)   # same scale as the 1 km climate grid
        s.c = clim or dict(np.load(G+f'chelsa_{reg}.npz')); s.ct = Affine(*s.c['t']); s.tr = Transformer.from_crs(s.crs, 4326, always_xy=True)
        s.be = be if be is not None else berkeley(s1_grids.BOX[reg]); s.q = None
        if not quakes: return
        q = pd.read_csv(G+f'quakes_{reg}.csv'); q = q[q.type == 'earthquake']; q['t'] = pd.to_datetime(q.time, utc=True).dt.tz_localize(None)
        x, y = Transformer.from_crs(4326, s.crs, always_xy=True).transform(q.longitude.values, q.latitude.values)
        q['x'], q['y'] = x, y; s.q = q
    def setz(s, steep): e = s.g['elev'][steep]; s.mu, s.sd = float(e.mean()), float(e.std())
    def pga(s, x, y, yr):
        q = s.q[(s.q.t.dt.year >= yr-20) & (s.q.t.dt.year < yr)]; best = np.full(len(x), np.log(1e-4))
        for a, b, m, d in zip(q.x, q.y, q.mag, q.depth.fillna(10)):
            L = 10**(-2.44+0.59*m); r = np.hypot(np.maximum(np.hypot(x-a, y-b)/1000-L/2, 0), max(min(d, 200), 5))
            v = -0.624+m-2.1*np.log(r+np.exp(1.29649+0.25*m)) if m <= 6.5 else -1.274+1.1*m-2.1*np.log(r+np.exp(-0.48451+0.524*m))
            best = np.maximum(best, v)
        return best
    def __call__(s, r, c, yr):
        r = np.asarray(r); c = np.asarray(c); yr = np.broadcast_to(np.asarray(yr), r.shape).astype(int); g = s.g
        o = pd.DataFrame({k: g[k][r, c].astype(float) for k in ('elev', 'slope', 'slope250', 'relief1k', 'tpi1k', 'curv', 'north', 'east', 'dist_ice', 'icefrac', 'dist_thin', 'dh0010')})
        o['elev_z'] = (o.elev-s.mu)/s.sd
        k = g['rock'][r, c]; o['rk_meta'] = (k == 2)*1.; o['rk_plut'] = (k == 3)*1.; o['rk_volc'] = (k == 4)*1.
        x = s.T.c+90*(c+.5); y = s.T.f-90*(r+.5); lon, lat = s.tr.transform(x, y)
        ci = (lon-s.ct.c)/s.ct.a-.5; ri = (lat-s.ct.f)/s.ct.e-.5
        sm = lambda n: ndi.map_coordinates(s.c[n], [ri, ci], order=1, mode='nearest')
        dz = g['elev'][r, c]-s.e1[r, c]; An = np.zeros(len(r)); Tr = np.zeros(len(r))
        for Y in np.unique(yr):   # 30 years before the event year
            w = s.be.sel(time=slice(Y-30, Y-1)); t = w.time.values-w.time.values.mean()
            a = (w.mean('time')-s.be.sel(time=slice(1981, 2010)).mean('time')).values
            b = ((w-w.mean('time'))*xr.DataArray(t, dims='time')).sum('time').values/(t**2).sum()*10
            m = yr == Y; ii = [(lat[m]-float(w.latitude[0])), (lon[m]-float(w.longitude[0]))]
            An[m] = ndi.map_coordinates(np.nan_to_num(a), ii, order=1, mode='nearest'); Tr[m] = ndi.map_coordinates(np.nan_to_num(b), ii, order=1, mode='nearest')
        tm = np.array([sm(f'tas{i}') for i in range(1, 13)])+LAPSE*dz+An; pr = np.array([sm(f'pr{i}') for i in range(1, 13)])
        dd = np.array([31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])[:, None]; pt = norm.cdf(tm/SIG)
        o['maat'] = (tm*dd).sum(0)/365.25; o['pf_height'] = (o.maat-EDGE_T)/LAPSE; o['warm30'] = Tr
        o['thaw_days'] = (pt*dd).sum(0); o['rain_thaw'] = (pr*pt).sum(0)
        o['lnpga20'] = np.nan
        for Y in (np.unique(yr) if s.q is not None else []): m = yr == Y; o.loc[m, 'lnpga20'] = s.pga(x[m], y[m], Y)
        o['x'], o['y'], o['lon'], o['lat'], o['year'] = x, y, lon, lat, yr
        o['block'] = [f'{s.reg}_{int(a//10000)}_{int(b//10000)}' for a, b in zip(x, y)]
        return o

def build():
    rng = np.random.default_rng(SEED); C, K, B, info = [], [], [], {}
    for reg in REGS:
        F = Feat(reg); cs = cases(reg, F.crs); A = area(reg, F.crs, cs)
        inside = rasterize([(A, 1)], out_shape=(F.H, F.W), transform=F.T, fill=0, dtype='uint8') == 1
        steep = inside & (F.g['slope'] >= STEEP) & np.isfinite(F.g['slope250']); dom = steep & (F.g['dist_ice'] <= NEAR_ICE); F.setz(dom)
        r, c = rc(F.T, cs.sx, cs.sy); f = F(r, c, cs.year.values)
        info[reg] = dict(cases=len(cs), area_km2=A.area/1e6, steep_km2=steep.sum()*.0081, watched_ground_km2=dom.sum()*.0081, elev_mean=F.mu, elev_sd=F.sd,
                         cases_slope_ge_30=int((f.slope >= STEEP).sum()), cases_near_ice=int((f.dist_ice <= NEAR_ICE).sum()), cases_in_domain=int(((f.slope >= STEEP) & (f.dist_ice <= NEAR_ICE)).sum()), cases_inside_area=int(inside[r, c].sum()))
        f.insert(0, 'region', reg); f.insert(1, 'id', cs.id.values); f['first'] = cs['first'].astype(str).values; f['last'] = cs['last'].astype(str).values; f['area_km2'] = cs.area_km2.values; f['note'] = cs.note.values
        far = np.ones((F.H, F.W), np.uint8); far[r, c] = 0
        import cv2; dist = cv2.distanceTransform(far, cv2.DIST_L2, 5)*90
        for name, D in (('main', dom), ('allsteep', steep)):
            rr, cc = np.where(D & (dist > 1000)); i = rng.choice(len(rr), N_CTRL*len(cs), replace=False)
            k = F(rr[i], cc[i], np.repeat(cs.year.values, N_CTRL)); k.insert(0, 'region', reg); k.insert(1, 'set', name); k['matched_case'] = np.repeat(cs.id.values, N_CTRL); K.append(k)
            rr, cc = np.where(D); n = min(len(rr), 60000); i = np.sort(rng.choice(len(rr), n, replace=False)); ref = int(np.median(cs.year))
            b = F(rr[i], cc[i], ref); b.insert(0, 'region', reg); b.insert(1, 'set', name); b['cell_km2'] = len(rr)*.0081/n; B.append(b)
        m = F(r, c, int(np.median(cs.year)))   # case cells as they look on the one map made for the median event year
        info[reg]['map_year'] = int(np.median(cs.year)); f = f.join(m[CLIM+SHAKE].add_suffix('_map')); C.append(f); print(reg, info[reg], flush=True)
    C, K, B = pd.concat(C, ignore_index=True), pd.concat(K, ignore_index=True), pd.concat(B, ignore_index=True)
    for d in (C, K, B): d['dh0010'] = d.dh0010.fillna(d.groupby('region').dh0010.transform('median'))
    return C, K, B, info
