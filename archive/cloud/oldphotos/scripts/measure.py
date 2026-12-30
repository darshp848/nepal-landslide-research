"""Measure frozen slopes in frozen images and score them by the frozen rules."""
from pipeline import *
import shapely.affinity,sys
R_BOOT=300
def load(s): return json.load(open(f'{CACHE}/frozen_{s}.json'))
def slopes(F):
    poly=shapely.from_wkt(F['outline_wkt']); c=np.array(F['centroid']); z=np.load(f"{CACHE}/ter_{F['site']}.npz"); ter={k:z[k] for k in z.files}
    names=['CASE']+[f'like{i:03d}' for i in range(len(F['like']))]+[f'stable{i:03d}' for i in range(len(F['stable']))]+[f'steep{i:03d}' for i in range(len(F['steep_rock']))]
    cen=np.array([F['centroid']]+F['like']+F['stable']+F['steep_rock'])
    P0=poly_points(poly,F['chip_step']); pts=[];dirs=[]
    for e in cen:
        p=P0+(e-c); de,dn=np.nanmean(ter_at(ter,'de',p)),np.nanmean(ter_at(ter,'dn',p)); h=np.hypot(de,dn); dirs.append((de/h,dn/h)); pts.append(p)
    return poly,ter,np.array(names),cen,pts,np.array(dirs)
def run_window(s,win,unmask_ice=False):
    """returns dict of arrays: D (pairs x slopes x 6), dT, sensor, dates"""
    out=f"{CACHE}/D_{s}_{win}{'_noicemask' if unmask_ice else ''}.npz"
    if os.path.exists(out): z=np.load(out,allow_pickle=False); return {k:z[k] for k in z.files}
    F=load(s); poly,ter,names,cen,pts,dirs=slopes(F); icf=None if unmask_ice else ice_fn(ter)
    keep=shapely.unary_union([poly]+[shapely.box(0,0,1,1)]).buffer(500); bg=bg_points(ter,F['cx'],F['cy'],F['half'],exclude=keep)
    if not unmask_ice: pts=[p[ter_at(ter,'ice',p)==0] for p in pts]
    pts=[p if len(p) else np.zeros((1,2)) for p in pts]; D=[];dT=[];S_=[];A_=[];B_=[]
    for k,(E,L) in F['windows'].items():
        w,q=k.split('|')
        if w!=win: continue
        f=lambda i:f"{CACHE}/img/{s}/{q}_{i['date']}_{BAND[q]}"; al=[yr(i['date']) for i in E+L]; span=max(al)-min(al)
        for a in E:
            for b in L:
                t=yr(b['date'])-yr(a['date'])
                if t<max(.9,.3*span): continue
                D.append(measure_pair(f(a),f(b),q,icf,pts,bg,cen)); dT.append(t);S_.append(q);A_.append(a['date']);B_.append(b['date'])
        print(s,win,q,len(D),time.strftime('%H:%M:%S'),flush=True)
        for i in E+L:
            for e in ('_ln.npy','_ln.m.npy'):
                p=f(i)+e
                if s!='langtang_2026' and os.path.exists(p) and win!='CH': os.remove(p)
    if not D: return None
    r=dict(D=np.stack(D),dT=np.array(dT),sensor=np.array(S_),a=np.array(A_),b=np.array(B_),names=names,dirs=dirs); np.savez_compressed(out,**r); return r
def score(r,ref='like',sel=None):
    """speeds (m/yr, downslope) by the frozen estimator, their rank among like slopes, and image-resampled range for the case"""
    k=np.ones(len(r['dT']),bool) if sel is None else sel; D,dT=r['D'][k].astype(float),r['dT'][k]; n=r['names']; R=np.where([x.startswith(ref) for x in n])[0]
    if k.sum()<4: return None
    v,sg=slope_speed(D,dT,R,r['dirs']); like=v[R]; like=like[np.isfinite(like)]; st=v[[x.startswith('stable') for x in n]]; st=st[np.isfinite(st)]
    if len(like)<10: return None
    Dc=D[:,:1]; w=np.where(np.isfinite(sg)&(sg>0),dT/np.maximum(sg,1e-3),0); d=Dc[:,0,0]*r['dirs'][0,0]+Dc[:,0,1]*r['dirs'][0,1]; ok=np.isfinite(d)&(w>0); rng=np.random.default_rng(0); im=np.array([f'{s}{x}' for s,x in zip(r['sensor'][k],r['a'][k])]); im2=np.array([f'{s}{x}' for s,x in zip(r['sensor'][k],r['b'][k])]); U=np.unique(np.r_[im,im2]); bs=[]
    if ok.sum()>=4:
        for _ in range(R_BOOT):
            c=dict(zip(*np.unique(rng.choice(U,len(U)),return_counts=True))); m=np.array([c.get(x,0)*c.get(y,0) for x,y in zip(im,im2)])*w; o=ok&(m>0)
            if o.sum()>=3: bs.append(wmedian(d[o]/dT[o],m[o]))
    p95=float(np.percentile(like,95)); lod=max(p95-float(np.median(like)),float(np.percentile(abs(st),95)) if len(st)>=10 else 0)
    vec=[wmedian(Dc[ok,0,j]/dT[ok],w[ok]) if ok.sum()>=4 else np.nan for j in (0,1)]
    return dict(v=float(v[0]),lo=float(np.percentile(bs,5)) if len(bs)>50 else np.nan,hi=float(np.percentile(bs,95)) if len(bs)>50 else np.nan,east=float(vec[0]),north=float(vec[1]),like_n=len(like),like_median=float(np.median(like)),like_p95=p95,like_p5=float(np.percentile(like,5)),percentile=float((like<v[0]).mean()*100) if np.isfinite(v[0]) else np.nan,stable_n=len(st),stable_sd=float(1.4826*np.median(abs(st-np.median(st)))) if len(st) else np.nan,stable_absp95=float(np.percentile(abs(st),95)) if len(st) else np.nan,smallest_visible=lod,pairs=int(k.sum()),case_pairs=int(ok.sum()),mean_years=float(dT.mean()),case_chip_share=float(np.nanmean(D[:,0,2])),above95=bool(v[0]>p95),speeds=v.tolist())
