"""List pairs per frame, fetch metadata windows (E,N,U,hgt), sample at source."""
import os, re, json, urllib.request, sys
from concurrent.futures import ThreadPoolExecutor
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', GDAL_HTTP_TIMEOUT='40', GDAL_HTTP_MAX_RETRY='3',
                  CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif')
import numpy as np, rasterio
from rasterio.windows import from_bounds
B = 'https://gws-access.jasmin.ac.uk/public/nceo_geohazards/LiCSAR_products'
FR = ['121D_06267_131313', '121D_06067_131313', '085A_06253_131313', '085A_06053_131313',
      '019D_06217_131313', '019D_06017_131313', '012A_06241_131313']
OUT = './data/insar'
LON, LAT = 85.5251, 28.2884
BB = (LON-0.205, LAT-0.18, LON+0.205, LAT+0.18)


def url(f, p): return f'{B}/{int(f[:3])}/{f}/{p}'
def get(u):
    try: return urllib.request.urlopen(u, timeout=60).read().decode('utf8', 'ignore')
    except Exception as e: return 'ERR '+str(e)


def frame(f):
    t = get(url(f, 'interferograms/'))
    pairs = sorted(set(re.findall(r'(\d{8}_\d{8})/', t)))
    res = {'npairs': len(pairs), 'pairs': pairs}
    b = get(url(f, 'metadata/baselines')); open(f'{OUT}/{f}.baselines', 'w').write(b)
    res['metadata'] = get(url(f, 'metadata/metadata.txt'))
    arr = {}
    for k in ['E', 'N', 'U', 'hgt', 'meancoh.12', 'meancoh.24']:
        try:
            with rasterio.open('/vsicurl/'+url(f, f'metadata/{f}.geo.{k}.tif')) as d:
                w = from_bounds(*BB, d.transform).round_offsets().round_lengths()
                a = d.read(1, window=w, boundless=True, fill_value=0).astype('f4')
                arr[k] = a; res['win'] = [w.col_off, w.row_off, w.width, w.height]
                res['tr'] = list(d.window_transform(w))[:6]; res['shape'] = d.shape
                r, c = d.index(LON, LAT)
                r -= w.row_off; c -= w.col_off
                res['rc'] = [int(r), int(c)]
                res[k] = float(a[int(r), int(c)]); res[k+'_dtype'] = d.dtypes[0]
        except Exception as e: res[k] = 'ERR '+str(e)[:80]
    np.savez_compressed(f'{OUT}/{f}_meta.npz', **arr)
    return f, res


with ThreadPoolExecutor(7) as ex: R = dict(ex.map(frame, FR))
json.dump(R, open(f'{OUT}/frames.json', 'w'))
for f, r in R.items():
    p = r['pairs']
    print(f, r['npairs'], p[:1], p[-1:], {k: r.get(k) for k in ['E', 'N', 'U', 'hgt', 'meancoh.12', 'meancoh.24', 'rc', 'win', 'shape']})
print(R[FR[0]]['metadata'])
p = R[FR[0]]['pairs'][len(R[FR[0]]['pairs'])//2]
print(p, re.findall(r'href="([^"?]+)".*?(\d+(?:\.\d)?[KM])', get(url(FR[0], f'interferograms/{p}/'))))
