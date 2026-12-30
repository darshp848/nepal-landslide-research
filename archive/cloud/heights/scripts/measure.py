"""Alignment and measurement of one strip pair. Knows nothing about which footprint is the failure."""
from geo import *
from shapely import wkt
P=2.0
CFG=dict(coreg_cell=8,slope_lo=8,slope_hi=45,dh_max=50,iters=12,min_stable_km2=0.5,dh_cut=60,
         thirds_valid=0.5,min_cells=12,chip=64,step=32,search=10,ncc=0.4,chip_valid=0.7,min_chips=4,max_chips=80,hs_sigma=1.0)
if os.environ.get('HEIGHTS_CFG'): CFG.update(json.loads(os.environ['HEIGHTS_CFG']))   # used only while tuning on the three tuning sites
def read_strip(url,b):
    n=int(round((b[2]-b[0])/P)); r={}
    for k,f in(('dem',-9999.),('bitmask',1),('matchtag',0)):
        for t in range(5):
            try:
                with rasterio.open('/vsicurl/'+url+f'_{k}.tif') as d:
                    assert abs(d.res[0]-2)<1e-6
                    w=from_bounds(*b,d.transform); w=rasterio.windows.Window(round(w.col_off),round(w.row_off),n,n)
                    ox,oy=d.transform*(w.col_off,w.row_off)
                    H,W=d.shape; a=np.full((n,n),f,d.dtypes[0])
                    r0,c0=max(0,w.row_off),max(0,w.col_off); r1,c1=min(H,w.row_off+n),min(W,w.col_off+n)
                    if r1>r0 and c1>c0: a[r0-w.row_off:r1-w.row_off,c0-w.col_off:c1-w.col_off]=d.read(1,window=rasterio.windows.Window(c0,r0,c1-c0,r1-r0))
                    r[k]=a; r['org']=(ox,oy)
                break
            except AssertionError: raise
            except Exception as e:
                if t==4: raise
                time.sleep(3*(t+1))
    z=r['dem'].astype('f4'); fin=z>-9000; v=fin&(r['bitmask']==0)&(r['matchtag']>0)
    z[~fin]=np.nan
    return z,v,r['org']
def block(z,v,q):
    n=z.shape[0]//q; zz=np.where(v,z,0)[:n*q,:n*q].reshape(n,q,n,q).sum((1,3)); c=v[:n*q,:n*q].reshape(n,q,n,q).sum((1,3))
    with np.errstate(all='ignore'): return np.where(c>=q*q/2,zz/np.maximum(c,1),np.nan)
def nmad(x): m=np.median(x); return 1.4826*np.median(abs(x-m))
def shift(z,v,dx,dy):
    """value of the raster at (x+dx, y+dy), metres on the grid; bilinear, valid only where all inputs are valid"""
    n=z.shape[0]; yy=np.arange(n,dtype='f4')-dy/P; xx=np.arange(n,dtype='f4')+dx/P
    mx,my=[q.astype('f4') for q in np.meshgrid(xx,yy)]; f=np.isfinite(z)
    a=cv2.remap(np.where(f,z,0).astype('f4'),mx,my,cv2.INTER_LINEAR,borderValue=0); w=cv2.remap(f.astype('f4'),mx,my,cv2.INTER_LINEAR,borderValue=0)
    vv=cv2.remap(v.astype('f4'),mx,my,cv2.INTER_LINEAR,borderValue=0)
    return np.where(w>0.999,a,np.nan).astype('f4'),vv>0.75
