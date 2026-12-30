"""s1: heights, border and starting-grid rasters. No outcome is computed."""
import sys; sys.path.insert(0,'./work/icefoot/code')
from icelib import *; import subprocess, zipfile, geopandas as gpd, os
from concurrent.futures import ThreadPoolExecutor
def nm(a,o): return f'N{a:02d}',f'W{-o:03d}'
def get(u,f):
    if not f.exists():
        c=subprocess.run(['curl','-sf','--retry','3','-m','600','-o',str(f)+'.p',u]).returncode
        if c==0: os.rename(str(f)+'.p',f)
    return f.exists()
def tiles(g):
    xs=np.linspace(g['x0'],g['x0']+g['nx']*R,30); ys=np.linspace(g['y1']-g['ny']*R,g['y1'],30); X,Y=np.meshgrid(xs,ys); lo,la=BK.transform(X.ravel(),Y.ravel()); return sorted(set(zip(np.floor(la).astype(int),np.floor(lo).astype(int))))
def mosaic(g,items):
    out=np.full((g['ny'],g['nx']),np.nan,'f4')
    for A,t in items:
        o=np.full(out.shape,np.nan,'f4'); reproject(A,o,src_transform=t,src_crs='EPSG:4326',dst_transform=tf(g),dst_crs='EPSG:3338',src_nodata=np.nan,dst_nodata=np.nan,resampling=Resampling.bilinear); out=np.where(np.isfinite(out),out,o)
    return out
if __name__=='__main__':
    C,G=load_tables(); (D/'cop').mkdir(exist_ok=True); (D/'srtm').mkdir(exist_ok=True)
    AK=gpd.read_file('zip://'+str(D/'state/s.zip')); AK=AK[AK.STUSPS=='AK'].to_crs(3338)
    for reg in REG:
        g=grid(reg,G); T=tiles(g); job=[]
        for a,o in T:
            n,w=nm(a,o); s=f'Copernicus_DSM_COG_10_{n}_00_{w}_00_DEM'; job.append((f'https://copernicus-dem-30m.s3.amazonaws.com/{s}/{s}.tif',D/'cop'/f'{n}{w}.tif'))
            if a<60: job.append((f'https://step.esa.int/auxdata/dem/SRTMGL1/{n}{w}.SRTMGL1.hgt.zip',D/'srtm'/f'{n}{w}.zip'))
        with ThreadPoolExecutor(3) as ex: ok=list(ex.map(lambda j:get(*j),job))
        it=[]
        for a,o in T:
            f=D/'cop'/(''.join(nm(a,o))+'.tif')
            if f.exists():
                with rasterio.open(f) as s: it.append((s.read(1),s.transform))
        Z=mosaic(g,it); np.save(W/f'Z30_{reg}.npy',Z); np.save(W/f'S_cop_{reg}.npy',smooth(Z)); it=[]
        for a,o in T:
            f=D/'srtm'/(''.join(nm(a,o))+'.zip')
            if f.exists():
                z=zipfile.ZipFile(f); b=z.read(z.namelist()[0]); n=int((len(b)//2)**.5); A=np.frombuffer(b,'>i2').reshape(n,n).astype('f4'); A[A<-1000]=np.nan; d=1/(n-1); it.append((A,from_origin(o-d/2,a+1+d/2,d,d)))
        if it: np.save(W/f'S_srtm_{reg}.npy',smooth(mosaic(g,it)))
        cov=rasterize([(s,1) for s in AK.geometry],(g['ny'],g['nx']),fill=0,transform=tf(g),dtype='uint8').astype(bool); np.save(W/f'cov_{reg}.npy',cov)
        print(reg,g,T,'got',sum(ok),'of',len(ok),'no height',np.isnan(Z).mean().round(4),'outside Alaska',(1-cov.mean()).round(3),flush=True)
