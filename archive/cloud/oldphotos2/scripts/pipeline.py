"""Choice of scenes, control slopes and the slope speed estimate. All rules used by the frozen run live here."""
from lib import *
PERIODS={'P1':(19880101,19990630),'P2':(19990701,20100630),'P3':(20100701,20150630),'P4':(20150701,20260825)}
BAND={'LT05':'B5','LE07':'B8','LC08':'B8','S2':'nir'}
HOUR={'LT05':9.6,'LE07':10.3,'LC08':10.5,'S2':10.8}
def scored(sensor,items,cx,cy,epsg,workers=16):
    f=(lambda s:score_s2(s,cx,cy,epsg)) if sensor=='S2' else (lambda b:score_landsat(b,cx,cy,epsg))
    with ThreadPoolExecutor(workers) as ex: r=list(ex.map(f,items))
    out=[]
    for s,q in zip(items,r):
        if q is None: continue
        d=s['date'] if sensor=='S2' else lname(s)[1]
        out.append(dict(item=s,date=d,**q,score=q['cloud']+.5*q['snow']+q['fill']))
    return out
def season(sc,lat,sl,asp,sensor,width=80,maxfill=.35,lit=.15):
    """day-of-year window with most clear, lit scenes over the whole record"""
    good=[s for s in sc if s['cloud']<=.2 and s['fill']<=maxfill]; best=(-1,None)
    for c in range(1,366,5):
        il,el=illum(lat,c,HOUR[sensor],sl,asp)
        if el<25 or il<lit: continue
        v=sum(1-s['snow'] for s in good if abs((doy(s['date'])-c+182)%365-182)<=width/2)
        if v>best[0]: best=(v,c)
    return best[1] if best[1] or lit<0 else season(sc,lat,sl,asp,sensor,width,maxfill,-9)   # slope never sunlit at overpass: drop the light rule
def pick(sc,c,a,b,n=8,width=80,maxfill=.35,maxcloud=.35):
    """clearest n scenes in the first 45 % and the last 45 % of the usable dates between a and b"""
    g=[s for s in sc if a<=int(s['date'])<=b and s['cloud']<=maxcloud and s['fill']<=maxfill and c and abs((doy(s['date'])-c+182)%365-182)<=width/2]
    if len(g)<2: return [],[]
    t=[yr(s['date']) for s in g]; lo,hi=min(t),max(t); sp=hi-lo
    if sp<.9: return [],[]
    k=lambda s:s['score']; E=sorted([s for s,x in zip(g,t) if x<=lo+.45*sp],key=k)[:n]; L=sorted([s for s,x in zip(g,t) if x>=hi-.45*sp],key=k)[:n]
    return E,L
def fetch(site,sensor,picks,bounds,epsg,band=None,workers=4):
    d=f'{CACHE}/img/{site}'; os.makedirs(d,exist_ok=True); band=band or BAND[sensor]
    def f(s):
        it=s['item']; stem=f"{d}/{sensor}_{s['date']}_{band}"; u=it[band] if sensor=='S2' else lurl(it,band)
        return stem if crop(u,stem,bounds,epsg) else None
    with ThreadPoolExecutor(workers) as ex: return list(ex.map(f,picks))
def ice_fn(ter):
    x0,y0,res,_=ter['meta']; ic=ter['ice']
    def f(m):
        h,w=m['shape']; M=np.array([[m['res']/res,0,(m['x0']+m['res']/2-x0)/res-.5],[0,m['res']/res,(y0-m['y0']+m['res']/2)/res-.5]],np.float32)
        return cv2.warpAffine(ic,M,(w,h),flags=cv2.INTER_NEAREST|cv2.WARP_INVERSE_MAP,borderValue=0)
    return f
# ---------- measuring
WIN={'LT05':16,'LE07':24,'LC08':24,'S2':32}; CCMIN=.4; STEP=90.; BGR=4000.; BGMIN=12
def poly_points(poly,step=STEP):
    x0,y0,x1,y1=poly.bounds; X,Y=np.meshgrid(np.arange(x0+step/2,x1,step),np.arange(y0+step/2,y1,step)); m=shapely.contains_xy(poly,X,Y); return np.c_[X[m],Y[m]]
