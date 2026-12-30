"""Known-shift test: move a real later image by a known amount and ask how much of it is recovered against a real earlier image."""
from pipeline import *
SHIFTS=[.1,.2,.5,1.]; TOL={.1:.03,.2:.03,.5:.05,1.:.05}
def known_shift(sa,sb,sensor,icf,pts,tag):
    """returns rows: shift px, axis, median recovered px, spread, n (shifted minus unshifted, same patches, two real dates)"""
    a=np.load(sb+'.npy'); m=json.load(open(sb+'.json')); X=np.floor((pts[:,0]-m['x0'])/m['res']); Y=np.floor((m['y0']-pts[:,1])/m['res']); A,MA=map(np.asarray,prep(sa,sensor,icf))
    def run(img):
        t=f'{CACHE}/tmp_{tag}'
        for e in ('_ln.npy','_ln.m.npy'):
            if os.path.exists(t+e): os.remove(t+e)
        np.save(t+'.npy',img); json.dump(m,open(t+'.json','w')); B,MB=map(np.asarray,prep(t,sensor,icf)); return track(A,B,MA,MB,X,Y,WIN[sensor])
    b0=run(a); out=[]
    for d in SHIFTS:
        for ax in (0,1):
            sx,sy=(d,0) if ax==0 else (0,d); M=np.float32([[1,0,sx],[0,1,sy]]); f=a.astype(np.float32); w=cv2.warpAffine(f,M,(a.shape[1],a.shape[0]),flags=cv2.INTER_LANCZOS4)
            bad=cv2.dilate((a==0).astype(np.uint8),np.ones((9,9),np.uint8)); top=255 if a.dtype==np.uint8 else 65535; w=np.where(bad>0,0,np.clip(np.rint(w),1,top)).astype(a.dtype)
            b=run(w); ok=(b[2]>=CCMIN)&(b0[2]>=CCMIN); r=(b[ax]-b0[ax])[ok]; o=(b[1-ax]-b0[1-ax])[ok]
            out.append(dict(sensor=sensor,shift_px=d,axis='xy'[ax],recovered_px=float(np.median(r)),spread_px=float(1.4826*np.median(abs(r-np.median(r)))),other_axis_px=float(np.median(o)),n=int(ok.sum()),passed=bool(abs(np.median(r)-d)<=TOL[d])))
    return out
if __name__=='__main__':
    import pickle
    res,epsg,cx,cy,half=pickle.load(open(CACHE+'/dev.pkl','rb')); z=np.load(CACHE+'/ter_dev.npz'); ter={k:z[k] for k in z.files}; icf=ice_fn(ter); bg=bg_points(ter,cx,cy,half,step=400,maxslope=60)
    for s in ['LC08','LE07','LT05','S2']:
        E,L=res[s]; f=lambda q:f"{CACHE}/img/dev/{s}_{q['date']}_{BAND[s]}"
        for r in known_shift(f(E[0]),f(L[0]),s,icf,bg,'dev'): print(r,flush=True)
