"""Regression test: rebuild the Nepal window of track insar with the new code; that track reported 27 downslope and 7 reversed clusters (5 km disc kept out of the reference, as there)."""
import sys,time,os,gc; sys.path.insert(0,'./work/fvc/code'); from fv_lib import *
import rasterio,geopandas as gpd; from rasterio.features import rasterize; from concurrent.futures import ThreadPoolExecutor
CA='/root/claude-science-work/claude-042486f3/.cache'; z=np.load(CA+'/geom.npz'); G={k:z[k] for k in ('dem','slope','scar')}; T0=rasterio.Affine(*z['tr'])
rgi=gpd.read_file('zip://'+CA+'/rgi15.zip',bbox=(85.2,28.0,85.85,28.6)); G['glac']=rasterize(rgi.geometry,(360,410),transform=T0).astype(bool)
Yg,Xg=np.mgrid[0:360,0:410]; c0,r0=~T0*(85.527,28.288); blank=np.hypot((Xg+.5-c0)*98.,(Yg+.5-r0)*110.8)/1000<5
S=Proc(G,98.0,110.8,~blank); A={};C={};geo={}
for f in ('121D_06267_131313','019D_06217_131313','085A_06253_131313'):
    t=time.time(); P=sorted(p[:-4] for p in os.listdir(f'{CA}/ifg/{f}') if 'tmp' not in p); P=[p for p in P if days(p)<=96 or 300<=days(p)<=430]
    u=np.zeros((len(P),360,410),'f4'); c=np.zeros((len(P),360,410),'u1')
    def one(i): q=np.load(f'{CA}/ifg/{f}/{P[i]}.npz'); u[i]=q['unw']; c[i]=q['cc']
    with ThreadPoolExecutor(2) as ex: list(ex.map(one,range(len(P))))
    t1=time.time(); u,c,ok,P,s1=S.prep(u,c,P); t2=time.time(); ok,bf,nl=S.loop_mask(u,ok,P); t3=time.time(); M=S.frame_maps(u,ok,c,P,D(P[-1][9:])); t4=time.time()
    A[f]=M['A'];C[f]=M['C']; geo[f]=((z[f+'_lay']<.5)&(z[f+'_sha']<.5),z[f+'_sens']); print(f,len(P),'loops',nl,'bad',round(bf,3),'sigc',M['A']['sigc'],M['C']['sigc'],'load/prep/loop/maps s',[round(x) for x in (t1-t,t2-t1,t3-t2,t4-t3)],flush=True); del u,c,ok; gc.collect()
rA,sA,_=S.combine(A,geo); rC,sC,_=S.combine(C,geo); 
for s in (1,-1): lab,n=flag(rA,sA,rC,sC,G['slope'],s); print('sign',s,'clusters',n,'touching scar',((lab>0)&(G['scar']>.5)).sum())
q=G['scar']>.5; print('scar mean rate',np.nanmean(rA[q]),'median sigma',np.nanmedian(sA[q]),'measurable',np.isfinite(rA)[q].sum(),q.sum())
