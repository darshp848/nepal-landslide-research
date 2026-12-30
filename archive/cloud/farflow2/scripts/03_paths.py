"""Predicted path and path measures for every frozen case. Uses only the source point and heights; never the mapped deposit.
usage: 03_paths.py cases.csv rgi62.zip outdir [only_ids]"""
import sys, os, io, zipfile, gzip, math, json, tempfile, urllib.request, urllib.error, warnings
import numpy as np, pandas as pd, rasterio, shapefile
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_origin
from rasterio.features import rasterize
from rasterio.io import MemoryFile
from pyproj import Transformer
from numba import njit
from scipy import ndimage as ndi
warnings.filterwarnings('ignore')
CASES, RGI, OUT = sys.argv[1:4]
os.makedirs(OUT, exist_ok=True)
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', GDAL_HTTP_MAX_RETRY='4', GDAL_HTTP_RETRY_DELAY='2')
TMP = os.environ.get('FARTMP', tempfile.mkdtemp()); os.makedirs(TMP, exist_ok=True)
RES = 30.0; HALF = 42000.0          # 84 km box round the source

@njit(cache=False)
def fill(z, sea):
    """priority flood with a tiny rise, so that every cell drains to the box edge or the sea"""
    H, W = z.shape; N = H*W
    out = z.copy(); done = np.zeros((H, W), np.uint8)
    hk = np.empty(N+5, np.float64); hi = np.empty(N+5, np.int64); n = 0
    def push(k, i, n):
        c = n
        while c > 0:
            p = (c-1) >> 1
            if hk[p] <= k: break
            hk[c] = hk[p]; hi[c] = hi[p]; c = p
        hk[c] = k; hi[c] = i
        return n+1
    for r in range(H):
        for c in range(W):
            if sea[r, c] or r == 0 or c == 0 or r == H-1 or c == W-1:
                done[r, c] = 1; n = push(out[r, c], r*W+c, n)
    while n > 0:
        k = hk[0]; i = hi[0]; n -= 1
        lk = hk[n]; li = hi[n]; p = 0
        while True:
            q = 2*p+1
            if q >= n: break
            if q+1 < n and hk[q+1] < hk[q]: q += 1
            if hk[q] >= lk: break
            hk[p] = hk[q]; hi[p] = hi[q]; p = q
        hk[p] = lk; hi[p] = li
        r = i//W; c = i % W
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                a = r+dr; b = c+dc
                if a < 0 or b < 0 or a >= H or b >= W or done[a, b]: continue
                done[a, b] = 1
                if out[a, b] <= k: out[a, b] = k+1e-4
                n = push(out[a, b], a*W+b, n)
    return out

@njit(cache=False)
def d8(f, sea):
    H, W = f.shape; to = np.full(H*W, -1, np.int64)
    for r in range(1, H-1):
        for c in range(1, W-1):
            if sea[r, c]: continue
            best = 0.0
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    if dr == 0 and dc == 0: continue
                    s = (f[r, c]-f[r+dr, c+dc])/math.sqrt(dr*dr+dc*dc)
                    if s > best: best = s; to[r*W+c] = (r+dr)*W+c+dc
    return to

@njit(cache=False)
def accum(order, to):
    a = np.ones(len(to), np.float64)
    for i in order:
        if to[i] >= 0: a[to[i]] += a[i]
    return a

