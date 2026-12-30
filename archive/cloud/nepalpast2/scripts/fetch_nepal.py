"""Nepal version of fetch_stack.py: same code, season 15 September to 31 January (startMMDD/endMMDD ignored).
Download every usable Landsat scene of one region as a uint8 stack (scene,row,col,[green,red,nir,swir16]).
Surface reflectance x 250, clipped 1..254; 255 = cloud by QA (high confidence) ; 0 = no data.
usage: fetch_stack.py NAME lon0 lat0 lon1 lat1 EPSG startMMDD endMMDD year0 year1 maxcloud OUTDIR [paths comma]"""
import sys,json,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lslib import *
from pyproj import CRS,Transformer
from concurrent.futures import ThreadPoolExecutor,as_completed
name=sys.argv[1]; bb=list(map(float,sys.argv[2:6])); epsg=int(sys.argv[6]); s,e=sys.argv[7],sys.argv[8]
y0,y1=int(sys.argv[9]),int(sys.argv[10]); mc=float(sys.argv[11]); out=sys.argv[12]
paths=set(sys.argv[13].split(',')) if len(sys.argv)>13 and sys.argv[13]!='-' else None
os.makedirs(out,exist_ok=True)
crs=CRS.from_epsg(epsg); T=Transformer.from_crs(4326,crs,always_xy=True)
tr,h,w=grid(T.transform_bounds(*bb,densify_pts=21))
feats=[]
for y in range(y0,y1+1):
    f=search('landsat-c2-l2',bb,f'{y}-01-01T00:00:00Z/{y}-01-31T23:59:59Z')+search('landsat-c2-l2',bb,f'{y}-09-15T00:00:00Z/{y}-12-31T23:59:59Z')
    feats+=[x for x in f if x['properties']['eo:cloud_cover']<=mc and x['properties'].get('landsat:collection_category','T1')!='RT'
            and (paths is None or x['properties']['landsat:wrs_path'] in paths) and 'swir16' in x['assets'] and 'green' in x['assets']]
# same path & date, consecutive rows -> merged into one layer
groups={}
for x in feats:
    p=x['properties']; groups.setdefault((p['datetime'][:10],p['landsat:wrs_path'],p['platform']),[]).append(x)
keys=sorted(groups); print(name,h,w,'scenes',len(feats),'layers',len(keys),flush=True)
def scale(a):
    v=a.astype(np.float32)*2.75e-5-0.2
    o=np.clip(np.rint(v*250),1,254).astype(np.uint8); o[a==0]=0; return o
def one(i):
    k=keys[i]; L=np.zeros((h,w,4),np.uint8)
    for x in groups[k]:
        A=x['assets']; q=read(A['qa_pixel']['href'],crs,tr,h,w,nearest=True,fill=1)
        ok=(q&1)==0
        if ok.mean()<0.02: continue
        B=np.stack([scale(read(A[b]['href'],crs,tr,h,w)) for b in ('green','red','nir08','swir16')],-1)
        cl=(((q>>8)&3)==3)&(((q>>12)&3)!=3)&(B[...,1:3].max(-1)>=85)  # flagged cloud, not snow, AND bright (red or NIR refl >= 0.34): the flag often fires on dark fresh debris, so dark flagged pixels are kept
        B[~ok]=0; m=ok&(B.min(-1)>0)&(L.max(-1)==0); B[cl]=255; L[m]=B[m]
    return i,L
mm=None; meta=[]; t=time.time()
mm=np.lib.format.open_memmap(out+'/stack.npy',mode='w+',dtype=np.uint8,shape=(len(keys),h,w,4))
with ThreadPoolExecutor(10) as ex:
    fs=[ex.submit(one,i) for i in range(len(keys))]
    for n,f in enumerate(as_completed(fs)):
        try:
            i,L=f.result(); mm[i]=L; v=float((L.max(-1)>0).mean()); c=float((L[...,0]==255).mean())
            meta.append(dict(i=i,date=keys[i][0],path=keys[i][1],sat=keys[i][2],valid=v,cloud=c,ids=[x['id'] for x in groups[keys[i]]]))
        except Exception as er: print('FAIL',er,flush=True)
        if n%20==0: print(n,round(time.time()-t),'s',flush=True)
        fs[n]=None
mm.flush(); meta.sort(key=lambda m:m['i'])
json.dump(dict(name=name,epsg=epsg,transform=list(tr)[:6],h=h,w=w,layers=meta),open(out+'/meta.json','w'))
print('DONE',name,round(time.time()-t),flush=True)
