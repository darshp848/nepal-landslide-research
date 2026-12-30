"""Copernicus GLO-30 on a 30 m UTM grid: slope, aspect, layover/shadow by ray projection, LOS sensitivity."""
import os, json
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', GDAL_HTTP_TIMEOUT='40')
import numpy as np, rasterio, geopandas as gpd
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_origin
from rasterio.features import rasterize
from scipy.ndimage import gaussian_filter, map_coordinates
OUT = './data/insar'
X0, Y0, S, N = 355364-24000, 3130032+24000, 30, 1600
tr = from_origin(X0, Y0, S, S)
dem = np.full((N, N), np.nan, 'f4')
for lon in (85, 86):
    for lat in (27, 28):
        t = f'Copernicus_DSM_COG_10_N{lat:02d}_00_E{lon:03d}_00_DEM'
        with rasterio.open(f'/vsicurl/https://copernicus-dem-30m.s3.amazonaws.com/{t}/{t}.tif') as d:
            a = np.full((N, N), np.nan, 'f4')
            reproject(rasterio.band(d, 1), a, dst_transform=tr, dst_crs='EPSG:32645', dst_nodata=np.nan, resampling=Resampling.bilinear)
            dem = np.where(np.isfinite(a), a, dem)
print('dem', np.nanmin(dem), np.nanmax(dem), np.isnan(dem).mean())
sm = gaussian_filter(dem, 1.7)  # ~100 m footprint, comparable to LiCSAR pixels
gy, gx = np.gradient(sm, S); gy = -gy  # north positive
slope = np.degrees(np.arctan(np.hypot(gx, gy))); aspect = np.degrees(np.arctan2(-gx, -gy)) % 360
src = gpd.read_file('./data/source.geojson').set_crs(4326, allow_override=True).to_crs(32645)
sm_src = rasterize(src.geometry, (N, N), transform=tr).astype(bool)
fr = json.load(open(f'{OUT}/frames.json'))
out = dict(dem=dem, slope=slope, aspect=aspect, src=sm_src)
# downslope unit vector
s, a = np.radians(slope), np.radians(aspect)
d = np.stack([np.cos(s)*np.sin(a), np.cos(s)*np.cos(a), -np.sin(s)])
for f in ['121D_06267_131313', '019D_06217_131313', '085A_06253_131313']:
    E, Nn, U = fr[f]['E'], fr[f]['N'], fr[f]['U']   # ground-to-satellite unit vector
    inc = np.degrees(np.arccos(U)); az = np.array([E, Nn])/np.hypot(E, Nn)  # horizontal direction towards satellite
    sens = d[0]*E+d[1]*Nn+d[2]*U
    # walk along ground range (away from the satellite): r = distance from sat, slant range ~ x*sin(inc) - z*cos(inc)
    rr, cc = np.mgrid[0:N, 0:N].astype('f4')
    L = 200; step = 30.
    prof = np.stack([map_coordinates(dem, [rr+az[1]*k*step/S, cc-az[0]*k*step/S], order=1, mode='nearest') for k in range(-L, L+1)]).astype('f4')
    # k>0 moves away from the satellite (minus az); row increases southwards so row += az_n
    x = np.arange(-L, L+1)*step
    si, ci = np.sin(np.radians(inc)), np.cos(np.radians(inc))
    rng = x[:, None, None]*si-prof*ci; r0 = rng[L]
    lay = (rng[:L] >= r0).any(0) | (rng[L+1:] <= r0).any(0)      # another facet shares my slant range
    ang = x[:, None, None]*ci+prof*si                                # height along the wavefront normal
    sha = (ang[:L] > ang[L]+1e-3).any(0)
    out[f+'_lay'] = lay; out[f+'_sha'] = sha; out[f+'_sens'] = sens.astype('f4')
    m = sm_src
    steep = slope > 30
    print(f'{f} inc {inc:.1f} lookE {E:.2f}; source: layover {lay[m].mean():.2f} shadow {sha[m].mean():.2f} usable {(~lay&~sha)[m].mean():.2f} '
          f'LOS sens median {np.median(sens[m]):.2f} (|s|>0.5 on {(abs(sens[m])>.5).mean():.2f}); window steep>30: usable {(~lay&~sha)[steep].mean():.2f}, '
          f'usable&|s|>0.5 {(~lay&~sha&(abs(sens)>.5))[steep].mean():.2f}')
print('source slope', np.percentile(slope[sm_src], [10, 50, 90]), 'aspect med', np.median(aspect[sm_src]), 'elev', dem[sm_src].min(), dem[sm_src].max())
np.savez_compressed(f'{OUT}/geom.npz', x0=X0, y0=Y0, s=S, **out)