def utm(lat, lon): return (32600 if lat >= 0 else 32700)+int((lon+180)//6)+1

def grid(lat, lon):
    epsg = utm(lat, lon); t = Transformer.from_crs(4326, epsg, always_xy=True); x, y = t.transform(lon, lat)
    x0 = round((x-HALF)/RES)*RES; y1 = round((y+HALF)/RES)*RES; n = int(2*HALF/RES)
    return epsg, from_origin(x0, y1, RES, RES), n

def tiles(epsg, T, n):
    b = Transformer.from_crs(epsg, 4326, always_xy=True)
    e = np.linspace(0, n*RES, 9); X = T.c+e; Y = T.f-e
    lo, la = b.transform(*[g.ravel() for g in np.meshgrid(X, Y)])
    return sorted({(math.floor(a), math.floor(o)) for a, o in zip(la, lo)})

def nm(a, o): return f"{'N' if a>=0 else 'S'}{abs(a):02d}", f"{'E' if o>=0 else 'W'}{abs(o):03d}"

def cop(epsg, T, n, dst):
    for a, o in tiles(epsg, T, n):
        A, O = nm(a, o); s = f"Copernicus_DSM_COG_10_{A}_00_{O}_00_DEM"; p = f"{TMP}/{s}.tif"
        if not os.path.exists(p):
            try: b = urllib.request.urlopen(f"https://copernicus-dem-30m.s3.amazonaws.com/{s}/{s}.tif", timeout=180).read()
            except urllib.error.HTTPError as ex:
                if ex.code == 404: continue              # tile that is all sea
                raise
            open(p, 'wb').write(b)
        with rasterio.open(p) as d:
            reproject(rasterio.band(d, 1), dst, dst_transform=T, dst_crs=epsg, resampling=Resampling.bilinear, init_dest_nodata=False, dst_nodata=np.nan)
    return dst

def srtm(epsg, T, n, dst):
    for a, o in tiles(epsg, T, n):
        A, O = nm(a, o); p = f"{TMP}/{A}{O}.npy"
        if not os.path.exists(p):
            try: g = urllib.request.urlopen(f"https://elevation-tiles-prod.s3.amazonaws.com/skadi/{A}/{A}{O}.hgt.gz", timeout=120).read()
            except urllib.error.HTTPError as ex:
                if ex.code in (403, 404): continue
                raise
            z = np.frombuffer(gzip.decompress(g), '>i2').astype('f4'); m = int(math.sqrt(z.size)); np.save(p, z.reshape(m, m))
        z = np.load(p).copy(); m = z.shape[0]; z[z < -500] = np.nan; q = 1/(m-1)
        reproject(z, dst, src_transform=from_origin(o-q/2, a+1+q/2, q, q), src_crs=4326, src_nodata=np.nan, dst_transform=T, dst_crs=epsg, resampling=Resampling.bilinear, init_dest_nodata=False, dst_nodata=np.nan)
    return dst

RG = {}
def rgi(reg):
    if reg not in RG:
        zz = zipfile.ZipFile(RGI); name = [i for i in zz.namelist() if i.startswith(reg+'_')][0]
        d = f"{TMP}/rgi{reg}"
        if not os.path.isdir(d): zipfile.ZipFile(io.BytesIO(zz.read(name))).extractall(d)
        shp = [os.path.join(w, f) for w, _, fs in os.walk(d) for f in fs if f.endswith('.shp')][0]
        s = shapefile.Reader(shp, encoding='latin1'); RG[reg] = (s, np.array([s.shape(i).bbox for i in range(len(s))]))
    return RG[reg]
REGS = {'Alaska-Yukon': ['01'], 'W Canada-W USA': ['02', '01'], 'Alps': ['11'], 'Caucasus': ['12'], 'Andes': ['16', '17'], 'New Zealand': ['18'], 'Taiwan': [],
        'Himalaya': ['13', '14', '15'], 'SE Tibet-Hengduan': ['13', '15'], 'Karakoram-Pamir-Tien Shan': ['13', '14'],
        'Japan': [], 'Philippines-Indonesia-New Guinea': [], 'Central America': [], 'Iceland': ['06'], 'Norway': ['08'], 'Greenland': ['05']}   # farflow2: this line is the only change

def ice(region, epsg, T, n):
    b = Transformer.from_crs(epsg, 4326, always_xy=True); f = Transformer.from_crs(4326, epsg, always_xy=True)
    e = np.linspace(0, n*RES, 9); lo, la = b.transform(*[g.ravel() for g in np.meshgrid(T.c+e, T.f-e)])
    w, s_, E, N = min(lo), min(la), max(lo), max(la); G = []
    for r in REGS[region]:
        s, bb = rgi(r)
        for i in np.where((bb[:, 0] < E) & (bb[:, 2] > w) & (bb[:, 1] < N) & (bb[:, 3] > s_))[0]:
            sh = s.shape(int(i)); P = list(sh.parts)+[len(sh.points)]; rings = []
            for k in range(len(P)-1):
                q = np.array(sh.points[P[k]:P[k+1]]); X, Y = f.transform(q[:, 0], q[:, 1]); rings.append(list(zip(X, Y)))
            # shapefile rings: outer clockwise, holes anticlockwise; burn outers with 1, holes with 0
            for g in rings:
                a = np.array(g); area = np.sum(a[:-1, 0]*a[1:, 1]-a[1:, 0]*a[:-1, 1]); G.append(({'type': 'Polygon', 'coordinates': [g]}, 1 if area < 0 else 0))
    G.sort(key=lambda q: -q[1])
    return rasterize(G, (n, n), transform=T, fill=0, dtype='uint8') if G else np.zeros((n, n), 'uint8')

def width(z, path_rc, k, step):
    """valley width at 100 m above the channel, across the local direction (+-250 m)"""
    H, W = z.shape; a = path_rc[max(0, k-step)]; b = path_rc[min(len(path_rc)-1, k+step)]
    d = np.array([b[0]-a[0], b[1]-a[1]], float); L = np.hypot(*d)
    if L == 0: return np.nan
    p = np.array([-d[1], d[0]])/L; r, c = path_rc[k]; top = z[r, c]+100; tot = 0
    for sg in (1, -1):
        q = 100
        for t in range(1, 101):
            rr = int(round(r+sg*p[0]*t)); cc = int(round(c+sg*p[1]*t))
            if not(0 <= rr < H and 0 <= cc < W) or z[rr, cc] >= top: q = t; break
        tot += q*RES
    return tot

class Box:
    def __init__(s, lat, lon, region, dem):
        s.epsg, s.T, s.n = grid(lat, lon); z = np.full((s.n, s.n), np.nan, 'f4')
        s.note = ''
        if dem == 'SRTM':
            srtm(s.epsg, s.T, s.n, z); miss = np.isnan(z)
            if miss.mean() > 0.001:
                c = cop(s.epsg, s.T, s.n, np.full_like(z, np.nan)); z[miss] = c[miss]; s.note = f'{miss.mean():.1%} from Copernicus'
        else: cop(s.epsg, s.T, s.n, z)
        z = np.where(np.isnan(z), 0, z).astype('f8')
        lab, m = ndi.label(z <= 1.0); sz = np.bincount(lab.ravel()); sz[0] = 0; s.sea = (sz > 1e6/RES**2)[lab]
        s.z = z; s.f = fill(z, s.sea.astype(np.uint8)); s.to = d8(s.f, s.sea.astype(np.uint8))
        order = np.argsort(-s.f, axis=None, kind='stable'); s.acc = accum(order, s.to)*RES*RES/1e6
        s.ice = ice(region, s.epsg, s.T, s.n).astype(bool); s.x = Transformer.from_crs(4326, s.epsg, always_xy=True)
    def has(s, lat, lon):
        X, Y = s.x.transform(lon, lat); return min(X-s.T.c, s.T.c+s.n*RES-X, s.T.f-Y, Y-s.T.f+s.n*RES) > 30000
    def run(s, lat, lon, aspect=None):
        X, Y = s.x.transform(lon, lat)
        if aspect is not None and np.isfinite(aspect): X += 90*math.sin(math.radians(aspect)); Y += 90*math.cos(math.radians(aspect))
        r = int((s.T.f-Y)//RES); c = int((X-s.T.c)//RES); i = r*s.n+c; P = [i]
        while s.to[P[-1]] >= 0 and len(P) < 20000: P.append(s.to[P[-1]])
        P = np.array(P); rr, cc = P//s.n, P % s.n; rc = np.c_[rr, cc]
        dist = np.r_[0, np.cumsum(np.hypot(np.diff(rr), np.diff(cc)))]*RES; a = s.acc.ravel()[P]; ic = s.ice.ravel()[P]; se = s.sea.ravel()[P]
        o = dict(path_len_km=dist[-1]/1000, ends='sea' if se[-1] else 'box edge')
        riv = np.where((a >= 10) & ~ic & ~se)[0]; o['reaches_river'] = len(riv) > 0; o['river_at_km'] = dist[riv[0]]/1000 if len(riv) else np.nan
        ent = np.where((a >= 10) & ~se)[0]
        zf = s.f.ravel()[P]; zo = s.z.ravel()[P]; o['start_z'] = zo[0]
        if len(ent):
            e = ent[0]; o.update(entry_at_km=dist[e]/1000, entry_z=zf[e], fall_m=zf[0]-zf[e], water_km2=a[e], ice_share=float(ic[:e+1].mean()), entry_on_ice=bool(ic[e]))
            for w in (500, 1000):
                b = np.searchsorted(dist, dist[e]-w) if dist[e] > w else 0; g = min(np.searchsorted(dist, dist[e]+w), len(P)-1)
                u = rc[e]-rc[b]; v = rc[g]-rc[e]; n_ = np.hypot(*u)*np.hypot(*v)
                o[f'angle{w}'] = math.degrees(math.acos(np.clip(np.dot(u, v)/n_, -1, 1))) if n_ > 0 else np.nan
            g = min(np.searchsorted(dist, dist[e]+5000), len(P)-1); L = dist[g]-dist[e]; o['below_km'] = L/1000
            o['slope5'] = math.degrees(math.atan((zf[e]-zf[g])/L)) if L >= 1000 else np.nan
            ks = [np.searchsorted(dist, dist[e]+t) for t in np.arange(0, L+1, 500)]; W = [width(s.f, rc, min(k, len(P)-1), 8) for k in ks]; o['width_m'] = float(np.nanmedian(W)) if W else np.nan
        b = Transformer.from_crs(s.epsg, 4326, always_xy=True); k = dist <= 40000
        lo, la = b.transform(s.T.c+(cc[k]+.5)*RES, s.T.f-(rr[k]+.5)*RES); o['_line'] = np.c_[lo, la, dist[k]/1000, zf[k]][::4].round(5).tolist()
        return o

def dem_for(date, lat):
    y = int(date[:4])
    if y >= 2016: return 'Copernicus', True
    if date >= '2000-03' and abs(lat) < 60: return 'SRTM', True
    return 'Copernicus', False

if __name__ == '__main__':
    C = pd.read_csv(CASES); only = set(sys.argv[4].split(',')) if len(sys.argv) > 4 else None
    asp = pd.read_csv(os.path.join(os.path.dirname(CASES), 'aspect.csv')).set_index('case_id').aspect.to_dict() if os.path.exists(os.path.join(os.path.dirname(CASES), 'aspect.csv')) else {}
    if only: C = C[C.case_id.isin(only)]
    else: C = C[C.outcome.isin(['yes', 'no'])|(C.outcome_wide == 'yes')]
    C['dem'], C['dem_before'] = zip(*[dem_for(d, a) for d, a in zip(C.date, C.lat)])
    rows = []; lines = {}
    for (reg, dem), g in C.groupby(['region', 'dem'], sort=False):
        box = None; todo = list(g.sort_values(['lon', 'lat']).itertuples())
        while todo:
            q = todo[0]
            # centre the box on the middle of what still fits round the first case
            near = [t for t in todo if abs(t.lat-q.lat)*111.2 < 11 and abs(t.lon-q.lon)*111.2*math.cos(math.radians(q.lat)) < 11]
            try: box = Box(np.mean([t.lat for t in near]), np.mean([t.lon for t in near]), reg, dem)
            except Exception as ex:
                print('FAIL', q.case_id, repr(ex)[:200], flush=True); todo = todo[1:]; continue
            rest = []
            for t in todo:
                if t is q or box.has(t.lat, t.lon):
                    o = box.run(t.lat, t.lon, asp.get(t.case_id)); lines[t.case_id] = o.pop('_line')
                    rows.append(dict(case_id=t.case_id, dem=dem, dem_from_before=t.dem_before, dem_note=box.note, **o))
                else: rest.append(t)
            todo = rest; print(reg, dem, len(rows), '/', len(C), flush=True)
            pd.DataFrame(rows).to_csv(OUT+'/paths.csv', index=False); json.dump(lines, open(OUT+'/path_lines.json', 'w'))
