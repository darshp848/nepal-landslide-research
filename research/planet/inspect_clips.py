"""Inspect the private clips. Match masks to the original radar grid footprint."""
import os
for var in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','GDAL_NUM_THREADS'):
    os.environ[var]='1'
from pathlib import Path
import json,csv
import numpy as np
import rasterio as rio
from rasterio.features import rasterize
from rasterio.warp import transform_geom
from rasterio.transform import from_origin
from rasterio.windows import from_bounds
D=Path('data/planet')
def files():
    for flag in D.glob('*.verified'):
        folder=D/flag.read_text().strip()
        for f in folder.rglob('*.tif'):
            if 'udm' not in f.name.lower():
                date=f.name[:8]
                udm,=[q for q in folder.rglob(date+'*.tif') if 'udm' in q.name.lower()]
                yield date,f,udm
B=(354060,3128661,356940,3131541)
T=from_origin(B[0],B[3],3,3)
N=960
def load(f,bands):
    with rio.open(f) as s:
        assert s.crs.to_epsg()==32645 and s.res==(3,3), (s.crs,s.res)
        w=from_bounds(*B,s.transform)
        assert abs(w.col_off-round(w.col_off))<.01 and abs(w.row_off-round(w.row_off))<.01, s.transform
        assert s.window_transform(w.round_offsets().round_lengths()).almost_equals(T)
        return s.read(bands,window=w.round_offsets().round_lengths(),boundless=True,fill_value=0)
def region(name):
    geom=transform_geom('EPSG:4326','EPSG:32645',json.load(open(D/(name+'.geojson'))))
    return rasterize([geom],(N,N),transform=T).astype(bool)
def save(rows,name):
    if not rows:return
    with open(D/name,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
if __name__=='__main__':
    patch=region('patch')
    print('patch pixels',patch.sum())
    rows=[]
    for date,f,u in sorted(files()):
        with rio.open(f) as s:print(date,s.shape,s.crs,s.res,s.transform.c,s.transform.f)
        v=load(u,list(range(1,9)))
        row=dict(date=date)
        for j,name in enumerate(['clear','snow','shadow','haze','heavy','cloud','confidence','unusable']):
            row[name]=round(float(v[j][patch].mean() if j==6 else 100*(v[j][patch]>0).mean()),2)
        rows.append(row)
        print(row)
    save(rows,'quality.csv')
