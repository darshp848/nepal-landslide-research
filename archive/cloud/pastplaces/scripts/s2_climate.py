# Step 2: monthly climate normals (CHELSA 1981-2010), warming (Berkeley Earth), earthquakes (USGS), usable Landsat scenes, ERA5 daily.
import warnings; warnings.filterwarnings('ignore')
import numpy as np, json, rasterio, urllib.request, urllib.parse, time, os, pandas as pd, io
from rasterio.windows import from_bounds
E = './work/packet/ext/'; G = './work/packet/grids/'
BOX = dict(STE=(-142.2, 59.6, -138.6, 60.7), GLBA=(-138.4, 58.0, -135.6, 59.3),
           CHU=(-149.2, 60.5, -145.9, 61.75), HMA=(70.4, 33.1, 79.95, 39.98))
CEN = dict(STE=(60.12, -140.4), GLBA=(58.75, -137.2), CHU=(61.1, -147.6), HMA=(36.5, 75.3))

def get(u, data=None, n=5):
    for k in range(n):
        try:
            q = urllib.request.Request(u, data=data, headers={'User-Agent': 'python-research', 'Content-Type': 'application/json'} if data else {'User-Agent': 'python-research'})
            return urllib.request.urlopen(q, timeout=90).read()
        except Exception as e: err = e; time.sleep(5*(k+1))
    raise err

def chelsa():
    base = '/vsicurl/https://os.zhdk.cloud.switch.ch/chelsav2/GLOBAL/climatologies/1981-2010/'
    for r, b in BOX.items():
        if os.path.exists(G+f'chelsa_{r}.npz'): continue
        o = {}
        for v in ('tas', 'pr'):
            for m in range(1, 13):
                for k in range(5):
                    try:
                        with rasterio.open(f'{base}{v}/CHELSA_{v}_{m:02d}_1981-2010_V.2.1.tif') as d:
                            w = from_bounds(*b, d.transform).round_offsets().round_lengths()
                            a = d.read(1, window=w).astype('float32')*d.scales[0]+d.offsets[0]
                            t = d.window_transform(w); break
                    except Exception as e: err = e; time.sleep(3)
                else: raise err
                o[f'{v}{m}'] = a-273.15 if v == 'tas' and a.mean() > 150 else a
        o['t'] = np.array(list(t)[:6]); np.savez(G+f'chelsa_{r}.npz', **o)
        print(r, 'CHELSA', a.shape, 'July T', o['tas7'].min(), o['tas7'].max(), 'annual P', sum(o[f'pr{m}'] for m in range(1, 13)).mean(), flush=True)

def quakes():
    for r, (la, lo) in CEN.items():
        p = G+f'quakes_{r}.csv'
        if os.path.exists(p): continue
        t = get(f'https://earthquake.usgs.gov/fdsnws/event/1/query?format=csv&minmagnitude=5&starttime=1964-01-01&endtime=2025-01-01&latitude={la}&longitude={lo}&maxradiuskm=1000&limit=20000')
        open(p, 'wb').write(t); print(r, 'quakes', t.count(b'\n')-1, flush=True)

def era5():
    for r, (la, lo) in CEN.items():
        p = G+f'era5_{r}.csv'
        if os.path.exists(p): continue
        t = get(f'https://archive-api.open-meteo.com/v1/archive?latitude={la}&longitude={lo}&start_date=1950-01-01&end_date=2024-12-31&daily=temperature_2m_mean,precipitation_sum&models=era5&format=csv&timezone=GMT')
        open(p, 'wb').write(t); print(r, 'era5', len(t), flush=True); time.sleep(61)

if __name__ == '__main__':
    chelsa(); quakes(); era5()
