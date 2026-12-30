"""Share of the 2 km circle that is debris-covered ice: mapped glacier (RGI 6.2) with snow index under 0.4 in the median of the last seven autumn pictures. b2b_debris.py ROOT"""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib as L
from a1_draw import ice_polys
from rasterio.features import rasterize
from shapely.ops import transform
from pyproj import Transformer
R = sys.argv[1]; k = pd.read_csv(R + '/key/partB_key.csv'); o = []
for u in k.itertuples():
    e, tr, n = L.grid(u.lon, u.lat); f = Transformer.from_crs(4326, e, always_xy=True).transform
    P = [transform(f, g) for g in ice_polys(['13', '14', '15'], (u.lon - .05, u.lat - .04, u.lon + .05, u.lat + .04))]
    ice = rasterize([(p, 1) for p in P], (n, n), transform=tr, fill=0, dtype='u1') if P else np.zeros((n, n), 'u1')
    fn = f'{L.WORK}/nd_{u.code}.npy'; d = L.disc(n, 2.)
    nd = np.load(fn) if os.path.exists(fn) else np.full((n, n), np.nan)
    o.append(dict(code=u.code, ice_share=ice[d].mean(), debris_share=((ice == 1) & (nd < .4))[d].mean() if np.isfinite(nd).any() else np.nan))
pd.DataFrame(o).round(4).to_csv(R + '/key/partB_debris.csv', index=False)
