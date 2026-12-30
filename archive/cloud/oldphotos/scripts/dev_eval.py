"""Development only: noise of footprint-average motion for each sensor, band and window size (Alps)."""
from pipeline import *
import pickle,itertools,sys
res,epsg,cx,cy,half=pickle.load(open(CACHE+'/dev.pkl','rb')); ter=np.load(CACHE+'/ter_dev.npz'); ter={k:ter[k] for k in ter.files}; icf=ice_fn(ter)
rng=np.random.default_rng(1); S_=[];C=[];
while len(S_)<300:
    c=np.array([cx,cy])+rng.uniform(-half+1500,half-1500,2); b=shapely.box(c[0]-350,c[1]-350,c[0]+350,c[1]+350); p=poly_points(b)
    if np.nanmean(ter_at(ter,'slope',p))<25 or np.nanmean(ter_at(ter,'ice',p))>.1: continue
    S_.append(p);C.append(c)
# Moosfluh itself (moved metres per year 2015 onward)
T=pyproj.Transformer.from_crs(4326,epsg,always_xy=True); 
for lo,la in [(8.041,46.4075),(8.036,46.404)]:
    c=np.array(T.transform(lo,la)); S_.append(poly_points(shapely.box(c[0]-250,c[1]-250,c[0]+250,c[1]+250)));C.append(c)
C=np.array(C); bg=bg_points(ter,cx,cy,half); D_=[]
for k in range(len(S_)): q=S_[k]; e,n=np.nanmean(ter_at(ter,'de',q)),np.nanmean(ter_at(ter,'dn',q)); h=np.hypot(e,n); D_.append((e/h,n/h))
D_=np.array(D_); ref=np.arange(300); print('bg',len(bg))
for sensor,bands in [('LC08',['B8']),('LE07',['B8']),('LT05',['B3','B4','B5']),('S2',['nir','red'])]:
    E,L=res[sensor]; d=f'{CACHE}/img/dev'
    for band in bands:
        f=lambda s:f"{d}/{sensor}_{s['date']}_{band}"; pr=[(a,b) for a in E for b in L if yr(b['date'])-yr(a['date'])>1 and all(os.path.exists(f(x)+'.npy') for x in(a,b))]; dT=np.array([yr(b['date'])-yr(a['date']) for a,b in pr])
        for w in ({'LT05':[12,16,24],'S2':[24,32,48]}.get(sensor,[16,24,32])):
            t=time.time(); D=np.stack([measure_pair(f(a),f(b),sensor,icf,S_,bg,C,w=w) for a,b in pr]); v,sg=slope_speed(D,dT,ref,D_); x=v[ref]
            print(sensor,band,'w',w,'pairs',len(pr),'dT %.1f'%dT.mean(),'chip ok %.2f'%np.nanmean(D[...,2]),'meas %.2f'%np.isfinite(D[:,ref,0]).mean(),'pair noise m %.2f'%np.nanmedian(sg),'v med %.3f mad-sd %.3f p95 %.3f m/yr'%(np.nanmedian(x),1.4826*np.nanmedian(abs(x-np.nanmedian(x))),np.nanpercentile(x,95)),'bg shift m',np.round(np.nanmedian(abs(D[...,4:6]),(0,1)),2),'Moosfluh',np.round(v[300:],2),'s %.0f'%(time.time()-t),flush=True)
