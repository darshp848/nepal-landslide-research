"""candidate generator: new dark ground on ice (A), changed ground off ice (B), new bare steep rock (C).
detect(blockdir, years) -> DataFrame of candidate blobs with shape and change measures. No survey is read here."""
import os,glob,numpy as np,cv2,pandas as pd
from scipy import ndimage as ndi
import ctypes,subprocess
_so='./work/data/fastmed.so'
if not os.path.exists(_so): subprocess.run(['gcc','-O3','-march=native','-shared','-fPIC',os.path.join(os.path.dirname(os.path.abspath(__file__)),'fastmed.c'),'-o',_so,'-lm'],check=True)
_L=ctypes.CDLL(_so);_f=np.ctypeslib.ndpointer(np.float32,flags='C');_L.medmad.argtypes=[_f,ctypes.c_int,ctypes.c_ssize_t,_f,_f]
def medmad(x):
    x=np.ascontiguousarray(x,np.float32);o=np.empty(x.shape[1:],np.float32);s=np.empty_like(o);_L.medmad(x,len(x),o.size,o,s);return o,s
P=dict(nprior=4,minvalid=2,dnd=.30,minpx=78,bz=4.0,bd=.22,dlb=.7,ng=.66)
def load(d,y,w):
    f='%s/%d%s.npz'%(d,y,w)
    if not os.path.exists(f): return None
    z=np.load(f);c=z['comp'];cls=z['cls'];r=c.astype(np.float32)/250
    ok=(cls==1)|(cls==2)
    nd=(r[1]-r[4])/np.maximum(r[1]+r[4],.02);nv=(r[3]-r[2])/np.maximum(r[3]+r[2],.02)
    v=lambda a:np.where(ok,a,np.nan).astype(np.float16)
    return dict(cls=cls,ok=ok,nd=v(nd),nv=v(nv),lb=v(np.log(np.maximum((r[1]+r[2]+r[3])/3,.01))),col=v(np.log(np.maximum(r[2],.01)/np.maximum(r[0],.01))),
        sw=v(np.log(np.maximum(r[5],.01)/np.maximum(r[3],.01))),nb0=v(r[3]/np.maximum(r[1],.01)),nb=z['nb'],nc=z['nc'])
def masks(cur,prior):
    """prior: list, newest first"""
    H,W=cur['cls'].shape
    val=np.stack([p['ok'] for p in prior]);nval=val.sum(0)
    ice=np.stack([p['cls']==1 for p in prior])
    with np.errstate(all='ignore'):
        import warnings;warnings.simplefilter('ignore')
        S=lambda k:np.stack([p[k] for p in prior]).astype(np.float32)
        ndp,_=medmad(S('nd'));
        last=np.zeros((H,W),bool);done=np.zeros((H,W),bool)
        for p in prior: m=p['ok']&~done;last[m]=p['cls'][m]==1;done|=m   # state in the newest clear year before
        A=(cur['cls']==2)&(nval>=P['minvalid'])&(ice.sum(0)>=.5*nval)&last&(ndp-cur['nd']>P['dnd'])
        # D: bright snow that turned dark grey (thin or patchy debris still reads as snow in the snow index); shade is bluer than this
        lbi,_=medmad(np.where(ice,S('lb'),np.float32(np.nan)))
        D=cur['ok']&(nval>=P['minvalid'])&(ice.sum(0)>=.5*nval)&last&(lbi-cur['lb']>P['dlb'])&(cur['lb']<np.log(.36))&(cur['nb0']>P['ng'])
        A=A|D
        # B: bare before and bare now, but brightness or colour moved far beyond the usual year-to-year spread
        bp=np.stack([p['cls']==2 for p in prior]);nb=bp.sum(0);z=np.zeros((H,W),np.float32);dmax=np.zeros((H,W),np.float32)
        for k,fl in (('lb',.10),('col',.05),('nv',.05),('sw',.08)):
            m,sd=medmad(np.where(bp,S(k),np.float32(np.nan)))
            c=cur[k].astype(np.float32);d=c-m;ref=d[(cur['cls']==2)&(nb>=3)][::7];d=d-np.nanmedian(ref) if len(ref)>200 else d
            z+=np.nan_to_num((d/np.maximum(sd,fl))**2);dmax=np.maximum(dmax,np.nan_to_num(np.abs(d)))
        z=np.sqrt(z)
        B=(cur['cls']==2)&(nb>=3)&(nb>=.6*nval)&(z>P['bz'])&(dmax>P['bd'])
    return A,B,ndp,z,nval,lbi
