# Step 1: 90 m equal-area grids of terrain and ice for each surveyed region.
import warnings; warnings.filterwarnings('ignore')
import os, glob, math, json
import numpy as np, geopandas as gpd, pandas as pd, cv2, rasterio
from rasterio.merge import merge
from rasterio.warp import reproject, Resampling
from rasterio.features import rasterize
from rasterio.transform import from_origin
from scipy import ndimage as ndi
R = './work/packet/raw/'; E = './work/packet/ext/'; G = './work/packet/grids/'
os.makedirs(G, exist_ok=True)
BOX = dict(STE=(-142.2, 59.6, -138.6, 60.7), GLBA=(-138.4, 58.0, -135.6, 59.3),
           CHU=(-149.2, 60.5, -145.9, 61.75), HMA=(70.4, 33.1, 79.95, 39.98))
CRS = {k: f'+proj=laea +lat_0={(b[1]+b[3])/2:.4f} +lon_0={(b[0]+b[2])/2:.4f} +datum=WGS84 +units=m' for k, b in BOX.items()}
RGI = dict(STE=['01'], GLBA=['01'], CHU=['01'], HMA=['13', '14', '15'])

def grid(reg):
    b = BOX[reg]; xs = np.linspace(b[0], b[2], 50); ys = np.linspace(b[1], b[3], 50)
    pts = [(x, y) for x in xs for y in (b[1], b[3])] + [(x, y) for y in ys for x in (b[0], b[2])]
    g = gpd.GeoSeries(gpd.points_from_xy(*zip(*pts)), crs=4326).to_crs(CRS[reg]).total_bounds
    x0, y1 = math.floor(g[0]/90)*90, math.ceil(g[3]/90)*90
    return from_origin(x0, y1, 90, 90), int((y1-g[1])//90), int((g[2]-x0)//90)

def disc(r):
    n = int(r//90); y, x = np.mgrid[-n:n+1, -n:n+1]
    return ((x*x+y*y)*8100 <= r*r).astype(np.uint8)

def fmean(a, r):  # mean over a disc, ignoring gaps
    k = disc(r).astype(np.float32); m = np.isfinite(a).astype(np.float32)
    s = cv2.filter2D(np.nan_to_num(a).astype(np.float32), cv2.CV_32F, k, borderType=cv2.BORDER_CONSTANT)
    n = cv2.filter2D(m, cv2.CV_32F, k, borderType=cv2.BORDER_CONSTANT)
    return np.where(n > 0.5, s/np.maximum(n, 1), np.nan).astype(np.float32)

def run(reg, save=True):
    T, H, W = grid(reg); b = BOX[reg]
    fs = []
    for f in sorted(glob.glob(E+'dem/*.tif')):
        s = os.path.basename(f).split('_'); la = int(s[4][1:]); lo = int(s[6][1:])*(-1 if s[6][0] == 'W' else 1)
        if la+1 > b[1] and la < b[3] and lo+1 > b[0] and lo < b[2]: fs.append(f)
    res = (1/2400, 1/3600) if b[1] > 50 else (1/3600, 1/3600)
    a, t = merge(fs, bounds=b, res=res, resampling=Resampling.bilinear, dtype='float32'); a = a[0]
    H3, W3 = H*3, W*3; T3 = from_origin(T.c, T.f, 30, 30)
    z = np.full((H3, W3), np.nan, np.float32)
    reproject(a, z, src_transform=t, src_crs='EPSG:4326', dst_transform=T3, dst_crs=CRS[reg], resampling=Resampling.bilinear, dst_nodata=np.nan)
    del a
    agg = lambda q: np.nanmean(q.reshape(H, 3, W, 3).swapaxes(1, 2).reshape(H, W, 9), axis=2) if q.size < 2e8 else \
        np.concatenate([np.nanmean(q[i*3:(i+500)*3].reshape(-1, 3, W, 3).swapaxes(1, 2).reshape(-1, W, 9), axis=2) for i in range(0, H, 500)])
    gx = cv2.Sobel(z, cv2.CV_32F, 1, 0, ksize=3, scale=1/240.); gy = cv2.Sobel(z, cv2.CV_32F, 0, 1, ksize=3, scale=1/240.)
    slope = agg(np.degrees(np.arctan(np.hypot(gx, gy)))).astype(np.float32); del gx, gy
    elev = agg(z).astype(np.float32); del z
    out = dict(elev=elev, slope=slope)
    # aspect from smoothed 90 m surface; downslope direction, y axis of array points south
    es = cv2.GaussianBlur(np.nan_to_num(elev), (0, 0), 1.5)
    gx = cv2.Sobel(es, cv2.CV_32F, 1, 0, ksize=3)/720; gy = cv2.Sobel(es, cv2.CV_32F, 0, 1, ksize=3)/720
    m = np.hypot(gx, gy)+1e-6
    out['north'] = (gy/m).astype(np.float32)   # +1 = slope faces north
    out['east'] = (-gx/m).astype(np.float32)   # +1 = slope faces east
    out['slope250'] = fmean(slope, 250)
    k = disc(1000); e0 = np.nan_to_num(elev)
    out['relief1k'] = cv2.dilate(e0, k)-cv2.erode(e0, k)
    out['tpi1k'] = (elev-fmean(elev, 1000)).astype(np.float32)
    out['curv'] = (elev-fmean(elev, 250)).astype(np.float32)  # + convex, - concave, metres
    # glaciers (RGI 6.2)
    bb = gpd.GeoSeries([__import__('shapely').box(*b)], crs=4326)
    gl = pd.concat([gpd.read_file(glob.glob(E+f'rgi/{r}_*/*.shp')[0], bbox=bb) for r in RGI[reg]]).to_crs(CRS[reg]).reset_index(drop=True)
    gid = rasterize(((g, i+1) for i, g in enumerate(gl.geometry)), out_shape=(H, W), transform=T, fill=0, dtype='int32')
    ice = (gid > 0).astype(np.uint8)
    out['dist_ice'] = (cv2.distanceTransform(1-ice, cv2.DIST_L2, 5)*90).astype(np.float32)
    out['icefrac'] = fmean(ice.astype(np.float32), 250)
    idx = ndi.distance_transform_edt(gid == 0, return_distances=False, return_indices=True)
    out['gid'] = gid[idx[0], idx[1]]
    h = pd.read_csv(E+'hug.csv', usecols=['rgiid', 'period', 'dhdt'])
    h = h[h.period == '2000-01-01_2010-01-01'].set_index('rgiid').dhdt
    gl['dh0010'] = gl.RGIId.map(h).astype(float)
    if save: print(reg, 'glaciers', len(gl), 'with 2000-10 rate', gl.dh0010.notna().mean())
    lut = np.r_[np.nan, gl.dh0010.values]; out['dh0010'] = lut[out['gid']].astype(np.float32)
    # 2000-2020 elevation change map (100 m) -> strongly thinning ice
    acc = np.full((H, W), np.nan, np.float32)
    for f in glob.glob(E+'dhdt/*.tif'):
        s = os.path.basename(f)[:7]; la = int(s[1:3])*(1 if s[0] == 'N' else -1); lo = int(s[4:7])*(-1 if s[3] == 'W' else 1)
        if la+1 > b[1] and la < b[3] and lo+1 > b[0] and lo < b[2]:
            with rasterio.open(f) as d:
                q = np.full((H, W), np.nan, np.float32)
                reproject(rasterio.band(d, 1), q, dst_transform=T, dst_crs=CRS[reg], resampling=Resampling.bilinear, dst_nodata=np.nan, src_nodata=d.nodata if d.nodata is not None else -9999)
                acc = np.where(np.isfinite(acc), acc, q)
    acc[(ice == 0) | (np.abs(acc) > 50)] = np.nan
    thin = (fmean(acc, 200) <= -1) & (ice == 1)
    out['dist_thin'] = (cv2.distanceTransform(1-thin.astype(np.uint8), cv2.DIST_L2, 5)*90).astype(np.float32)
    if save: print(reg, H, W, 'ice km2', ice.sum()*.0081, 'thinning', thin.sum()*.0081, 'dhdt coverage on ice', np.isfinite(acc[ice == 1]).mean())
    if not save: return out, T, CRS[reg]
    np.savez(G+reg+'.npz', **{k: v for k, v in out.items()})
    json.dump(dict(T=list(T)[:6], H=H, W=W, crs=CRS[reg]), open(G+reg+'.json', 'w'))

if __name__ == '__main__':
    for r in BOX: run(r)
