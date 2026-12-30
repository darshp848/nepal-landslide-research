"""Cells run in the session, in order (figures and follow-up checks; includes failed attempts). Reference copy, not meant to run top to bottom."""

import os, requests, zarr, rasterio, cv2, sys
print(os.getcwd(), os.environ.get("CS_WORKDIR"), sys.version, zarr.__version__, os.cpu_count())
print({k:v for k,v in os.environ.items() if 'PROXY' in k.upper() or 'CA' in k.upper()[:12]}.keys())
for u in ["https://earth-search.aws.element84.com/v1","https://sentinel-cogs.s3.us-west-2.amazonaws.com/","https://planetarycomputer.microsoft.com/api/stac/v1","https://its-live-data.s3.amazonaws.com/datacubes/v2-updated-october2024/N20E080/ITS_LIVE_vel_EPSG32645_G0120_X350000_Y3150000.zarr/.zattrs","https://copernicus-dem-30m.s3.amazonaws.com/readme.html","https://landsateuwest.blob.core.windows.net/"]:
    try: print(u, requests.get(u,timeout=25).status_code)
    except Exception as e: print(u, repr(e)[:200])
print(os.path.exists('./work/packet/code/common.py'))

# %% ------------------------------------------------
import sys; sys.path.insert(0,'./work/work/scripts')
import ol, numpy as np
from collections import Counter
C=ol.catalogue(); U=ol.unique_rows()
print(len(C), len(U), U[0]['t'], U[-1]['t'])
print(Counter(ol.orbit(r) for r in U)); 
for y in range(2015,2027): 
    q=[r for r in U if r['t'].startswith(str(y))]; print(y,len(q),dict(Counter((r['plat'],ol.orbit(r)) for r in q)))
print(Counter((r['baseline'],r['off']) for r in U))
for r in U:
    if '2026-06-01'<=r['t']<'2026-10-30': print(r['t'][:16],r['plat'],ol.orbit(r),r['cloud'] and round(r['cloud']),'sunel',round(r['sunel'] or -1),'az',round(r['sunaz'] or -1),'nod',r['nodata'])
d=ol.dem_on(ol.WIDE); print(d.shape, np.nanmin(d), np.nanmax(d), np.isnan(d).sum())

# %% ------------------------------------------------
import os,requests,json,time
def pcs(body):
    out=[];url="https://planetarycomputer.microsoft.com/api/stac/v1/search"
    while True:
        for k in range(6):
            r=requests.post(url,json=body,timeout=90)
            if r.ok: break
            print(r.status_code,r.text[:150]); time.sleep(4*2**k)
        j=r.json(); out+=j['features']; n=[l for l in j.get('links',[]) if l['rel']=='next']
        if not n: return out
        body=n[0].get('body',body); 
F=[]
for a,b in (("2015-07-01","2016-06-30"),("2016-07-01","2016-12-31"),("2017-01-01","2017-06-30")):
    F+=pcs({"collections":["sentinel-2-l2a"],"datetime":f"{a}T00:00:00Z/{b}T23:59:59Z","limit":100,"query":{"s2:mgrs_tile":{"eq":"45RUM"}}})
for f in F: print(f['id'],round(f['properties']['eo:cloud_cover']),f['properties'].get('s2:nodata_pixel_percentage'))
print(os.environ.get('CURL_CA_BUNDLE'),os.environ.get('GDAL_CURL_CA_BUNDLE'))
import rasterio
for ca in (None,'/x'):
    e=dict(ol.ENV); 
    if ca: e['CURL_CA_BUNDLE']=os.environ['CURL_CA_BUNDLE']
    try:
        with rasterio.Env(**e), rasterio.open(U[100]['href']['nir']) as d: print(ca,d.profile)
    except Exception as x: print(ca,str(x)[:100])

# %% ------------------------------------------------
import subprocess,sys,os
os.makedirs('./work/work/logs',exist_ok=True)
S='./work/work/scripts'; L='./work/work/logs'
print(sys.executable)
r=subprocess.run([sys.executable,f'{S}/fetch_wide.py'],stdout=open(f'{L}/fetch_wide.log','w'),stderr=subprocess.STDOUT,cwd=S); print(r.returncode)

# %% ------------------------------------------------
import subprocess,sys,os
S='./work/work/scripts'; L='./work/work/logs'
r=subprocess.run([sys.executable,f'{S}/fetch_wide.py'],stdout=open(f'{L}/fetch_wide.log','w'),stderr=subprocess.STDOUT,cwd=S); print(r.returncode)

# %% ------------------------------------------------
import os,sys
sys.path.insert(0,'./work/work/scripts')
import ol, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
try:  # load Claude Science's figure helpers
    exec(open(os.environ["CS_PLUGINS"] + "/claude-science/skills/sci-core-figure-style/kernel.py", "rb").read())
except (KeyError, OSError):
    print("figure helpers not loaded")
CK=ol.DATA+'/look'; os.makedirs(CK,exist_ok=True)
R=ol.unique_rows()
def pick(date,plat=None,orb=None): return [r for r in R if r['t'].startswith(date) and (plat is None or r['plat'].endswith(plat)) and (orb is None or ol.orbit(r)==orb)][0]
def chips(rows,b,bands=('red','green','blue'),res=10):
    a=ol.pmap(lambda q: ol.read(q[0]['href'][q[1]],b,res),[(r,c) for r in rows for c in bands]); n=len(bands)
    return [a[i*n:i*n+n] for i in range(len(rows))]
