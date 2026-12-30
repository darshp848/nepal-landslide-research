"""One command: scan a new 0.4 x 0.4 degree window for slopes that ARE MOVING.

  python score_area.py --frame 019D_06217_131313 --lon 85.527 --lat 28.288 --start 20180101 --end 20191231 --out out/langtang

Downloads LiCSAR + ESA WorldCover, runs the frozen trees, and sets its threshold from the area's own SIGN-REVERSED stack (default 1 false find per 100 km2).
Writes <out>_finds.csv, <out>_map.tif (band 1: 0 no motion seen, 1 moving candidate, 2 CANNOT SEE, 255 masked; band 2: score; band 3: chance of seeing a 10 cm/yr, 0.5 km2 mover) and <out>.png.
It does NOT predict collapse. A find means "looks like steady or seasonal downslope motion"; expect false finds; "no motion seen" is not "safe"."""
import os,sys,json,argparse,numpy as np,pandas as pd,lightgbm as lgb
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H); import mlcore as m, download as dl, rasterio
from rasterio.windows import from_bounds
from rasterio.transform import from_origin
# only needed behind a proxy with its own certificate: set MLSCAN_CA to that bundle
CA=[p for p in (os.environ.get('MLSCAN_CA'),'/root/.ccr/ca-bundle.crt') if p and os.path.exists(p)]
def worldcover(x,y,o):
    a=np.zeros((4800,4800),'u1'); bb=(x-.2,y-.2,x+.2,y+.2)
    with rasterio.Env(**({'CURL_CA_BUNDLE':CA[0],'SSL_CERT_FILE':CA[0],'GDAL_HTTP_CAPATH':'/etc/ssl/certs'} if CA else {}),GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR'):
        for la in {int(np.floor(v/3)*3) for v in (bb[1],bb[3])}:
            for lo in {int(np.floor(v/3)*3) for v in (bb[0],bb[2])}:
                t=f"{'N' if la>=0 else 'S'}{abs(la):02d}{'E' if lo>=0 else 'W'}{abs(lo):03d}"
                with rasterio.open(f'/vsicurl/https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_{t}_Map.tif') as d: a=np.maximum(a,d.read(1,window=from_bounds(*bb,d.transform).round_offsets().round_lengths(),boundless=True,fill_value=0)[:4800,:4800])
    fr=lambda k:(a==k).reshape(400,12,400,12).mean((1,3)).astype('f4'); np.savez_compressed(o,tree=fr(10),ice=fr(70),water=fr(80))
def see(C,sens,coh):
    s=C['see']; se=np.minimum(abs(sens),1); la,lr=np.log(s['ref_area']),np.log(s['ref_rate']); X=np.stack([se,coh,np.full(se.shape,la),np.full(se.shape,lr),se*lr],-1); return 1/(1+np.exp(-(((X-s['mu'])/s['sd'])@np.array(s['coef'])+s['b'])))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); [p.add_argument('--'+k,required=True) for k in('frame','start','end','out')]; p.add_argument('--lon',type=float,required=True); p.add_argument('--lat',type=float,required=True); p.add_argument('--false-per-100km2',type=float,default=1.); p.add_argument('--cache',default='mlscan_cache'); p.add_argument('--model',default=os.path.join(H,'..','model')); A=p.parse_args()
    n=f'{A.frame}_{A.lon:.3f}_{A.lat:.3f}_{A.start}_{A.end}'; D=f'{A.cache}/{n}'; dl.region(n,dict(frame=A.frame,c=(A.lon,A.lat),period=(A.start,A.end)),A.cache)
    if not os.path.exists(D+'/wc.npz'): worldcover(A.lon,A.lat,D+'/wc.npz')
    R=m.Region(D,want_u=False); C=json.load(open(A.model+'/mlscan_config.json')); B=lgb.Booster(model_file=A.model+'/mlscan_trees.txt')
    if len(R.pairs)<60: sys.exit(f'Only {len(R.pairs)} usable pairs: too few, the model was trained on 118-170.')
    def run(sign):
        F=m.features(R,sign*R.w,R.c); o=np.full((400,400),-9e9,'f4'); q=R.ok; o[q]=B.predict(np.stack([F[k][q] for k in C['features']],1),num_threads=2); return o,F
    rev,_=run(-1); thr=m.thr_for(rev,R.ok,R.km2,A.false_per_100km2); sc,F=run(1); l,k=m.clusters(R.ok&(sc>=thr)); _,k0=m.clusters(R.ok&(rev>=thr)); coh=R.c[R.dt<=24.5/365.25].mean(0); ps=see(C,R.sens,coh); blind=R.ok&((ps<C['see']['cut'])|R.layover|R.shadow)
    cls=np.where(~R.ok,255,np.where(l>0,1,np.where(blind,2,0))).astype('u1'); c=C['conf']; rows=[]
    for i,s in enumerate(m.ndi.find_objects(l),1):
        z=l[s]==i; ys,xs=np.nonzero(z); ys=ys+s[0].start; xs=xs+s[1].start; pm=float(np.clip(sc[ys,xs].max(),1e-4,1-1e-4)); cf=1/(1+np.exp(-(c['coef'][0]*np.log(pm/(1-pm))+c['coef'][1]*np.log(len(ys))+c['b']))); rows.append(dict(id=i,lon=round(R.bb[0]+(xs.mean()+.5)*.001,4),lat=round(R.bb[3]-(ys.mean()+.5)*.001,4),area_km2=round(len(ys)*R.px*R.py/1e6,3),score=round(pm,3),confidence_moving=round(float(cf),2),stack_rate_los_cm_yr=round(float(np.median(F['r_S'][ys,xs])),1),slope_deg=round(float(R.slope[ys,xs].mean()),0),elev_m=round(float(R.h[ys,xs].mean())),coherence=round(float(coh[ys,xs].mean()),2)))
    T=pd.DataFrame(rows,columns=['id','lon','lat','area_km2','score','confidence_moving','stack_rate_los_cm_yr','slope_deg','elev_m','coherence']).sort_values('confidence_moving',ascending=False); os.makedirs(os.path.dirname(os.path.abspath(A.out)),exist_ok=True); T.to_csv(A.out+'_finds.csv',index=False)
    with rasterio.open(A.out+'_map.tif','w',driver='GTiff',height=400,width=400,count=3,dtype='float32',crs='EPSG:4326',transform=from_origin(R.bb[0],R.bb[3],.001,.001),compress='deflate') as d: d.write(cls.astype('f4'),1); d.write(np.where(R.ok,sc,np.nan).astype('f4'),2); d.write(np.where(R.ok,ps,np.nan).astype('f4'),3)
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    from matplotlib.patches import Patch
    fig,ax=plt.subplots(figsize=(6,5.6),layout='constrained'); e=[R.bb[0],R.bb[2],R.bb[1],R.bb[3]]; gy,gx=np.gradient(R.h); ax.imshow(np.clip(.6-(gx-gy)/300,0,1),cmap='gray',extent=e,vmin=0,vmax=1.2,aspect=1/np.cos(np.radians(A.lat))); im=np.zeros((400,400,4)); im[cls==2]=(.45,.45,.75,.45); im[cls==255]=(1,1,1,.55); im[cls==1]=(.85,.33,0,1); ax.imshow(im,extent=e,aspect=1/np.cos(np.radians(A.lat))); ax.set(xlabel='Longitude (deg)',ylabel='Latitude (deg)',title='Slopes that look like they are moving (not a collapse forecast)'); ax.legend(handles=[Patch(color=(.85,.33,0),label='moving candidate'),Patch(color=(.45,.45,.75,.6),label='cannot see'),Patch(fc=(.95,.95,.95),ec='.5',label='masked: gentle, ice, water')],loc='upper center',bbox_to_anchor=(.5,-.12),ncols=3,frameon=False,fontsize=8); fig.savefig(A.out+'.png',dpi=160)
    print(f'{len(R.pairs)} pairs, {R.km2:.0f} km2 searched, {k} candidates against {k0} in the sign-reversed stack; cannot see {100*blind.sum()/R.ok.sum():.0f} % of searched ground; threshold {thr:.3f}')