def coreg(z1,v1,z2,v2,stable8):
    """Nuth & Kaab (2011) alignment in its linear form: dh = -d.grad(z) + c on stable ground, repeated with outliers removed"""
    q=CFG['coreg_cell']//2; cell=CFG['coreg_cell']; a=block(z1,v1,q); tot=np.zeros(2); c=0.
    gy,gx=np.gradient(a,cell); gy=-gy; sl=np.degrees(np.arctan(np.hypot(gx,gy)))
    base=stable8&np.isfinite(gx+gy)&(sl>=CFG['slope_lo'])&(sl<=CFG['slope_hi'])
    info={}
    # whole-pixel start: search +-24 m on the coarse grid for the smallest spread
    b0=block(z2,v2,q); best=(1e9,0,0)
    for i in range(-3,4):
        for j in range(-3,4):
            d=np.roll(b0,(i,j),(0,1))-a; x=d[base&np.isfinite(d)]
            if len(x)<500: continue
            s=nmad(x)
            if s<best[0]: best=(s,j*-cell,i*cell)
    if best[0]>1e8: return None
    tot[:]=best[1],best[2]
    for it in range(CFG['iters']):
        zz,vv=shift(z2,v2,*tot); d=block(zz,vv,q)-a; m=base&np.isfinite(d); x=d[m]; med=np.median(x)
        k=abs(d-med)<min(CFG['dh_max'],max(3*nmad(x),1.0)); m&=k
        if m.sum()<300: return None
        A=np.c_[-gx[m],-gy[m],np.ones(m.sum())]; y=d[m]
        for _ in range(3):
            s,*_r=np.linalg.lstsq(A,y,rcond=None); r=y-A@s; g=abs(r)<2.5*nmad(r)+1e-6; A,y=A[g],y[g]
        # z2c(x)=z2(x+t). If dh = -d.grad + c then z2 is displaced by +d, so read it at x+d
        tot+=s[:2]; 
        if np.hypot(*s[:2])<0.03: break
    zz,vv=shift(z2,v2,*tot); d=block(zz,vv,q)-a; m=base&np.isfinite(d)&(abs(d-np.nanmedian(d[base]))<CFG['dh_max']); c=float(np.median(d[m]))
    info=dict(dx=float(tot[0]),dy=float(tot[1]),dz=c,nmad_before=float(best[0]),nmad_after=float(nmad(d[m])),stable_km2=float(m.sum()*cell**2/1e6),iters=it+1)
    return zz-c,vv,info
def hill(z,az):
    f=np.isfinite(z); w=np.where(f,z,np.nanmedian(z)).astype('f4'); w=cv2.GaussianBlur(w,(0,0),CFG['hs_sigma'])
    gx=cv2.Sobel(w,cv2.CV_32F,1,0,ksize=3)/(8*P); gy=-cv2.Sobel(w,cv2.CV_32F,0,1,ksize=3)/(8*P)
    a=np.radians(az); e=np.radians(45); n=np.sqrt(1+gx*gx+gy*gy)
    return ((np.cos(e)*(-gx*np.sin(a)-gy*np.cos(a))+np.sin(e))/n).astype('f4')
def sbp(l,c,r):
    d=l-2*c+r; return 0. if d>=0 else float(np.clip(.5*(l-r)/d,-.5,.5))
def chip_shift(H1,H2,v1,v2,r,c):
    h=CFG['chip']//2; s=CFG['search']; n=v1.shape[0]
    if r-h-s<0 or c-h-s<0 or r+h+s>n or c+h+s>n: return None
    if v1[r-h:r+h,c-h:c+h].mean()<CFG['chip_valid'] or v2[r-h:r+h,c-h:c+h].mean()<CFG['chip_valid']: return None
    R=sum(cv2.matchTemplate(b[r-h-s:r+h+s,c-h-s:c+h+s],a[r-h:r+h,c-h:c+h],cv2.TM_CCOEFF_NORMED) for a,b in zip(H1,H2))/len(H1)
    i,j=divmod(int(R.argmax()),R.shape[1])
    if R[i,j]<CFG['ncc'] or i in(0,2*s) or j in(0,2*s): return None
    return ((j+sbp(R[i,j-1],R[i,j],R[i,j+1])-s)*P, -(i+sbp(R[i-1,j],R[i,j],R[i+1,j])-s)*P, float(R[i,j]))