def ter_at(ter,name,xy):
    x0,y0,res,_=ter['meta']; c=np.floor((xy[:,0]-x0)/res).astype(int); r=np.floor((y0-xy[:,1])/res).astype(int); a=ter[name]; ok=(c>=0)&(r>=0)&(c<a.shape[1])&(r<a.shape[0]); o=np.full(len(xy),np.nan); o[ok]=a[r[ok],c[ok]]; return o
def bg_points(ter,cx,cy,half,exclude=None,step=800.,maxslope=30.):
    g=np.arange(-half+step,half,step); X,Y=np.meshgrid(cx+g,cy+g); p=np.c_[X.ravel(),Y.ravel()]
    k=(ter_at(ter,'ice',p)==0)&(ter_at(ter,'slope',p)<maxslope)&(ter_at(ter,'H',p)>1)
    if exclude is not None: k&=~shapely.contains_xy(exclude,p[:,0],p[:,1])
    return p[k]
def measure_pair(sa,sb,sensor,icef,slopes_pts,bgp,centres,w=None,ccmin=CCMIN,bgr=BGR):
    """displacement (east, north, metres) of every slope between two images, minus nearby gentle ground"""
    A,MA=prep(sa,sensor,icef); B,MB=prep(sb,sensor,icef); m=json.load(open(sa+'.json')); m2=json.load(open(sb+'.json')); assert (m['x0'],m['y0'],m['res'])==(m2['x0'],m2['y0'],m2['res']),(sa,sb)
    P=np.vstack(slopes_pts+[bgp]); X=np.floor((P[:,0]-m['x0'])/m['res']); Y=np.floor((m['y0']-P[:,1])/m['res'])
    dx,dy,cc,vf=track(np.asarray(A),np.asarray(B),np.asarray(MA),np.asarray(MB),X,Y,w or WIN[sensor]); r=m['res']; E,N=dx*r,-dy*r; ok=np.nan_to_num(cc)>=ccmin
    nb=len(bgp); be,bn_,bo=E[-nb:],N[-nb:],ok[-nb:]; bx=bgp[bo]; be,bn_=be[bo],bn_[bo]; D=np.full((len(slopes_pts),6),np.nan,np.float32); i=0
    for k,q in enumerate(slopes_pts):
        s=slice(i,i+len(q)); i+=len(q); o=ok[s]; D[k,2]=o.mean() if len(o) else 0
        if o.sum()<max(5,.4*len(q)): continue
        d2=((bx-centres[k])**2).sum(1); j=np.where(d2<bgr**2)[0]
        if len(j)<BGMIN: j=np.where(d2<4*bgr**2)[0]      # widen from 4 to 8 km where gentle ground is scarce
        if len(j)<BGMIN: continue
        D[k,0]=np.median(E[s][o])-np.median(be[j]); D[k,1]=np.median(N[s][o])-np.median(bn_[j]); D[k,3]=np.median(cc[s][o]); D[k,4]=np.median(be[j]); D[k,5]=np.median(bn_[j])
    return D
def slope_speed(D,dT,ref,dirs):
    """D: pairs x slopes x (E,N); ref: slopes used to judge how noisy each pair is. Weighted median of d/dt, weight dt/noise."""
    d=D[...,0]*dirs[:,0]+D[...,1]*dirs[:,1]; med=np.nanmedian(d[:,ref],1); sg=1.4826*np.nanmedian(abs(d[:,ref]-med[:,None]),1); n=np.isfinite(d[:,ref]).sum(1); w=np.where((n>=10)&(sg>0),dT/np.maximum(sg,1e-3),0); v=np.full(d.shape[1],np.nan)
    for k in range(d.shape[1]):
        o=np.isfinite(d[:,k])&(w>0)
        if o.sum()>=4: v[k]=wmedian(d[o,k]/dT[o],w[o])
    return v,sg
