"""Development only: does the tracker see the known Moosfluh landslide beside the Great Aletsch Glacier?"""
from pipeline import *
import pickle
res,epsg,cx,cy,half=pickle.load(open(CACHE+'/dev.pkl','rb')); z=np.load(CACHE+'/ter_dev.npz'); ter={k:z[k] for k in z.files}; icf=ice_fn(ter); bg=bg_points(ter,cx,cy,half)
c0=np.array(pyproj.Transformer.from_crs(4326,epsg,always_xy=True).transform(8.040,46.402)); g=np.arange(-1500,1501,150.); X,Y=np.meshgrid(c0[0]+g,c0[1]-g); pts=np.c_[X.ravel(),Y.ravel()]
S_=[p[None] for p in pts]
for sensor in ['LC08','S2']:
    E,L=res[sensor]; f=lambda s:f"{CACHE}/img/dev/{sensor}_{s['date']}_{BAND[sensor]}"; V=[]
    for a in E:
        for b in L:
            dT=yr(b['date'])-yr(a['date'])
            if dT<1: continue
            A,MA=prep(f(a),sensor,icf);B,MB=prep(f(b),sensor,icf);m=json.load(open(f(a)+'.json')); P=np.vstack([pts,bg]); dx,dy,cc,vf=track(np.asarray(A),np.asarray(B),np.asarray(MA),np.asarray(MB),np.floor((P[:,0]-m['x0'])/m['res']),np.floor((m['y0']-P[:,1])/m['res']),WIN[sensor],R=6,minfrac=.4)
            ok=cc>.4; n=len(pts); near=(((P-c0)**2).sum(1)<4000**2)&ok; near[:n]=False; r=m['res']; V.append(np.where(ok[:n],np.hypot(dx[:n]*r-np.median(dx[near]*r),dy[:n]*r-np.median(dy[near]*r))/dT,np.nan))
    v=np.nanmedian(V,0).reshape(X.shape); print(sensor,'speed m/yr (rows N to S, 150 m)'); print('\n'.join(' '.join('  . ' if not np.isfinite(q) else '%4.1f'%q for q in r) for r in v))