Z=ol.zones(); 
def show(rows,b,fn,nc=2,top=7000,out=True,dem=True,w=10,dpi=75):
    im=chips(rows,b); ext=[b[0]/1e3,b[2]/1e3,b[1]/1e3,b[3]/1e3]; nr=-(-len(rows)//nc); asp=(b[3]-b[1])/(b[2]-b[0])
    fig,ax=plt.subplots(nr,nc,figsize=(w*nc,w*asp*nr+.5*nr),squeeze=False); d=ol.dem_on(b)
    for a,r,c in zip(ax.flat,rows,im):
        a.imshow(ol.rgb(*c,top=top),extent=ext,interpolation='bicubic'); a.set_title(f"{r['t'][:16]} {r['plat'][-2:]} R{ol.orbit(r)} cloud {r['cloud']:.0f}")
        if dem: a.contour(d,levels=np.arange(3600,6800,100),extent=ext,origin='upper',colors='yellow',linewidths=.3)
        if out:
            for z,col in (('scar','r'),('path','orange')): x,y=Z[z].exterior.xy; a.plot(np.array(x)/1e3,np.array(y)/1e3,color=col,lw=1)
        a.set_xticks(np.arange(np.ceil(ext[0]*5)/5,ext[1],.2)); a.set_yticks(np.arange(np.ceil(ext[2]*5)/5,ext[3],.2)); a.grid(alpha=.2)
    plt.tight_layout(); plt.savefig(f'{CK}/{fn}.png',dpi=dpi); plt.close(fig)
SRC=(353800,3129000,356800,3131200)
show([pick('2025-10-26' if any(r['t'].startswith('2025-10-26') for r in R) else '2025-10-'),pick('2026-08-12',orb=119),pick('2026-10-01'),pick('2026-10-21')],SRC,'outline')

# %% ------------------------------------------------
plt.close('all')
import importlib; importlib.reload(ol); ol.ENV['VSI_CURL_CLEAR']='1'
import os
if os.path.exists('figures/4-1-fgr93k.png'): os.remove('figures/4-1-fgr93k.png')
show([pick('2025-10-26'),pick('2026-08-12',orb=119),pick('2026-10-01'),pick('2026-10-21')],SRC,'outline'); print('ok')

# %% ------------------------------------------------
Z1=(354700,3129400,356200,3130800)
show([pick('2026-08-12',orb=119),pick('2026-08-24',orb=119),pick('2026-08-24',orb=76),pick('2025-08-22') if any(r['t'].startswith('2025-08-22') for r in R) else pick('2025-08-')],Z1,'aug',top=5000)
c=[(r['t'][:10],r['plat'][-2:],ol.orbit(r),round(r['cloud'])) for r in R if r['t'][5:7] in('07','08','09') and r['cloud']<45]; print(c)

# %% ------------------------------------------------
import subprocess,sys,os
S='./work/work/scripts'; L='./work/work/logs'
r=subprocess.run([sys.executable,f'{S}/itslive.py'],stdout=open(f'{L}/itslive.log','w'),stderr=subprocess.STDOUT,cwd=S); print(r.returncode)

# %% ------------------------------------------------
import track, importlib; importlib.reload(track); import glob
from zones import ZONES
from scipy import ndimage as ndi
D=ol.DATA+'/wide'
f=lambda s: glob.glob(f'{D}/{s}*.npz')
nir,scl,t,i=track.load(f('2026-08-12')[0]); A=track.hp(nir)
# synthetic test: known sub-pixel shifts with independent noise, using the high-res structure of a real image
rng=np.random.default_rng(0); js=rng.integers(200,1100,800); is_=rng.integers(200,1400,800)
for sx,sy in ((0.05,0),(0.1,0.1),(0.3,0),(0.5,0.5),(1.3,-0.7),(4.4,2.2)):
    B=ndi.shift(nir.astype('f4'),(-sy,sx),order=3); B=track.hp(B*(1+rng.normal(0,.01,B.shape)))
    e,n,c=track.shift(A,B,js,is_); print((sx*10,sy*10),'median',np.median(e).round(2),np.median(n).round(2),'mad',(1.4826*np.median(abs(e-np.median(e)))).round(2),'corr',np.median(c).round(2))

# %% ------------------------------------------------
importlib.reload(track); import time
for sx,sy in ((0.05,0),(0.1,0.1),(0.3,0),(0.5,0.5),(1.3,-0.7),(4.4,2.2)):
    B=ndi.shift(nir.astype('f4'),(-sy,sx),order=3); B=track.hp(B*(1+rng.normal(0,.02,B.shape))); t0=time.time()
    e,n,c=track.shift(A,B,js,is_); print((sx*10,sy*10),'median',np.median(e).round(2),np.median(n).round(2),'mad',(1.4826*np.median(abs(e-np.median(e)))).round(2),'corr',np.median(c).round(2),round(time.time()-t0,2),'s')

# %% ------------------------------------------------
import controls_s2; importlib.reload(controls_s2)
o=controls_s2.build(); print({k:len(v) for k,v in o.items()}); P=controls_s2.centres(); print({k:len(v) for k,v in P.items()})
from collections import Counter
W0=sorted(glob.glob(D+'/*.npz')); print(len(W0), W0[0][-25:], W0[-1][-25:])

# %% ------------------------------------------------
import pairs; importlib.reload(pairs); import pandas as pd
F={os.path.basename(x)[:-4]:x for x in W0}
fmt=lambda r:{k:(round(float(v),2) if isinstance(v,(float,np.floating)) else v) for k,v in r.items()}
K,(e2,n2,c)=pairs.run(F['2026-08-12_2c_119'],F['2026-08-24_2a_119'],full=True)
print({k:v for k,v in K.items() if k!='z'}); print({k:K['z'][k] for k in ZONES})
print('T2 rock',fmt(pairs.rank_test(K,'rock','R'))); print('T2 ice_front',fmt(pairs.rank_test(K,'ice_front','I'))); print('ice_above',fmt(pairs.rank_test(K,'ice_above','I')))
print('gully',fmt(pairs.rank_test(K,'gully','R'))); print('apron',fmt(pairs.rank_test(K,'apron','R')))

# %% ------------------------------------------------
z=np.load(ol.DATA+'/itslive.npz',allow_pickle=False); print(z['units'], z['mid'][:3], z['mid'].min(), z['mid'].max(), z['gvx'].shape, z['rvx'].shape)
print(np.unique(z['sat'],return_counts=True)); print('target patch',z['pg'][0],'spur',z['pr'][0])

# %% ------------------------------------------------
import subprocess,sys,os
S='./work/work/scripts'; L='./work/work/logs'
r=subprocess.run([sys.executable,f'{S}/usable.py'],stdout=open(f'{L}/usable.log','w'),stderr=subprocess.STDOUT,cwd=S,env={**os.environ,'OMP_NUM_THREADS':'1'}); print(r.returncode)

# %% ------------------------------------------------
fig,ax=plt.subplots(1,2,figsize=(17,7.5)); B=ol.WIDE
nirA=track.load(F['2026-08-12_2c_119'])[0]; ext=[B[0]/1e3,B[2]/1e3,B[1]/1e3,B[3]/1e3]
X=B[0]/1e3+(pairs.IS+.5)/100; Y=B[3]/1e3-(pairs.JS+.5)/100
# dense map around the slope
jj,ii=np.mgrid[440:760:5,740:1010:5]; jj,ii=jj.ravel(),ii.ravel()
def dense(fa,fb):
    A,_,_=pairs.hp(fa);Bb,_,_=pairs.hp(fb); e,n,cc=track.shift(A,Bb,jj,ii)
    e0,n0,c0=track.shift(A,Bb,pairs.JS,pairs.IS); st=(pairs.LAB=='stable')&(c0>=.6)&(np.hypot(e0,n0)<40)
    pe,_=track.plane(pairs.E[st],pairs.N[st],e0[st]); pn,_=track.plane(pairs.E[st],pairs.N[st],n0[st]); G=np.c_[np.ones(len(jj)),(ii-pairs.IS.mean())/800,(jj-pairs.JS.mean())/650]
    return e-G@pe,n-G@pn,cc
e,n,cc=dense(F['2026-08-12_2c_119'],F['2026-08-24_2a_119']); ok=cc>.6
a=ax[0]; a.imshow(np.clip(nirA/6000.,0,1),extent=ext,cmap='gray'); x=B[0]/1e3+(ii+.5)/100; y=B[3]/1e3-(jj+.5)/100
q=a.quiver(x[ok],y[ok],e[ok],n[ok],np.hypot(e,n)[ok],cmap='turbo',scale=60,clim=(0,5),width=.0025); plt.colorbar(q,ax=a,label='m in 12 days')
for z in ZONES.values(): px,py=z.exterior.xy; a.plot(np.array(px)/1e3,np.array(py)/1e3,'w',lw=.8)
a.set_xlim(354.5,357); a.set_ylim(3128.9,3131.5)
a=ax[1]; a.imshow(np.clip(nirA/6000.,0,1),extent=ext,cmap='gray'); v=[(k,K['z'][k]) for k in K['z'] if k[0] in 'RI' and k[1:].isdigit() and K['z'][k][0] is not None]
C=json.load(open(ol.DATA+'/controls_s2.json')) if 'json' in globals() else __import__('json').load(open(ol.DATA+'/controls_s2.json')); pos={c_['id']:(c_['x']/1e3,c_['y']/1e3) for k in C for c_ in C[k]}
q=a.quiver([pos[k][0] for k,_ in v],[pos[k][1] for k,_ in v],[w[0] for _,w in v],[w[1] for _,w in v],[k[0]=='I' for k,_ in v],cmap='cool',scale=60,width=.003); a.set_title('controls (rock cyan, ice pink)')
plt.savefig(CK+'/key.png',dpi=75,bbox_inches='tight'); plt.close(fig)

# %% ------------------------------------------------
import subprocess
r=subprocess.run([sys.executable,'./work/work/scripts/itslive_test.py'],capture_output=True,text=True); print(r.stdout[-6000:],r.stderr[-1500:])

# %% ------------------------------------------------
r=subprocess.run([sys.executable,'./work/work/scripts/itslive_fast.py'],capture_output=True,text=True); print(r.stdout[-6000:],r.stderr[-1500:]); open('./work/work/logs/fast.log','w').write(r.stdout)

# %% ------------------------------------------------
r=subprocess.run([sys.executable,'./work/work/scripts/itslive_gap.py'],capture_output=True,text=True); print(r.stdout[-6000:],r.stderr[-1500:])

# %% ------------------------------------------------
u=pd.read_csv(ol.DATA+'/usable.csv'); u['d']=pd.to_datetime(u.t.str[:10]); u['m']=u.d.dt.month; u['y']=u.d.dt.year
g=u[(u.nodata<.05)&(u.d<'2026-08-26')]
print(len(g), 'usable',g.usable.mean().round(3)); s=g[g.m.isin([6,7,8,9])]
print(pd.crosstab(s.usable, pd.cut(s.scl_cloud,[-1,.05,.3,.9,1.01])))
print(s.groupby(['y','m']).usable.agg(['sum','count']).unstack().to_string())
print(u[(u.d>='2026-06-01')&(u.d<'2026-10-05')][['f','cloud','scl_cloud','scl_shadow','corr','usable']].round(2).to_string())
rng=np.random.default_rng(1); q=pd.concat([s[(s['corr']>a)&(s['corr']<=b)].sample(12,random_state=1) for a,b in ((-1,.35),(.35,.5),(.5,.65),(.65,1))]); 
fig,ax=plt.subplots(6,8,figsize=(20,15.5))
for a,(_,r) in zip(ax.T.flat if False else ax.flat,q.iterrows()):
    im=np.load(D+'/'+r.f)['nir'][500:730,760:960].astype('f4'); lo,hi=np.percentile(im,[2,98]); a.imshow(np.clip((im-lo)/(hi-lo+1),0,1),cmap='gray'); a.set_title(f"{r.f[:10]} c{r['corr']:.2f} s{r.scl_cloud*100:.0f}",fontsize=11); a.axis('off')
plt.tight_layout(); plt.savefig(CK+'/vis.png',dpi=65); plt.close(fig)

# %% ------------------------------------------------
import subprocess,sys,os
S='./work/work/scripts'; L='./work/work/logs'
r=subprocess.run([sys.executable,f'{S}/run_pairs.py'],stdout=open(f'{L}/pairs.log','w'),stderr=subprocess.STDOUT,cwd=S,env={**os.environ,'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'}); print(r.returncode)

# %% ------------------------------------------------
import subprocess,sys,os
S='./work/work/scripts'; L='./work/work/logs'
r=subprocess.run([sys.executable,f'{S}/fetch_more.py'],stdout=open(f'{L}/more.log','w'),stderr=subprocess.STDOUT,cwd=S); print(r.returncode)

# %% ------------------------------------------------
LS=np.load(ol.DATA+'/landsat_face.npz'); lt=pd.to_datetime([s[:10] for s in LS['t']]); ch=LS['chips']; print(ch.shape, dict(Counter(LS['plat']))); 
m30=ol.mask(ol.zones()['scar'],ol.FACE,30)
qa=ch[:,5]; cl=((qa>>3)&1)|((qa>>4)&1)|((qa>>1)&1); cf=cl[:,m30].mean(1)
refl=lambda a: np.clip(a.astype('f4')*2.75e-5-.2,0,1.5)
print(pd.Series(cf<.1).groupby(lt.year).sum().to_dict())
G,S1=refl(ch[:,1]),refl(ch[:,4]); nd=(G-S1)/(G+S1+1e-3); sn=(nd>.4)[:,m30].mean(1)
L=pd.DataFrame(dict(k=range(len(lt)),d=lt,cf=cf,sn=sn,plat=LS['plat'])); L['y']=lt.year
b=L[(cf<.1)].sort_values('sn').groupby('y').head(1).sort_values('y'); print(b.to_string())
def lshow(ks,fn,nc=6):
    nr=-(-len(ks)//nc); fig,ax=plt.subplots(nr,nc,figsize=(3.6*nc,3*nr)); e=[ol.FACE[0]/1e3,ol.FACE[2]/1e3,ol.FACE[1]/1e3,ol.FACE[3]/1e3]
    for a in ax.flat: a.axis('off')
    for a,k in zip(ax.flat,ks):
        im=np.dstack([refl(ch[k,4])/.5,refl(ch[k,3])/.6,refl(ch[k,1])/.6]); a.imshow(np.clip(im,0,1)**.8,extent=e,interpolation='bicubic'); a.set_xlim(354.4,356.8); a.set_ylim(3129,3131.1)
        x,y=ol.zones()['scar'].exterior.xy; a.plot(np.array(x)/1e3,np.array(y)/1e3,'r',lw=.8); a.set_title(f"{str(lt[k])[:10]} {LS['plat'][k][-2:]}",fontsize=11)
    plt.tight_layout(); plt.savefig(f'{CK}/{fn}.png',dpi=62); plt.close(fig)
lshow(b.k.tolist(),'landsat')

# %% ------------------------------------------------
mr=ol.mask(ZONES['rock'],ol.FACE,30); ma=ol.mask(ZONES['ice_above'],ol.FACE,30); mf=ol.mask(ZONES['ice_front'],ol.FACE,30)
veg=ol.mask(ol.zones()['path'],ol.FACE,30)
L['rock_sn']=(nd>.4)[:,mr].mean(1); L['above_sn']=(nd>.3)[:,ma].mean(1); L['front_sn']=(nd>.3)[:,mf].mean(1); L['rockG']=G[:,mr].mean(1)
q=L[(L.rock_sn<.35)&(L.above_sn>.5)&(L.rockG<.35)].sort_values('d'); print(q.drop(columns=['y']).round(2).to_string())
lshow(q.k.tolist()[:42],'landsat2',7)

# %% ------------------------------------------------
import track32,time; importlib.reload(track32)
A,_,_=pairs.hp(F['2026-08-12_2c_119']); Bb,_,_=pairs.hp(F['2026-08-24_2a_119'])
t0=time.time(); r1=track.shift(A,Bb,pairs.JS,pairs.IS); t1=time.time(); r2=track32.shift(A,Bb,pairs.JS,pairs.IS); t2=time.time()
print(t1-t0,t2-t1,len(pairs.JS)); ok=r1[2]>.6; print('largest difference among valid windows',np.abs(r1[0]-r2[0])[ok].max(),np.percentile(np.abs(r1[0]-r2[0])[ok],99.5))
lshow(q.k.tolist()[42:],'landsat3',8)

# %% ------------------------------------------------
import subprocess,sys,os
S='./work/work/scripts'; L='./work/work/logs'
r=subprocess.run([sys.executable,f'{S}/run_pairs.py'],stdout=open(f'{L}/pairs.log','w'),stderr=subprocess.STDOUT,cwd=S,env={**os.environ,'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'}); print(r.returncode)

# %% ------------------------------------------------
Z2=np.load(ol.DATA+'/s2_face.npz'); st=pd.DataFrame(dict(k=range(len(Z2['id'])),id=Z2['id'],t=[s[:10] for s in Z2['t']],o=Z2['orbit'])).merge(u[['id','corr','scl_cloud','cloud']],on='id')
c=st[(st.t.str[5:]>='08-12')&(st.t.str[5:]<='10-05')].sort_values('t'); print(c[['k','t','o','corr','scl_cloud']].round(2).to_string())
def sshow(ks,fn,nc=6,top=6000,z=(slice(30,190),slice(180,390)),w=4.2,dpi=65):
    nr=-(-len(ks)//nc); fig,ax=plt.subplots(nr,nc,figsize=(w*nc,w*.82*nr),squeeze=False)
    for a in ax.flat:a.axis('off')
    for a,k in zip(ax.flat,ks): a.imshow(ol.rgb(*Z2['vis'][k][:3][:,z[0],z[1]],top=top),interpolation='bicubic'); a.set_title(f"{st.t[k]} R{st.o[k]} #{k}",fontsize=11)
    plt.tight_layout(); plt.savefig(f'{CK}/{fn}.png',dpi=dpi); plt.close(fig)
sshow(c.k.tolist(),'sept',8,w=3.4,dpi=60)

# %% ------------------------------------------------
V=Z2['vis']; SW=Z2['swir']; print(V.shape)
def big(ks,fn,b=(355000,3129450,356300,3130800),nc=3,top=5000,w=6,dpi=62):
    F0=ol.FACE; s=(slice(int((F0[3]-b[3])/10),int((F0[3]-b[1])/10)),slice(int((b[0]-F0[0])/10),int((b[2]-F0[0])/10))); e=[b[0]/1e3,b[2]/1e3,b[1]/1e3,b[3]/1e3]
    nr=-(-len(ks)//nc); fig,ax=plt.subplots(nr,nc,figsize=(w*nc,w*1.04*nr),squeeze=False)
    for a in ax.flat:a.axis('off')
    for a,k in zip(ax.flat,ks):
        im=V[k][:3][:,s[0],s[1]].astype('f4'); lo,hi=np.percentile(im,[1,97]); a.imshow(np.clip((np.moveaxis(im,0,-1)-lo)/(hi-lo),0,1)**.8,extent=e,interpolation='bicubic'); a.axis('on'); a.set_title(f"{st.t[k]} R{st.o[k]}",fontsize=12)
        x,y=ol.zones()['scar'].exterior.xy; a.plot(np.array(x)/1e3,np.array(y)/1e3,'r',lw=.6); a.set_xlim(e[0],e[1]); a.set_ylim(e[2],e[3])
    plt.tight_layout(); plt.savefig(f'{CK}/{fn}.png',dpi=dpi); plt.close(fig)
big([71,129,158,188,225,261],'crev76'); big([70,126,159,161,259,260],'crev119'); big([2,3,12],'d2016')

# %% ------------------------------------------------
r=subprocess.run([sys.executable,'./work/work/scripts/front.py'],capture_output=True,text=True); open('./work/work/logs/front.log','w').write(r.stdout+r.stderr[-1500:]+'\nEND')

# %% ------------------------------------------------
fr=pd.read_csv('./work/results/optical_front_and_rock.csv'); fr['y']=fr.t.str[:4].astype(int); q=fr[fr.ok&(fr.t<'2026-08-26')&(fr.t!='2016-08-31')]
b=q.sort_values('rock_km2',ascending=False).groupby(['sensor','y']).head(2).sort_values(['sensor','t']); print(b[['sensor','t','core_nd','above_nd','rock_km2','apron_ice_km2','spur_margin_NE','spur_tip_E','front_W_E']].to_string())
print(fr[(fr.t>'2026-05')][['sensor','t','ok','core_nd','above_nd','rock_km2','apron_ice_km2','spur_margin_NE','spur_tip_E','front_W_E']].to_string())

# %% ------------------------------------------------
r=subprocess.run([sys.executable,'./work/work/scripts/revisit.py'],capture_output=True,text=True); print(r.stdout[-6000:],r.stderr[-1500:])

# %% ------------------------------------------------
r=subprocess.run([sys.executable,'./work/work/scripts/analyse.py'],capture_output=True,text=True); open('./work/work/logs/analyse.log','w').write(r.stdout+r.stderr[-3000:]+'\nEND'); print(r.stdout[:9500]); print(r.stderr[-1500:])

# %% ------------------------------------------------
pd.set_option('display.width',220)
d=pd.read_csv(ol.DATA+'/displacements.csv'); lo=d[(d.kind=='long')&(d.b>='2026-07')]
r=lo[lo.patch=='rock'].copy(); C_=lo[(lo.cls=='rock')].dropna(subset=['e']).groupby(['a','b','orbit']).agg(ce=('e','median'),cn=('n','median'),n=('e','size'),p95=('len',lambda x: np.percentile(x,95)),sde=('e',lambda x:1.4826*np.median(abs(x-np.median(x)))),sdn=('n',lambda x:1.4826*np.median(abs(x-np.median(x))))).reset_index()
r=r.merge(C_,on=['a','b','orbit'],how='left'); print(r[['a','b','orbit','gap','e','n','len','valid','corr','ce','cn','n_y' if 'n_y' in r else 'p95','p95','sde','sdn']].round(2).to_string())
# rock motion of pairs ending Aug-Sep of every earlier year, same statistic (temporal placebo)
L=d[(d.kind=='long')]; out=[]
for y in range(2020,2027):
    for lab,(m0,m1) in {'Jul-Aug':('07','09'),'Sep-Nov':('09','12')}.items():
        q=L[(L.b>=f'{y}-{m0}')&(L.b<f'{y}-{m1}')]
        import analyse; t=analyse.test(q,'rock','rock',True,True,f'{y} {lab}'); out.append(t)
print(pd.DataFrame(out).round(2)[['test','pairs','e','n','length','azimuth','off_downslope','n_controls','ctl_median','ctl_p95','ctl_max','rank','claimed']].to_string())

# %% ------------------------------------------------
C_=C_.rename(columns={'n':'nctl'}); r=lo[lo.patch=='rock'].merge(C_,on=['a','b','orbit'],how='left')
r['rate']=r.len*365.25/r.gap
print(r[['a','b','orbit','gap','e','n','len','rate','valid','corr','ce','cn','p95','sde','sdn','nctl']].round(2).to_string())
import analyse; importlib.reload(analyse)
L=d[(d.kind=='long')]; out=[]
for y in range(2020,2027):
    for lab,(m0,m1) in {'Jul-Aug':('07','09'),'Sep-Nov':('09','12')}.items():
        q=L[(L.b>=f'{y}-{m0}')&(L.b<f'{y}-{m1}')]
        if len(q): out.append(analyse.test(q,'rock','rock',True,True,f'{y} {lab}'))
print(pd.DataFrame(out).round(2)[['test','pairs','e','n','length','azimuth','off_downslope','n_controls','ctl_median','ctl_p95','ctl_max','rank','claimed']].to_string())

# %% ------------------------------------------------
import subprocess,sys,os
S='./work/work/scripts'; L='./work/work/logs'
r=subprocess.run([sys.executable,f'{S}/dense.py'],stdout=open(f'{L}/dense.log','w'),stderr=subprocess.STDOUT,cwd=S,env={**os.environ,'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'}); print(r.returncode)

# %% ------------------------------------------------
# A1 from existing pairs: metres towards each end scene, pooled over start scenes >=300 d older, starts restricted to Aug-Sep
q=d[(d.kind=='long')&d.a.str[5:7].isin(['08','09'])&d.b.str[5:7].isin(['08','09'])]
rows=[]
for (b,o),g in q.groupby(['b','orbit']):
    t=g[g.patch=='rock'].dropna(subset=['e'])
    if len(t)<2: continue
    keys=set(t.a); g=g[g.a.isin(keys)].dropna(subset=['e']); m=g.groupby('patch')[['e','n']].median(); k=g.groupby('patch').size(); c=[p for p in m.index if p[0]=='R' and p[1:].isdigit() and k[p]>=max(2,len(t)/2)]
    if len(c)<10: continue
    Lc=np.hypot(m.e[c],m.n[c]); v=m.loc['rock']; l=np.hypot(v.e,v.n)
    # downslope component: along 281 deg for target, own aspect for controls
    asp=np.radians([analyse.ASP[p] for p in c]); dc=m.e[c].values*np.sin(asp)+m.n[c].values*np.cos(asp); a0=np.radians(281); dt=v.e*np.sin(a0)+v.n*np.cos(a0)
    rows.append(dict(end=b,orbit=o,starts=len(t),e=v.e,n=v.n,length=l,rank=int((Lc>l).sum())+1,n_ctl=len(c),p95=np.percentile(Lc,95),down=dt,down_rank=int((dc>dt).sum())+1,ctl_down_med=np.median(dc),ctl_down_p95=np.percentile(dc,95)))
A1=pd.DataFrame(rows); print(A1.round(2).to_string())

# %% ------------------------------------------------
Dn=np.load(ol.DATA+'/dense.npz'); da,db,De,Dnn=Dn['a'],Dn['b'],Dn['e'],Dn['n']; JG,IG=Dn['J'],Dn['I']; sh=JG.shape; print(De.shape, Counter(db))
De=De.reshape(-1,*sh); Dnn=Dnn.reshape(-1,*sh)
xg=ol.WIDE[0]/1e3+(IG+.5)/100; yg=ol.WIDE[3]/1e3-(JG+.5)/100
from shapely.geometry import Point; from shapely import contains_xy
zone_mask={k:contains_xy(z,xg*1e3,yg*1e3) for k,z in ZONES.items()}
rk=ZONES['rock']; inner=contains_xy(rk.buffer(-60),xg*1e3,yg*1e3)
from shapely.geometry import Polygon
out=Polygon([(355300,3129560),(355520,3129660),(355760,3129650),(355900,3129700),(356020,3129560),(355980,3129420),(355700,3129400),(355400,3129420)]).difference(ol.zones()['scar'].buffer(40))   # rock just south of the scar
om=contains_xy(out,xg*1e3,yg*1e3); near=contains_xy(Polygon([(354450,3130750),(354900,3130650),(355250,3130800),(355500,3130900),(355300,3131200),(354700,3131200)]),xg*1e3,yg*1e3)  # slope north of the scar
print({k:int(v.sum()) for k,v in dict(inner=inner,south=om,north=near,rock=zone_mask['rock']).items()})
ends=['2026-08-12_2c_119','2026-08-24_2a_119','2026-08-24_2b_076']+[x for x in ['2025-09-05_2a_076','2025-09-21_2b_119','2024-09-18_2a_076','2023-09-02_2b_119','2023-09-17_2a_119','2023-08-30_2b_076','2022-08-25_2b_076'] ]
def med(a,m,minfrac=.4):
    v=a[:,m]; f=np.isfinite(v).mean(1); return np.where(f>=minfrac,np.nanmedian(v,1),np.nan)
import warnings; warnings.filterwarnings('ignore')
rows=[]
for E_ in ends:
    k=(db==E_+'.npz')&~((da=='2026-08-12_2c_119.npz'))
    if not k.any(): print('none',E_); continue
    rr=dict(end=E_,starts=int(k.sum()))
    for nm,m in dict(inner=inner,rock=zone_mask['rock'],south=om,north=near).items(): rr[nm+'_e'],rr[nm+'_n']=np.nanmedian(med(De[k],m)),np.nanmedian(med(Dnn[k],m)); rr[nm+'_sd']=1.4826*np.nanmedian(abs(med(De[k],m)-rr[nm+'_e']))
    rows.append(rr)
k=(da=='2026-08-12_2c_119.npz'); rr=dict(end='12->24 Aug',starts=1)
for nm,m in dict(inner=inner,rock=zone_mask['rock'],south=om,north=near).items(): rr[nm+'_e'],rr[nm+'_n']=med(De[k],m)[0],med(Dnn[k],m)[0]
rows.append(rr); print(pd.DataFrame(rows).round(2).to_string())
nirA=track.load(F['2026-08-12_2c_119'])[0]; ex=[347,363,3123,3136]
fig,ax=plt.subplots(2,3,figsize=(21,15)); pl=[('2026-08-12_2c_119',),('2026-08-24_2a_119',),('2026-08-24_2b_076',),('2025-09-05_2a_076',),('2023-09-02_2b_119',),('2023-09-17_2a_119',)]
for a,(E_,) in zip(ax.flat,pl):
    k=(db==E_+'.npz')&(da!='2026-08-12_2c_119.npz'); f_=np.isfinite(De[k]).mean(0)>=.4; ee,nn=np.where(f_,np.nanmedian(De[k],0),np.nan),np.where(f_,np.nanmedian(Dnn[k],0),np.nan)
    a.imshow(np.clip(nirA/6000.,0,1),extent=ex,cmap='gray'); qv=a.quiver(xg,yg,ee,nn,np.hypot(ee,nn),cmap='turbo',clim=(0,4),scale=40,width=.003)
    for z in ZONES.values(): px,py=z.exterior.xy; a.plot(np.array(px)/1e3,np.array(py)/1e3,'w',lw=1)
    for z in (out,): px,py=z.exterior.xy; a.plot(np.array(px)/1e3,np.array(py)/1e3,'lime',lw=1)
    a.set_xlim(354.5,356.9); a.set_ylim(3129.0,3131.4); a.set_title(f'{E_} n={k.sum()}')
plt.tight_layout(); plt.savefig(CK+'/dense.png',dpi=50); plt.close(fig)

# %% ------------------------------------------------
r=subprocess.run([sys.executable,'./work/work/scripts/step2026.py'],capture_output=True,text=True); print(r.stdout[-5000:],r.stderr[-1500:])
r=subprocess.run([sys.executable,'./work/work/scripts/explore_relight.py'],capture_output=True,text=True); print(r.stdout[-5000:],r.stderr[-1500:])
# same regression on the dense stack: spur interior, spur, rock south of scar
import step2026
def dfit(m,minfrac=.4):
    e_,n_=med(De,m,minfrac),med(Dnn,m,minfrac); q=pd.DataFrame(dict(a=[x[:10] for x in da],b=[x[:10] for x in db],e=e_,n=n_)).dropna(); q=q[q.a!='2026-08-12']; f=step2026.fit(q,2026); return None if f is None else dict(step_e=f[0][2],step_n=f[1][2],pairs26=f[2],pairs=len(q),creep_e=f[0][0],creep_n=f[1][0],sun_e=f[0][1],sun_n=f[1][1])
print(pd.DataFrame({k:dfit(m) for k,m in dict(inner=inner,rock=zone_mask['rock'],south=om,north=near).items() if dfit(m)}).T.round(2).to_string())

# %% ------------------------------------------------
r=subprocess.run([sys.executable,'./work/work/scripts/step2026.py'],capture_output=True,text=True); print(r.stdout[-5000:],r.stderr[-1500:])
r=subprocess.run([sys.executable,'./work/work/scripts/explore_relight.py'],capture_output=True,text=True); print(r.stdout[-5000:],r.stderr[-800:]); open('./work/work/logs/e1.log','w').write('END')

# %% ------------------------------------------------
s=d[(d.kind!='long')].copy(); s=s.dropna(subset=['e']); s['y']=s.a.str[:4].astype(int); s['spd']=s.len*365.25/s.gap
S_=s[(s.gap>=9)&(s.gap<=60)]
rows=[]
for y,g in S_.groupby('y'):
    r=dict(year=y)
    for z in ('ice_front','ice_above'):
        q=g[g.patch==z]; r[z]=np.median(q.spd) if len(q) else np.nan; r[z+'_n']=len(q); r[z+'_min'],r[z+'_max']=(q.spd.min(),q.spd.max()) if len(q) else (np.nan,)*2
    ic=g[g.cls=='ice'].groupby('patch').spd.median(); r['ctl_med']=ic.median(); r['ctl_p95']=np.percentile(ic,95) if len(ic) else np.nan; rows.append(r)
IS_=pd.DataFrame(rows); print(IS_.round(0).to_string()); IS_.to_csv('optical_ice_speed_s2.csv',index=False,float_format='%.1f')
# control-by-control speed-up in Aug 2026 against own earlier median
g=S_[S_.y<2026].groupby('patch').spd.median(); k=s[(s.a=='2026-08-12')&(s.b=='2026-08-24')].set_index('patch').spd
c=[p for p in g.index if p[0]=='I' and p[1:].isdigit() and p in k.index]; ra=(k/g); print('ratio front',ra['ice_front'].round(2),'above',ra['ice_above'].round(2),'controls',len(c),np.percentile(ra[c],[5,50,95]).round(2),'rank front',(ra[c]>ra['ice_front']).sum()+1)
# rock trackable share of usable pairs by gap
a=d[(d.kind!='long')&(d.patch=='rock')]; 
for G,t in ((5,1),(10,1),(15,1),(30,5)): q=a[(a.gap-G).abs()<=t]; print(G,len(q),'usable pairs; rock trackable',q.e.notna().sum())
# gully in same-season pairs of earlier years
q=s[(s.patch=='gully')&s.gap.between(9,20)]; print('gully earlier', q[q.y<2026][['a','b','orbit','gap','e','n','len']].round(1).to_string())
sc=ol.zones()['scar']; print('scar',sc.area/1e6, sc.buffer(-20).area/1e6, sc.buffer(20).area/1e6, {k:round(z.area/1e6,3) for k,z in ZONES.items()}, 'first pass', ol.zones('source.geojson')['source'].area/1e6)
print([ (str(t),i) for t,i in zip(LS['t'],LS['id']) if t.startswith('2026-08')])
q=u[(u.d>='2026-06-01')&(u.d<'2026-08-26')&u.usable]; print(q[['t','orbit','cloud','corr']])

# %% ------------------------------------------------

exec(open(os.environ["CS_PLUGINS"] + "/claude-science/skills/sci-core-figure-style/kernel.py", "rb").read())
SRCCODE='''
apply_figure_style(sizes=(11,10,9))
def outline(a,z,c,lw=1.0,ls='-',lab=None):
    x,y=z.exterior.xy; a.plot(np.array(x)/1e3,np.array(y)/1e3,color=c,lw=lw,ls=ls,label=lab)
SC=ol.zones()['scar']; e0=[ol.FACE[0]/1e3,ol.FACE[2]/1e3,ol.FACE[1]/1e3,ol.FACE[3]/1e3]
def kfor(t,o=None): return int(st[(st.t==t)&((st.o==o) if o else True)].k.iloc[0])
lims=(354.45,356.55,3129.05,3131.05)
def crop(im):
    r0,r1=int((e0[3]-lims[3])*100),int((e0[3]-lims[2])*100); c0,c1=int((lims[0]-e0[0])*100),int((lims[1]-e0[0])*100); return im[r0:r1,c0:c1]
def stretch(rgbf,lo=2,hi=88):
    a,b=np.percentile(rgbf,[lo,hi]); return np.clip((rgbf-a)/(b-a),0,1)**.75
'''
exec(SRCCODE)
yr=[('2016-09-20',76),('2017-09-25',76),('2018-09-30',76),('2019-09-20',76),('2020-08-30',76),('2021-09-19',76),('2022-08-25',76),('2023-08-30',76),('2024-09-18',76),('2025-09-05',76)]
s26=[('2026-06-15',76),('2026-07-02',76),('2026-08-12',119),('2026-08-24',76),('L9',0),('2026-10-01',119),('2026-10-21',119)]
notes={'2020-08-30':'snow-free','2019-09-20':'fresh snow','2026-06-15':'winter snow','2026-07-02':'snow patches','2026-08-12':'14 days before','2026-08-24':'2 days before','L9':'Landsat 9, 2 h after','2026-10-01':'after','2026-10-21':'after'}
fig,ax=plt.subplots(3,6,figsize=(12.5,6.9))
items=yr+s26
for a in ax.flat: a.axis('off')
for a,(t_,o) in zip(ax.flat,items):
    if t_=='L9':
        k=int(np.where([x.startswith('2026-08-26') for x in LS['t']])[0][0]); im=np.dstack([refl(ch[k,2]),refl(ch[k,1]),refl(ch[k,0])]); im=np.kron(im,np.ones((3,3,1))); t='2026-08-26'
    else: im=np.moveaxis(V[kfor(t_,o)][:3].astype('f4'),0,-1); t=t_
    a.imshow(stretch(crop(im)),extent=lims,interpolation='bicubic'); a.set_xlim(*lims[:2]); a.set_ylim(*lims[2:]); outline(a,SC,'#ff3b30',.9)
    a.set_title(t,fontsize=10,pad=2,color='#b00020' if t.startswith('2026') else 'black')
    n=notes.get(t_); 
    if n: a.text(.03,.04,n,transform=a.transAxes,fontsize=9,color='w',bbox=dict(fc='k',ec='none',alpha=.65,pad=1.5))
a=ax.flat[-1]; a.set_xlim(0,1); a.set_ylim(0,1); a.plot([.05,.05+500/2100],[.22,.22],'k',lw=2.5); a.text(.05,.26,'500 m',fontsize=9); a.plot([.05,.2],[.55,.55],color='#ff3b30',lw=1.5); a.text(.24,.55,'scar outline',fontsize=9,va='center'); a.annotate('',xy=(.1,.98),xytext=(.1,.72),arrowprops=dict(arrowstyle='-|>',color='k')); a.text(.16,.84,'north',fontsize=9)
fig.subplots_adjust(left=.005,right=.995,top=.93,bottom=.05,wspace=.03,hspace=.14)
fig.suptitle('The slope looked ordinary up to 24 August 2026: late-summer views 2016-2025, then summer 2026',x=.005,ha='left',fontsize=11)
fig.text(.005,.012,'Contains modified Copernicus Sentinel data 2016-2026. Landsat 9 image courtesy of the U.S. Geological Survey.',fontsize=9,color='#6B6B6B')
# Shows: optical_strip.png: Image strip of the slope: 17 satellite views, one late-summer view a year 2016 to 2025, then June to October 2026, each with the scar outline.
# Methods: optical_strip.png
# 1. One Sentinel-2 view per year, same orbit (76), closest usable date to late August or September.
# 2. Summer 2026: June, July, both August views before the collapse, then two October views; Landsat 9 image of 26 August.
# 3. True colour from red, green and blue bands, contrast stretched separately for each view.
# 4. Red line is the scar outline digitised on the October 2026 views.
fig.savefig('optical_strip.png',dpi=170); check_figure(fig,'optical_strip.png',final_width_in=12.5,min_pt=8); plt.close(fig)
print(LS['t'][k])

# %% ------------------------------------------------

importlib.reload(step2026); q0=d[(d.kind=='long')&d.a.str[5:7].isin(['08','09'])&d.b.str[5:7].isin(['08','09'])]
def step_one(p,b,o,mn=4):
    g=q0[(q0.patch==p)]; g=g[(g.b<'2026')|((g.b==b)&(g.orbit==o))].dropna(subset=['e'])
    a_,b_=pd.to_datetime(g.a),pd.to_datetime(g.b); s_=(b_.dt.year==2026).values.astype(float)
    if s_.sum()<mn or (1-s_).sum()<8: return np.nan
    G=np.c_[(b_-a_).dt.days/365.25,(b_.dt.dayofyear-a_.dt.dayofyear)/10.,s_]; asp=np.radians(281 if p=='rock' else analyse.ASP[p])
    return step2026.huber(G,g.e.values.astype(float))[2]*np.sin(asp)+step2026.huber(G,g.n.values.astype(float))[2]*np.cos(asp)
ES=[('2026-08-12',119),('2026-08-24',76),('2026-08-24',119)]; RP=[p for p in d.patch.unique() if p[0]=='R' and p[1:].isdigit()]
ST={e_:(step_one('rock',*e_),np.array([x for x in (step_one(p,*e_) for p in RP) if np.isfinite(x)])) for e_ in ES}
for k_,(v_,c_) in ST.items(): print(k_,round(v_,2),len(c_),np.percentile(c_,[5,50,95]).round(2))
K2=K['z']; apply_figure_style(sizes=(11,10,9))
fig=plt.figure(figsize=(12.5,8.6)); gs=fig.add_gridspec(2,2,width_ratios=[1.45,1],hspace=.38,wspace=.22)
a=fig.add_subplot(gs[:,0]); a.imshow(np.clip(nirA/6500.,0,1)**.8,extent=ex,cmap='gray',interpolation='bicubic')
e_,n_,cc=dense(F['2026-08-12_2c_119'],F['2026-08-24_2a_119']); X_=ol.WIDE[0]/1e3+(ii+.5)/100; Y_=ol.WIDE[3]/1e3-(jj+.5)/100; m=(cc>.6)&(np.hypot(e_,n_)<9)&((ii%10==0)&(jj%10==0))
qv=a.quiver(X_[m],Y_[m],e_[m],n_[m],np.hypot(e_,n_)[m],cmap='viridis',clim=(0,5),angles='xy',scale_units='xy',scale=33,width=.0034)
a.quiverkey(qv,.16,.045,2,'2 m',labelpos='E',coordinates='axes',color='w',labelcolor='w')
cols=dict(rock='#ff9f1c',gully='#e0e0e0',apron='#e0e0e0',ice_front='#4cc9f0',ice_above='#4cc9f0'); names=dict(rock=('rock spur',355.46,3129.67),gully=('shaded gully',354.62,3130.05),apron=('debris apron',354.98,3130.62),ice_front=('ice front',355.70,3130.68),ice_above=('glacier above',356.12,3129.75))
for z,g in ZONES.items(): outline(a,g,cols[z],1.4)
outline(a,SC,'#ff3b30',1.4,'--')
for z,(t_,x_,y_) in names.items(): a.text(x_,y_,t_,fontsize=10,color='w',bbox=dict(fc='k',ec='none',alpha=.6,pad=1.5))
a.set_xlim(354.45,356.7); a.set_ylim(3129.15,3131.0); a.set_xlabel('Easting, km (UTM 45N)'); a.set_ylabel('Northing, km'); a.set_title('Ice slides at metres per fortnight; the rock spur barely shifts\n(12 to 24 August 2026, dashed red = scar)')
cb=fig.colorbar(qv,ax=a,orientation='horizontal',pad=.09,shrink=.7); cb.set_label('Displacement in 12 days, m'); panel_letter(a,'a',dx=-.09)
b_=fig.add_subplot(gs[0,1]); rg=np.random.default_rng(3)
for x0,pre,tg,c1,l1 in ((0,'R','rock','#ff9f1c','rock spur'),(1,'I','ice_front','#1f8fb5','ice front')):
    v=np.array([np.hypot(K2[p][0],K2[p][1]) for p in K2 if p[0]==pre and p[1:].isdigit() and K2[p][0] is not None]); b_.scatter(x0+rg.uniform(-.16,.16,len(v)),v,s=16,color='#8a8a8a',alpha=.7,label='control patches' if x0==0 else None); b_.plot([x0-.25,x0+.25],[np.percentile(v,95)]*2,color='k',lw=1.4,label='95 % of controls' if x0==0 else None)
    L_=np.hypot(K2[tg][0],K2[tg][1]); b_.plot(x0+.36,L_,marker='D',ms=8,color=c1,mec='k',ls='none',label=f'{l1}, this slope')
b_.set_xticks([0,1],[f'Rock (51 controls)','Ice (21 controls)']); b_.set_xlim(-.5,1.6); b_.set_ylim(0,7.8); b_.set_ylabel('Motion in 12 days, m'); b_.set_title('Neither stands out from similar slopes'); b_.legend(loc='upper left',fontsize=9); panel_letter(b_,'b',dx=-.14)
c_=fig.add_subplot(gs[1,1])
for i,k_ in enumerate(ES):
    v_,w=ST[k_]; lo_,md,hi_=np.percentile(w,[5,50,95]); c_.plot([i,i],[lo_,hi_],color='#8a8a8a',lw=7,solid_capstyle='butt',alpha=.6,label='90 % of rock controls' if i==0 else None); c_.plot(i+.17,v_,'D',ms=8,color='#ff9f1c',mec='k',label='rock spur' if i==0 else None)
c_.axhline(0,color='k',lw=.8,zorder=0); c_.set_xticks(range(3),['12 Aug\norbit 119','24 Aug 05:00\norbit 76','24 Aug 05:11\norbit 119']); c_.set_xlim(-.5,2.6); c_.set_ylim(-1.2,2.0); c_.set_ylabel('Downslope shift since 2020-25, m'); c_.set_title('Two images 11 minutes apart disagree by 1 m'); c_.legend(loc='upper left',fontsize=9); panel_letter(c_,'c',dx=-.14)
fig.text(.09,.005,'Contains modified Copernicus Sentinel data 2020-2026.',fontsize=9,color='#6B6B6B')
# Shows: optical_motion.png: Motion before failure: vector map of 12 to 24 August 2026, control comparison and shift per end image. Rock spur moved 0.65 m in 12 days against 1.34 m for 95% of controls.
# Methods: optical_motion.png
# 1. Near-infrared Sentinel-2 images of 12 and 24 August 2026 from the same orbit, high-pass filtered.
# 2. Sub-pixel phase correlation in 320 m windows, corrected with a plane fitted to stable ground.
# 3. Zone value is the median of its windows; the same outline was moved to ice-free or glacier control patches.
# 4. Panel c: robust fit of steady creep, sun season and a 2026 shift, one 2026 image at a time (added after the planned tests).
fig.savefig('optical_motion.png',dpi=110); check_figure(fig,'optical_motion.png',final_width_in=12.5,min_pt=8); plt.close(fig)

# %% ------------------------------------------------

c_.set_title('Two images 10 minutes apart disagree by 1 m')
# Shows: optical_motion.png: Motion before failure: vector map of 12 to 24 August 2026, control comparison and shift per end image. Rock spur moved 0.65 m in 12 days against 1.34 m for 95% of controls.
# Changed: corrected the time between the two 24 August images to 10 minutes.
# Methods: optical_motion.png
# 1. Near-infrared Sentinel-2 images of 12 and 24 August 2026 from the same orbit, high-pass filtered.
# 2. Sub-pixel phase correlation in 320 m windows, corrected with a plane fitted to stable ground.
# 3. Zone value is the median of its windows; the same outline was moved to ice-free or glacier control patches.
# 4. Panel c: robust fit of steady creep, sun season and a 2026 shift, one 2026 image at a time (added after the planned tests).
fig.savefig('optical_motion.png',dpi=130); plt.close(fig)
fig,ax=plt.subplots(3,6,figsize=(1,1)); plt.close(fig)
# ITS_LIVE figure
apply_figure_style(sizes=(11,10,9))
T1=pd.read_csv('optical_itslive_speeds.csv'); G1=pd.read_csv('optical_itslive_by_gap.csv'); YC=[c for c in T1.columns if c[0]=='v' and c[1:].isdigit()]
fig,ax=plt.subplots(1,2,figsize=(12,4.6),layout='constrained')
a=ax[0]; g=T1[T1.kind=='glacier']; yy=np.array([int(c[1:]) for c in YC])+.5
for i,(_,r_) in enumerate(g[g.patch!='TARGET'].iterrows()): a.plot(yy[yy<2025],r_[YC].values.astype(float)[yy<2025],color='#b5b5b5',lw=.9,label='30 control glacier tongues' if i==0 else None)
tg=g[g.patch=='TARGET'].iloc[0]; a.plot(yy,tg[YC].values.astype(float),'o-',color='#1f8fb5',lw=2.2,label='ice on the failed slope'); a.set_ylim(0,75); a.axvline(2025.28,color='k',ls=':',lw=1.2); a.text(2025.2,71,'cube ends\nApr 2025',fontsize=9,ha='right',va='top'); a.axvline(2026.65,color='#c0392b',ls='--',lw=1.2); a.text(2026.6,71,'collapse',fontsize=9,ha='right',va='top',color='#c0392b'); a.set_xlim(2013.8,2027)
a.set_xlabel('Year'); a.set_ylabel('Speed, m per year'); a.set_title('Planned test: an uncertain rise, 4.6 (-1.0 to 8.3) m/yr per year'); a.legend(loc='upper left',bbox_to_anchor=(0,.80),fontsize=9)
b=ax[1]; mk={'5-30 d':('o','-','#0b4f6c'),'30-60 d':('s','-','#1f8fb5'),'120-250 d':('^','--','#b07d2b'),'250-400 d':('v',':','#8c2d04')}
for k_,(m_,l_,c1) in mk.items(): q=G1[G1.gap==k_].dropna(subset=['target']); b.plot(q.year+.5,q.target,marker=m_,ls=l_,color=c1,lw=1.8,label=k_.replace(' d',' days').replace('-',' to '))
b.set_xlim(2016.8,2027); b.set_ylim(0,88); b.axvline(2025.28,color='k',ls=':',lw=1.2); b.set_xlabel('Year'); b.set_ylabel('Speed of the same ice, m per year'); b.set_title('Pairs under 60 days show no rise; long pairs lose the ice'); b.legend(title='time between images',loc='upper right',ncols=2,fontsize=9,title_fontsize=9)
panel_letter(ax[0],'a',dx=-.1); panel_letter(ax[1],'b',dx=-.1)
# Shows: optical_itslive.png: ITS_LIVE speed of the ice on the slope: yearly speed 2014 to 2025 beside 30 control tongues, and by time between images. Trend 4.57 m/yr per year, interval -0.98 to 8.29.
# Methods: optical_itslive.png
# 1. ITS_LIVE version 2 velocity cube, updated to spring 2025; image pairs grouped by midpoint year.
# 2. Left: pairs of 60 to 400 days, mean of the five fastest cells of a 600 m patch, at least 20 pairs a year.
# 3. Right: 360 m patch on the ice front, median velocity by time between images (added after the planned test).
fig.savefig('optical_itslive.png',dpi=130); check_figure(fig,'optical_itslive.png',final_width_in=12,min_pt=8); plt.close(fig)
# detection + calendar
O=pd.read_csv('optical_detection_limit.csv'); us=u[(u.nodata<.05)&(u.d>='2018-01-01')&u.m.isin([6,7,8,9])&(u.d<'2026-08-26')]
fig,ax=plt.subplots(1,2,figsize=(12,4.9),layout='constrained',width_ratios=[1,1.35]); a=ax[0]
o_=O[O.gap_days!=12]; a.errorbar(o_.gap_days,o_.smallest_detectable_m,yerr=[o_.smallest_detectable_m-o_.lo,o_.hi-o_.smallest_detectable_m],fmt='o-',color='k',capsize=4,label='smallest detectable, all pairs (95 % interval)'); a.plot(o_.gap_days,o_.median_noise_m,'s--',color='#6B6B6B',label='typical noise on still rock')
o12=O[O.gap_days==12].iloc[0]; a.plot(12,o12.smallest_detectable_m,'D',ms=8,color='#ff9f1c',mec='k',label='12 to 24 Aug 2026 pair'); a.set_xlim(0,33); a.set_ylim(0,12.5); a.set_xticks([5,10,15,20,25,30]); a.set_xlabel('Days between images'); a.set_ylabel('Motion, m'); a.set_title('A pair must move about 3 m to be noticed'); a.legend(loc='upper right',fontsize=9)
b=ax[1]; base=pd.Timestamp('2001-06-01').dayofyear; x=us.d.dt.dayofyear-us.d.dt.is_leap_year.astype(int)-base
b.scatter(x[~us.usable],us.y[~us.usable],marker='|',s=60,color='#b5b5b5',label='image taken, slope hidden'); b.scatter(x[us.usable],us.y[us.usable],s=42,color='#0b4f6c',label='slope visible'); b.plot(86,2026,marker='X',ms=10,color='#c0392b',ls='none',label='collapse'); b.set_yticks(range(2018,2027)); b.invert_yaxis(); b.set_xticks([0,30,61,92,122],['1 Jun','1 Jul','1 Aug','1 Sep','1 Oct']); b.set_xlim(-3,124); b.set_ylim(2026.6,2016.5); b.set_title('One image in four shows the slope in June to September'); b.legend(loc='upper center',ncols=3,fontsize=9)
panel_letter(ax[0],'a',dx=-.12); panel_letter(ax[1],'b',dx=-.09); fig.supxlabel('Contains modified Copernicus Sentinel data 2018-2026.',fontsize=9,color='#6B6B6B',x=.01,ha='left')
# Shows: optical_detection.png: Detection limit against days between images, and calendar of usable images June to September 2018 to 2026. Smallest detectable motion is 5.4, 2.9, 3.35 and 3.35 m at 5, 10, 15 and 30 days.
# Methods: optical_detection.png
# 1. Same-orbit Sentinel-2 pairs from June to September with the slope visible in both images.
# 2. Noise is the apparent motion of still rock patches shaped like the failed spur.
# 3. Alarm level is the 95th percentile of that noise; smallest detectable motion crosses it in 80 % of cases. Bars: resampling of pairs.
# 4. Right: a slope counts as visible when its texture matches a clear image of the same orbit (correlation at least 0.5).
fig.savefig('optical_detection.png',dpi=130); check_figure(fig,'optical_detection.png',final_width_in=12,min_pt=8); plt.close(fig)

# %% ------------------------------------------------

from scipy.stats import theilslopes
for k_ in ('5-30 d','30-60 d','60-120 d'):
    q=G1[(G1.gap==k_)&(G1.year<2025)]; r1=theilslopes(q.target,q.year); r2=theilslopes(q.controls_median,q.year); print(k_,np.round(r1[:4],1),'controls',np.round(r2[:4],1))
apply_figure_style(sizes=(11,10,9))
fig,ax=plt.subplots(1,2,figsize=(12,4.8),layout='constrained'); a=ax[0]; xx=np.where(yy>2025,2025.14,yy)
for i,(_,r_) in enumerate(g[g.patch!='TARGET'].iterrows()): a.plot(yy[yy<2025],r_[YC].values.astype(float)[yy<2025],color='#b5b5b5',lw=.9,label='30 control glacier tongues' if i==0 else None)
a.plot(xx,tg[YC].values.astype(float),'o-',color='#1f8fb5',lw=2.2,label='ice on the failed slope'); a.set_ylim(0,75); a.axvline(2025.28,color='k',ls=':',lw=1.2,ymax=.88); a.text(2025.35,68,'cube ends Apr 2025',fontsize=9,ha='right',va='bottom'); a.axvline(2026.65,color='#c0392b',ls='--',lw=1.2,ymax=.88); a.text(2026.95,68,'collapse',fontsize=9,ha='right',va='bottom',color='#c0392b'); a.set_xlim(2013.8,2027)
a.set_xlabel('Year (2025 covers January to April)'); a.set_ylabel('Speed, m per year'); a.set_title('Planned test: a rise of 4.6 (-1.0 to 8.3) m/yr per year'); a.legend(loc='upper left',bbox_to_anchor=(0,.88),fontsize=9)
b=ax[1]
for k_,(m_,l_,c1) in mk.items(): q=G1[G1.gap==k_].dropna(subset=['target']); b.plot(np.where(q.year==2025,2025.14,q.year+.5),q.target,marker=m_,ls=l_,color=c1,lw=1.8,label=k_.replace(' d',' days').replace('-',' to '))
b.set_xlim(2016.8,2027); b.set_ylim(0,100); b.axvline(2025.28,color='k',ls=':',lw=1.2,ymax=.74); b.set_xlabel('Year (2025 covers January to April)'); b.set_ylabel('Speed of the same ice, m per year'); b.set_title('The answer depends on the time between images'); b.legend(title='time between images',loc='upper center',ncols=2,fontsize=9,title_fontsize=9)
panel_letter(ax[0],'a',dx=-.1); panel_letter(ax[1],'b',dx=-.1)
# Shows: optical_itslive.png: ITS_LIVE speed of the ice on the slope: yearly speed 2014 to 2025 beside 30 control tongues, and by time between images. Trend 4.57 m/yr per year, interval -0.98 to 8.29.
# Changed: 2025 is drawn at the middle of the months it covers; legends moved clear of the lines; right title reworded.
# Methods: optical_itslive.png
# 1. ITS_LIVE version 2 velocity cube, updated to spring 2025; image pairs grouped by midpoint year.
# 2. Left: pairs of 60 to 400 days, mean of the five fastest cells of a 600 m patch, at least 20 pairs a year.
# 3. Right: 360 m patch on the ice front, median velocity by time between images (added after the planned test).
fig.savefig('optical_itslive.png',dpi=130); check_figure(fig,'optical_itslive.png',final_width_in=12,min_pt=8); plt.close(fig)
# rock exposure since 1988
q=fr[fr.ok&(fr.t<'2026-08-26')&(fr.t!='2016-08-31')&(fr.core_nd<.05)&(fr.above_nd>.5)].copy(); q['x']=pd.to_datetime(q.t).dt.year+pd.to_datetime(q.t).dt.dayofyear/365.25; q['L']=q.sensor!='sentinel-2'
top=q.sort_values('rock_km2',ascending=False).groupby(['L','y']).head(1).sort_values('x'); print(top[['sensor','t','rock_km2','spur_tip_E']].to_string())
fig=plt.figure(figsize=(12,6.4)); gs=fig.add_gridspec(2,4,height_ratios=[1.15,1],hspace=.38,wspace=.06); 
for i,t_ in enumerate(['1992-09-21','2000-07-17','2010-10-09','2024-06-09']):
    a=fig.add_subplot(gs[1,i]); k=int(np.where([x.startswith(t_) for x in LS['t']])[0][0]); im=np.dstack([refl(ch[k,4])/.5,refl(ch[k,3])/.6,refl(ch[k,1])/.6]); a.imshow(np.clip(im,0,1)**.8,extent=e0,interpolation='bicubic'); a.set_xlim(354.5,356.6); a.set_ylim(3129.1,3131.0); outline(a,SC,'#ff3b30',1.1); a.axis('off'); a.set_title(t_,fontsize=10)
gs2=gs[0,:].subgridspec(1,2,wspace=.22)
for j,(col,lab,ti) in enumerate((('rock_km2','Bare rock between the two ice streams, km²','Rock outcrop grew from about 0.2 to 0.3 km²'),('spur_tip_E','Bare rock up-ridge of a fixed point, m','The ridge emerged step by step, with no jump in 2026'))):
    a=fig.add_subplot(gs2[0,j])
    for L_,m_,c1,l1 in ((True,'^','#b07d2b','Landsat, 30 m'),(False,'o','#0b4f6c','Sentinel-2, 10 m')): w=top[(top.L==L_)&top[col].notna()]; a.plot(w.x,w[col],m_,color=c1,ms=6,label=l1)
    a.axvline(2026.65,color='#c0392b',ls='--',lw=1.2); a.set_xlim(1987,2028); a.set_ylabel(lab,fontsize=10); a.set_title(ti); a.set_xlabel('Year (least snowy view of each year)'); a.legend(loc='upper left',fontsize=9)
    if j==0: a.set_ylim(0,.4)
    else: a.set_ylim(0,400); a.text(1988,60,'before 2002: ice or snow\nat the fixed point',fontsize=9,color='#6B6B6B')
    panel_letter(a,'ab'[j],dx=-.12)
fig.text(.09,.02,'Lower row: Landsat false colour, ice and snow in blue, rock in brown, vegetation in green; red = scar. Images courtesy of the U.S. Geological Survey. Contains modified Copernicus Sentinel data 2016-2026.',fontsize=9,color='#6B6B6B',wrap=True)
# Shows: optical_ice_retreat.png: Exposed rock on the spur and four Landsat views, 1988 to 2026. Bare rock was 0.198 to 0.226 km2 in 1992 and 0.298 km2 on 24 August 2026.
# Methods: optical_ice_retreat.png
# 1. Landsat 5, 7, 8 and 9 and Sentinel-2 views from June to December with bare rock at the spur centre.
# 2. A pixel is ice or snow where the green to short-wave snow index is 0.35 or more, otherwise rock.
# 3. For each sensor and year the least snowy view is shown, which gives the most exposed rock.
fig.savefig('optical_ice_retreat.png',dpi=130); check_figure(fig,'optical_ice_retreat.png',final_width_in=12,min_pt=8); plt.close(fig)

# %% ------------------------------------------------

apply_figure_style(sizes=(11,10,9))
fig=plt.figure(figsize=(12,6.4)); gs=fig.add_gridspec(2,4,height_ratios=[1.15,1],hspace=.38,wspace=.06)
for i,t_ in enumerate(['1992-09-21','2000-07-17','2010-10-09','2024-06-09']):
    a=fig.add_subplot(gs[1,i]); k=int(np.where([x.startswith(t_) for x in LS['t']])[0][0]); im=np.dstack([refl(ch[k,4])/.5,refl(ch[k,3])/.6,refl(ch[k,1])/.6]); a.imshow(np.clip(im,0,1)**.8,extent=e0,interpolation='bicubic'); a.set_xlim(354.5,356.6); a.set_ylim(3129.1,3131.0); outline(a,SC,'#ff3b30',1.1); a.axis('off'); a.set_title(t_,fontsize=10)
gs2=gs[0,:].subgridspec(1,2,wspace=.22)
for j,(col,lab,ti) in enumerate((('rock_km2','Exposed rock on spur, km²','Exposed rock grew from about 0.2 to 0.3 km²'),('spur_tip_E','Rock length along ridge, m','The upper ridge emerged slowly, with no jump in 2026'))):
    a=fig.add_subplot(gs2[0,j])
    for L_,m_,c1,l1 in ((True,'^','#b07d2b','Landsat, 30 m'),(False,'o','#0b4f6c','Sentinel-2, 10 m')): w=top[(top.L==L_)&top[col].notna()]; a.plot(w.x,w[col],m_,color=c1,ms=6,label=l1)
    a.axvline(2026.65,color='#c0392b',ls='--',lw=1.2,label='collapse'); a.set_xlim(1987,2028); a.set_ylabel(lab); a.set_title(ti); a.set_xlabel('Year (least snowy view of each year)')
    if j==0: a.set_ylim(0,.4); a.legend(loc='lower right',bbox_to_anchor=(.95,.02),fontsize=9); a.annotate('early snow',(2021.7,.22),(2016.5,.17),fontsize=9,color='#6B6B6B',arrowprops=dict(arrowstyle='-',color='#6B6B6B'))
    else: a.set_ylim(0,400); a.text(1988,60,'before 2002: ice or snow\nat the starting point',fontsize=9,color='#6B6B6B')
    panel_letter(a,'ab'[j],dx=-.12)
fig.text(.09,.02,'Lower row: Landsat false colour, ice and snow blue, rock brown, plants green; red = scar. Images courtesy of the\nU.S. Geological Survey. Contains modified Copernicus Sentinel data 2016-2026.',fontsize=9,color='#6B6B6B')
# Shows: optical_ice_retreat.png: Exposed rock on the spur and four Landsat views, 1988 to 2026. Least snowy view shows 0.226 km2 in 1992 and 0.298 km2 on 24 August 2026.
# Changed: shorter axis labels, legend moved, early snow of 2021 marked.
# Methods: optical_ice_retreat.png
# 1. Landsat 5, 7, 8 and 9 and Sentinel-2 views from June to December with bare rock at the spur centre.
# 2. A pixel is ice or snow where the green to short-wave snow index is 0.35 or more, otherwise rock.
# 3. For each sensor and year the least snowy view is shown, which gives the most exposed rock.
fig.savefig('optical_ice_retreat.png',dpi=130); check_figure(fig,'optical_ice_retreat.png',final_width_in=12,min_pt=8); plt.close(fig)
# outline
BO=(353800,3129000,356800,3131200); eb=[BO[0]/1e3,BO[2]/1e3,BO[1]/1e3,BO[3]/1e3]
def ch3(t_,o): 
    im=np.moveaxis(V[kfor(t_,o)][:3].astype('f4'),0,-1); r0,r1=int((e0[3]-eb[3])*100),int((e0[3]-eb[2])*100); c0,c1=int((eb[0]-e0[0])*100),int((eb[1]-e0[0])*100); return stretch(im[r0:r1,c0:c1])
fig,ax=plt.subplots(1,2,figsize=(12,4.9),layout='constrained',sharey=True); fp=ol.zones('source.geojson')['source']; dm=ol.dem_on(BO)
for a,(t_,o,ti) in zip(ax,(('2026-08-24',119,'2 days before'),('2026-10-01',119,'5 weeks after'))):
    a.imshow(ch3(t_,o),extent=eb,interpolation='bicubic'); cs=a.contour(ndi.gaussian_filter(dm,2),levels=np.arange(3800,5800,200),extent=eb,origin='upper',colors='#ffe066',linewidths=.6); a.clabel(cs,fontsize=9,fmt='%d m')
    outline(a,SC,'#ff3b30',2,lab='scar (0.75 km²)'); outline(a,ol.zones()['path'],'#ff9f1c',1.6,'--',lab='scoured or buried bench'); 
    for i,gg in enumerate(getattr(fp,'geoms',[fp])): outline(a,gg,'#4cc9f0',1.1,':',lab='first-pass outline' if i==0 else None)
    a.set_title(f'{t_}, {ti}'); a.set_xlabel('Easting, km (UTM 45N)'); a.set_xlim(eb[0],eb[1]); a.set_ylim(eb[2],eb[3])
ax[0].set_ylabel('Northing, km'); fig.legend(*ax[0].get_legend_handles_labels(),loc='outside lower center',ncols=3,fontsize=10); fig.text(.005,.005,'Contains modified Copernicus Sentinel data 2026.',fontsize=9,color='#6B6B6B')
# Shows: optical_outline.png: Scar outline on the slope: Sentinel-2 views of 24 August and 1 October 2026 with the scar, the bench below it and the first-pass outline. Scar area is 0.75 km2.
# Methods: optical_outline.png
# 1. Two Sentinel-2 true-colour views of the same orbit, before and after the collapse.
# 2. Scar and bench outlines digitised by hand on October views and checked here; heights from the Copernicus 30 m elevation model (before the collapse).
fig.savefig('optical_outline.png',dpi=130); check_figure(fig,'optical_outline.png',final_width_in=12,min_pt=8); plt.close(fig)

# %% ------------------------------------------------

fig,ax=plt.subplots(1,2,figsize=(12,4.9),layout='constrained',sharey=True)
for a,(t_,o,ti) in zip(ax,(('2026-08-24',119,'2 days before'),('2026-10-01',119,'5 weeks after'))):
    a.imshow(ch3(t_,o),extent=eb,interpolation='bicubic'); cs=a.contour(ndi.gaussian_filter(dm,2),levels=np.arange(3800,5800,200),extent=eb,origin='upper',colors='#ffe066',linewidths=.6); a.clabel(cs,fontsize=9,fmt='%d m')
    outline(a,SC,'#ff3b30',2,lab='scar (0.75 km²)'); outline(a,ol.zones()['path'],'#ff9f1c',1.6,'--',lab='scoured or buried bench')
    for i,gg in enumerate(getattr(fp,'geoms',[fp])): outline(a,gg,'#4cc9f0',1.1,':',lab='first-pass outline' if i==0 else None)
    a.set_title(f'{t_}, {ti}'); a.set_xlabel('Easting, km (UTM 45N)'); a.set_xlim(eb[0],eb[1]); a.set_ylim(eb[2],eb[3])
ax[0].set_ylabel('Northing, km'); fig.legend(*ax[0].get_legend_handles_labels(),loc='outside lower right',ncols=3,fontsize=10); fig.text(.005,.012,'Contains modified Copernicus Sentinel data 2026.',fontsize=9,color='#6B6B6B')
# Shows: optical_outline.png: Scar outline on the slope: Sentinel-2 views of 24 August and 1 October 2026 with the scar, the bench below it and the first-pass outline. Scar area is 0.75 km2.
# Changed: legend moved clear of the image credit.
# Methods: optical_outline.png
# 1. Two Sentinel-2 true-colour views of the same orbit, before and after the collapse.
# 2. Scar and bench outlines digitised by hand on October views and checked here; heights from the Copernicus 30 m elevation model (before the collapse).
fig.savefig('optical_outline.png',dpi=120); plt.close(fig)
def change(fa,fb,thr=.25):
    a_,b_=[np.load(F[x])['nir'].astype('f4') for x in (fa,fb)]; r_=np.log((b_+1)/(a_+1)); st_=pairs.LAB=='stable'; r_=ndi.median_filter(r_-np.median(r_[pairs.JS[st_],pairs.IS[st_]]),3); T_,shw=ol.grid(ol.WIDE,10); out={}
    from rasterio.features import rasterize; from shapely.affinity import translate
    gm=dict(ZONES); 
    for c0 in C['rock']: gm[c0['id']]=translate(ZONES['rock'],c0['x']-ZONES['rock'].centroid.x,c0['y']-ZONES['rock'].centroid.y)
    for k_,z in gm.items(): m_=rasterize([z],shw,transform=T_).astype(bool); out[k_]=(np.median(r_[m_]),(abs(r_[m_]-np.median(r_[m_]))>thr).mean())
    return out
for fa,fb in (('2026-08-12_2c_119','2026-08-24_2a_119'),('2025-09-05_2a_076','2026-08-24_2b_076'),('2023-08-30_2b_076','2026-08-24_2b_076')):
    o_=change(fa,fb); ok_=[k_ for k_ in o_ if k_[0]=='R' and k_[1:].isdigit() and (K['z'][k_][0] is not None or fa[:4]!='2026')]; v=np.array([o_[k_][1] for k_ in ok_]); print(fa,fb,'share of pixels changed >25%: rock spur',round(o_['rock'][1],3),'controls 5/50/95',np.percentile(v,[5,50,95]).round(3),len(v),'rank',(v>o_['rock'][1]).sum()+1,{k_:round(o_[k_][1],2) for k_ in ('apron','ice_front','gully')})