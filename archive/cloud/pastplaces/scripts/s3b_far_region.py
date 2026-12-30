# Step 3b: a far-away check region, High Mountain Asia, from the catalogue of Zhong and others (2024).
# It is a list of reported collapses, not a complete survey, so it does not enter the pass marks.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import warnings; warnings.filterwarnings('ignore')
import numpy as np, pandas as pd, geopandas as gpd, glob, os, re, sys, urllib.request, rasterio, shapely, pickle
from rasterio.windows import from_bounds
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import s1_grids as g1, s3_cases_controls as s3
R, E, G = s3.R, s3.E, s3.G
WIDE = (66.0, 25.0, 105.0, 46.5); RATE = 0.02; NT = 120

def zhong():
    h = pd.read_excel(R+'zen/Paper2_Rock_ice_avalanches_in_HMA_Landslides.xlsx', header=1)
    h = h[pd.to_numeric(h.iloc[:, 0], errors='coerce').notna()].reset_index(drop=True)
    def yr(s):   # first dated event since 1980 at that place
        y = [int(x) for x in re.findall(r'(19\d\d|20\d\d)', str(s)) if int(x) >= 1980]; return min(y) if y else np.nan
    h['year'] = h.Date.map(yr); h['typ'] = h['Initial hazard types'].str.lower()
    h = h[h.year.notna() & h.typ.str.contains('rock')]
    return pd.DataFrame(dict(id=['ZH%02d_%d' % (int(a), i) for i, a in zip(h.index, h.iloc[:, 0])], lon=h.Longitude.astype(float), lat=h.Latitude.astype(float), year=h.year.astype(int), typ=h.typ)).reset_index(drop=True)

def dem(la, lo):
    n = f'Copernicus_DSM_COG_10_N{la:02d}_00_E{lo:03d}_00_DEM'; p = E+f'dem/{n}.tif'
    if not os.path.exists(p):
        try: urllib.request.urlretrieve(f'https://copernicus-dem-30m.s3.amazonaws.com/{n}/{n}.tif', p+'.part'); os.rename(p+'.part', p)
        except Exception as e: print('no tile', n, e)

def clim():
    p = G+'chelsa_WIDE.npz'
    if os.path.exists(p): return
    def one(a):
        v, m = a
        for k in range(6):
            try:
                with rasterio.open(f'/vsicurl/https://os.zhdk.cloud.switch.ch/chelsav2/GLOBAL/climatologies/1981-2010/{v}/CHELSA_{v}_{m:02d}_1981-2010_V.2.1.tif') as d:
                    w = from_bounds(*WIDE, d.transform).round_offsets().round_lengths(); x = d.read(1, window=w).astype('float32')*d.scales[0]+d.offsets[0]
                    return f'{v}{m}', x-273.15 if v == 'tas' and x.mean() > 150 else x, d.window_transform(w)
            except Exception as e: err = e
        raise err
    with ThreadPoolExecutor(6) as ex: o = list(ex.map(one, [(v, m) for v in ('tas', 'pr') for m in range(1, 13)]))
    np.savez(p, t=np.array(list(o[0][2])[:6]), **{a: b for a, b, _ in o})

CL = {}
def sub(box):   # only the piece of the climate normals around one box
    if not CL: CL.update(np.load(G+'chelsa_WIDE.npz'))
    t = CL['t']; c0 = int((box[0]-t[2])/t[0])-3; r0 = int((box[3]-t[5])/t[4])-3; n = int((box[2]-box[0])/t[0])+7; m = int((box[3]-box[1])/-t[4])+7
    o = {k: v[r0:r0+m, c0:c0+n] for k, v in CL.items() if k != 't'}; o['t'] = np.array([t[0], t[1], t[2]+c0*t[0], t[3], t[4], t[5]+r0*t[4]]); return o

def job(a):
    name, box, pts = a; p = G+f'far/{name}.pkl'
    if os.path.exists(p): return
    try:
        g1.BOX[name] = box; g1.CRS[name] = f'+proj=laea +lat_0={(box[1]+box[3])/2:.4f} +lon_0={(box[0]+box[2])/2:.4f} +datum=WGS84 +units=m'; g1.RGI[name] = ['13', '14', '15']
        gr = g1.run(name, save=False); F = s3.Feat(name, gr, sub(box), None, False); F.mu, F.sd = 0., 1.
        if pts is None:
            lonlat = F.tr; D = (F.g['slope'] >= s3.STEEP) & np.isfinite(F.g['slope250']) & (F.g['dist_ice'] <= s3.NEAR_ICE)
            r, c = np.where(D); lon, lat = F.tr.transform(F.T.c+90*(c+.5), F.T.f-90*(r+.5))   # stay inside the 1 degree tile, box has a margin
            k = (np.floor(lon) == round(box[0]+.05)) & (np.floor(lat) == round(box[1]+.05)); r, c = r[k], c[k]
            rng = np.random.default_rng(abs(hash(name)) % 2**32 if False else int(re.sub(r'\D', '', name))); i = rng.random(len(r)) < RATE
            o = F(r[i], c[i], 2010) if i.sum() else None; pickle.dump((len(r), o), open(p, 'wb'))
        else:
            x, y = s3.Transformer.from_crs(4326, F.crs, always_xy=True).transform([pts[1]], [pts[2]]); r, c = s3.rc(F.T, x, y)
            f = F(r, c, pts[3]); m = F(r, c, 2010); f.insert(0, 'id', pts[0]); pickle.dump(f.join(m[s3.CLIM+s3.SHAKE].add_suffix('_map')), open(p, 'wb'))
    except Exception as e: print(name, 'FAILED', repr(e)[:200], flush=True)

def tiles():
    gl = pd.concat([gpd.read_file(glob.glob(E+f'rgi/{r}_*/*.shp')[0], ignore_geometry=True) for r in ('13', '14', '15')])
    a = gl.assign(la=np.floor(gl.CenLat).astype(int), lo=np.floor(gl.CenLon).astype(int)).groupby(['la', 'lo']).Area.sum()
    a = a[(a >= 5)]; a = a[[(WIDE[1]+1 < x[0] < WIDE[3]-2) and (WIDE[0]+1 < x[1] < WIDE[2]-2) for x in a.index]]
    i = np.sort(np.random.default_rng(s3.SEED).choice(len(a), min(NT, len(a)), replace=False)); return a, [a.index[k] for k in i]

if __name__ == '__main__':
    os.makedirs(G+'far', exist_ok=True); z = zhong(); print(len(z), 'dated rock or rock-ice collapses since 1980')
    a, ts = tiles(); print(len(a), 'one-degree tiles with 5 km2 of ice or more;', len(ts), 'drawn at random; ice share', a.loc[ts].sum()/a.sum())
    J = [(f'T{la}{lo:03d}', (lo-.05, la-.05, lo+1.05, la+1.05), None) for la, lo in ts]+[(f'C{i:02d}', (x.lon-.08, x.lat-.06, x.lon+.08, x.lat+.06), (x.id, x.lon, x.lat, x.year)) for i, x in enumerate(z.itertuples())]
    need = {(la, lo) for _, b, _ in J for la in range(int(np.floor(b[1])), int(np.floor(b[3]))+1) for lo in range(int(np.floor(b[0])), int(np.floor(b[2]))+1)}
    with ThreadPoolExecutor(10) as ex: list(ex.map(lambda t: dem(*t), sorted(need)))
    clim(); print('downloads ready', len(need), flush=True)
    with ProcessPoolExecutor(2) as ex: list(ex.map(job, J, chunksize=2))
    print('done', len(os.listdir(G+'far')), 'of', len(J))