class Pair:
    def __init__(s,p,T,excl,raw=None):
        """p: pair record; T: 10 m terrain; excl: 10 m mask of every known failure and of the scar surroundings"""
        s.T=T; h=T['half']-100; b=(round((T['cx']-h)/P)*P,round((T['cy']-h)/P)*P); n=int(2*h/P)//4*4
        s.b=(b[0],b[1],b[0]+n*P,b[1]+n*P)
        s.raw=raw or (read_strip(p['s1'],s.b),read_strip(p['s2'],s.b))
        s.n=n; m=n//4; ox,oy=s.raw[0][2]; s.org=(ox,oy)
        # stable ground on the 8 m grid
        yy=oy-(np.arange(m)+.5)*8; xx=ox+(np.arange(m)+.5)*8
        rr=((T['cy']+T['half']-yy)//G).astype(int); cc=((xx-(T['cx']-T['half']))//G).astype(int); s.ix=np.ix_(rr,cc)
        s.z10=T['z'][s.ix]; okc=lambda a: a[s.ix]
        free=~(okc(T['ice'])|okc(T['water'])|okc(excl)); nt=free&~okc(T['tree'])
        s.icefree=free; s.slope8=okc(T['slope'])
        v=(~np.isnan(block(s.raw[0][0],s.raw[0][1],4)))&(~np.isnan(block(s.raw[1][0],s.raw[1][1],4)))
        A=CFG['min_stable_km2']*1e6/64
        ss=(s.slope8>=8)&(s.slope8<=45)&v
        s.kind='bare ground' if (nt&ss).sum()>=A else 'ground with trees' if (free&ss).sum()>=A else 'all ground, ice included'
        s.stable=nt if s.kind=='bare ground' else free if s.kind=='ground with trees' else ~(okc(T['water'])|okc(excl))
        s.excl8=okc(excl)
    def align(s,z2=None,shifts=True):
        (z1,v1,_),(zz,v2,_)=s.raw; z2=zz if z2 is None else z2
        r=coreg(z1,v1,z2,v2,s.stable)
        if r is None: return None
        z2c,v2c,s.info=r; s.info['stable_kind']=s.kind
        d=z2c-z1; ok=v1&v2c&np.isfinite(d)&(abs(d)<CFG['dh_cut'])
        n=s.n//4; D=np.where(ok,d,np.nan).reshape(n,4,n,4).transpose(0,2,1,3).reshape(n,n,16)
        cnt=np.isfinite(D).sum(2)
        import warnings
        with warnings.catch_warnings(): warnings.simplefilter('ignore'); D=np.nanmedian(D,2)
        D[cnt<8]=np.nan; s.dh=D.astype('f4')
        if shifts:
            s.H1=[hill(z1,a) for a in(315,45)]; s.H2=[hill(z2c,a) for a in(315,45)]; s.v1,s.v2c=v1,v2c
            I=np.argwhere(s.stable&(s.slope8>=15)); rng=np.random.default_rng(1); V=[]
            for i,j in I[rng.permutation(len(I))[:900]]:
                q=chip_shift(s.H1,s.H2,v1,v2c,int(i)*4+2,int(j)*4+2)
                if q: V.append(q)
            V=np.array(V).reshape(-1,3); s.v0=np.median(V[:,:2],0) if len(V)>=30 else np.zeros(2)
            s.info.update(stable_chips=len(V),shift_bias=[float(x) for x in s.v0],shift_nmad=float(np.hypot(nmad(V[:,0]),nmad(V[:,1]))) if len(V)>=30 else None)
        return s.info
    def cells(s,poly):
        x0,y0,x1,y1=poly.bounds; ox,oy=s.org; n=s.n//4
        c0,c1=max(0,int((x0-ox)//8)),min(n,int((x1-ox)//8)+1); r0,r1=max(0,int((oy-y1)//8)),min(n,int((oy-y0)//8)+1)
        if c1<=c0 or r1<=r0: return None
        m=rasterize([(poly,1)],(r1-r0,c1-c0),transform=from_origin(ox+c0*8,oy-r0*8,8,8),fill=0,dtype='uint8')==1
        return slice(r0,r1),slice(c0,c1),m
    def heights(s,poly):
        """mean change of the upper third, lower third and whole footprint (thirds by area, ranked by Copernicus height)"""
        a,b,m=s.cells(poly); z=s.z10[a,b][m]; d=s.dh[a,b][m]; t1,t2=np.percentile(z,[33.333,66.667])
        r={}
        for k,q in(('up',z>=t2),('low',z<=t1),('all',np.ones(len(z),bool))):
            x=d[q]; f=np.isfinite(x); r[k+'_valid']=float(f.mean()); r[k]=float(x[f].mean()) if f.sum()>=CFG['min_cells'] else None
        r['ok']=bool(r['up'] is not None and r['low'] is not None and r['up_valid']>=CFG['thirds_valid'] and r['low_valid']>=CFG['thirds_valid'])
        return r
    def slide(s,poly,az):
        """median downslope movement of the shaded relief; az = downslope grid azimuth"""
        ox,oy=s.org; x0,y0,x1,y1=poly.bounds; st=CFG['step']*P; g=[]
        for x in np.arange(x0+st/2,x1,st):
            for y in np.arange(y0+st/2,y1,st):
                if poly.contains(sg.Point(x,y)): g.append((x,y))
        if len(g)>CFG['max_chips']: g=[g[i] for i in np.linspace(0,len(g)-1,CFG['max_chips']).astype(int)]
        q=[chip_shift(s.H1,s.H2,s.v1,s.v2c,int((oy-y)/P),int((x-ox)/P)) for x,y in g]; V=np.array([v for v in q if v]).reshape(-1,3)
        r=dict(chips=len(g),chips_ok=len(V)); r['ok']=len(V)>=max(CFG['min_chips'],0.3*len(g))
        if len(V):
            a=np.radians(az); w=V[:,:2]-s.v0; k=s.T['k']
            r['down']=float(np.median(w@[np.sin(a),np.cos(a)])/k); r['cross']=float(np.median(w@[np.cos(a),-np.sin(a)])/k); r['ncc']=float(np.median(V[:,2]))
        return r
    # ---- planted changes, put into the raw later strip before it is aligned
    def plant(s,items):
        """items: (poly, az, kind, size); kind 'height' lowers the top third by size and raises the bottom third; 'shift' slides the surface downslope"""
        z=s.raw[1][0].copy(); ox,oy=s.org
        zc=cv2.resize(np.nan_to_num(s.z10,nan=0).astype('f4'),(s.n,s.n),interpolation=cv2.INTER_LINEAR)
        for poly,az,kind,h in items:
            x0,y0,x1,y1=poly.buffer(30).bounds; c0,c1=max(0,int((x0-ox)/P)),min(s.n,int((x1-ox)/P)); r0,r1=max(0,int((oy-y1)/P)),min(s.n,int((oy-y0)/P))
            m=rasterize([(poly,1)],(r1-r0,c1-c0),transform=from_origin(ox+c0*P,oy-r0*P,P,P),fill=0,dtype='uint8')
            w=z[r0:r1,c0:c1]
            if kind=='height':
                e=zc[r0:r1,c0:c1]; t1,t2=np.percentile(e[m==1],[33.333,66.667]); f=np.clip((e-(t1+t2)/2)/max((t2-t1)/2,.1),-1,1)
                w-=np.where(m==1,h*f,0).astype('f4')
            else:
                k=s.T['k']; a=np.radians(az); dx,dy=h*k*np.sin(a),h*k*np.cos(a)
                W=cv2.GaussianBlur(rasterize([(poly.buffer(10),1)],m.shape,transform=from_origin(ox+c0*P,oy-r0*P,P,P),fill=0,dtype='uint8').astype('f4'),(0,0),3)
                yy,xx=np.mgrid[0:w.shape[0],0:w.shape[1]].astype('f4')
                f=np.isfinite(w); zz=np.where(f,w,np.nanmedian(w)).astype('f4')
                mv=cv2.remap(zz,(xx-dx/P*W).astype('f4'),(yy+dy/P*W).astype('f4'),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
                e=s.T['slope']; sl=s.slope8[s.cells(poly)[0],s.cells(poly)[1]][s.cells(poly)[2]].mean()
                w[f]=(mv-W*h*np.tan(np.radians(sl)))[f]
        return z