def detect(d,years,win):
    st=np.load(d+'/static.npz');sl=st['sl'];el=st['z'];ice0=st['ice'];di=st['di']
    ker=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(3,3));k5=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5))
    steep=(sl>=30).astype(np.uint8);dst=cv2.distanceTransform(1-steep,cv2.DIST_L2,5).astype(np.float32)*30
    emax=ndi.maximum_filter(el[::3,::3],size=23);emax=cv2.resize(emax,(el.shape[1],el.shape[0]),interpolation=cv2.INTER_NEAREST) # ~1 km radius
    cache={};out=[];labs={}
    def get(y):
        if y not in cache:
            cache[y]=load(d,y,win)
            for q in [q for q in cache if q<y-8]: cache.pop(q)
        return cache[y]
    dkc={}
    def dk(y):   # ground seen dark in either look of year y
        if y not in dkc:
            m=np.zeros(el.shape,bool)
            for q in ('a','b'):
                f='%s/%d%s.npz'%(d,y,q)
                if os.path.exists(f):
                    zf=np.load(f);c,k=zf['comp'],zf['cls'];g=c[1].astype(np.int32)
                    m|=(k==2)|((k==1)&(g+c[2]+c[3]<270)&(c[3]>P['ng']*g))
            dkc[y]=m
            for q in [q for q in dkc if q<y-8]: dkc.pop(q)
        return dkc[y]
    for y in years:
        cur=get(y)
        if cur is None: continue
        prior=[p for p in (get(q) for q in range(y-1,y-1-P['nprior'],-1)) if p is not None and p['ok'].mean()>.01]
        if len(prior)<2: continue
        A,B,ndp,z,nval,lbi=masks(cur,prior);nxt=get(y+1)
        rec=np.zeros(el.shape,np.uint8)
        for q in range(1,5): rec+=dk(y-q)
        bare=cur['cls']==2;pbare=prior[0]['cls']==2
        # how snow-poor is this year around here: share of formerly icy ground that is bare now, 3 km box
        icy=(ndp>.35)&cur['ok'];fa=cv2.boxFilter(A.astype(np.float32),-1,(101,101));fi=cv2.boxFilter(icy.astype(np.float32),-1,(101,101));anom=fa/np.maximum(fi,.02)
        for typ,M in (('A',A),('B',B)):
            m=cv2.medianBlur(M.astype(np.uint8),3);m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,ker)
            core=cv2.morphologyEx(m,cv2.MORPH_OPEN,k5)     # cut thin links and ribbons
            n,lab,stt,cen=cv2.connectedComponentsWithStats(core,connectivity=4)
            for i in np.where(stt[1:,4]>=P['minpx']*.6)[0]+1:
                x0,y0,w,h,a=stt[i];pad=12
                Y0,Y1,X0,X1=max(0,y0-pad),min(lab.shape[0],y0+h+pad),max(0,x0-pad),min(lab.shape[1],x0+w+pad)
                b=lab[Y0:Y1,X0:X1]==i;s=(slice(Y0,Y1),slice(X0,X1))
                g=(cv2.dilate(b.astype(np.uint8),k5)>0)&(m[s]>0);b=g;a=int(b.sum())
                if a<P['minpx']: continue
                u=b.astype(np.uint8);cs,_=cv2.findContours(u,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE);per=sum(cv2.arcLength(c,True) for c in cs)
                big=max(cs,key=cv2.contourArea);hull=cv2.contourArea(cv2.convexHull(big));(rx,ry),(rw,rh),_=cv2.minAreaRect(big)
                dt=cv2.distanceTransform(np.pad(u,1),cv2.DIST_L2,5).max()*30
                ring=(cv2.dilate(u,np.ones((9,9),np.uint8))>0)&~(cv2.dilate(u,ker)>0);rg=ring&cur['ok'][s]
                wide=(cv2.dilate(u,np.ones((25,25),np.uint8))>0)&~b;wo=wide&cur['ok'][s]
                f=lambda q,mm=b:float(np.nanmean(q[s][mm].astype(np.float32))) if mm.any() else np.nan
                e=el[s][b];yy,xx=np.where(b);top=np.argmax(e)
                r=dict(year=y,win=win,typ=typ,px=a,area=a*9e-4,cy=Y0+yy.mean(),cx=X0+xx.mean(),ty=Y0+yy[top],tx=X0+xx[top],
                    comp=4*np.pi*a/max(per,1)**2,solid=a/max(hull,1),elong=max(rw,rh)/max(1,min(rw,rh)),inr=dt,
                    sl=f(sl),flat=float((sl[s][b]<25).mean()),erange=float(np.percentile(e,95)-np.percentile(e,5)),elev=float(e.mean()),elevr=float((el[s][wide]<e.mean()).mean()) if wide.any() else np.nan,
                    dsteep=float(dst[s][b].min()),drop=float(emax[s][b].max()-e.mean()),ice=float(ice0[s][b].mean()),
                    dnd=float(np.nanmean((ndp-cur['nd'])[s][b])),ndp=f(ndp),nd=f(cur['nd']),z=f(z),nv=f(cur['nv']),lb=f(cur['lb']),col=f(cur['col']),sw=f(cur['sw']),
                    ringice=float((cur['cls'][s][rg]==1).mean()) if rg.any() else np.nan,ringnew=float(A[s][rg].mean()) if rg.any() else np.nan,
                    widebare=float((pbare[s][wo]).mean()) if wo.any() else np.nan,anom=f(anom),
                    looks=float((cur['nb'][s][b]/np.maximum(cur['nc'][s][b],1)).mean()),nc=f(cur['nc']),nval=f(nval),
                    lbsd=float(np.nanstd(cur['lb'][s][b].astype(np.float32))),edgebare=float(pbare[s][ring].mean()) if ring.any() else np.nan)
                L=max(rw,rh)*30;ty,tx=int(r['ty']),int(r['tx']);t_=(slice(max(0,ty-10),ty+11),slice(max(0,tx-10),tx+11))
                lc=cur['lb'][s].astype(np.float32);dl=(lbi[s]-lc)
                r.update(rec1=float((rec[s][b]>0).mean()),rec2=float((rec[s][b]>1).mean()),recring=float((rec[s][ring]>0).mean()) if ring.any() else np.nan,tanl=r['erange']/L,topbare=float(pbare[t_].mean()),topsl=float(np.percentile(sl[t_],80)),
                    con=float(np.nanmean(lc[rg])-np.nanmean(lc[b])) if rg.any() else np.nan,dlb=float(np.nanmean(dl[b])),dring=float(np.nanmean(dl[rg])) if rg.any() and np.isfinite(dl[rg]).any() else np.nan,
                    frb=float((cur['cls'][s][b]==2).mean()),ng=f(cur['nb0']),
                    dkwide=float((lc[wo]<np.log(.36)).mean()) if wo.any() else np.nan,pwb=f(lbi,b))
                if nxt is not None:
                    q=b&nxt['ok'][s];r['next']=float((nxt['cls'][s][q]==2).mean()) if q.sum()>20 else np.nan
                else: r['next']=np.nan
                r['cid']=len(out);out.append(r);labs[r['cid']]=(Y0,X0,np.packbits(b),b.shape)
    return pd.DataFrame(out),labs
def unpack(l): return np.unpackbits(l[2])[:l[3][0]*l[3][1]].reshape(l[3]).astype(bool)
