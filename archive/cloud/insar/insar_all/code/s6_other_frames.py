"""Do the four remaining candidate frames hold data at the slope? Reads coherence of three autumn 12-day pairs each."""
import os,sys,re,pickle,urllib.request,datetime as dt
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT='60',GDAL_HTTP_MAX_RETRY='3')
import numpy as np,rasterio
from rasterio.windows import Window
meta=pickle.load(open(sys.argv[1]+'/meta.pkl','rb')); B='https://gws-access.jasmin.ac.uk/public/nceo_geohazards/LiCSAR_products'
D=lambda e:dt.datetime.strptime(e,'%Y%m%d')
for f in ['121D_06067_131313','085A_06053_131313','019D_06017_131313','012A_06241_131313']:
    P=[p for p in meta[f]['pairs'] if (D(p[9:])-D(p[:8])).days==12 and p[4:6] in('09','10')]; w=meta[f]['win']; T=rasterio.Affine(*meta[f]['tr']); s=np.zeros((w[3],w[2])); k=0
    for p in [P[len(P)//4],P[len(P)//2],P[-1]]:
        t=urllib.request.urlopen(f'{B}/{int(f[:3])}/{f}/interferograms/{p}',timeout=60).read().decode()
        u=[x for x in re.findall(r"href='([^']+\.tif)'",t) if x.endswith('geo.cc.tif')]
        with rasterio.open('/vsicurl/'+u[0].replace('data.ceda','dap.ceda')) as d: s+=d.read(1,window=Window(*w),boundless=True,fill_value=0)>0
        k+=1
    c,r=~T*(85.527,28.288); r,c=int(r),int(c); ys,xs=np.nonzero(s>0)
    print(f,'pairs read',k,'share of 15x15 px at slope with data',(s[r-7:r+8,c-7:c+8]>0).mean().round(2),'window share with data',(s>0).mean().round(3),'nearest data km',(np.hypot((xs-c)*98,(ys-r)*110.8).min()/1000).round(1) if len(xs) else None,flush=True)
