"""Shared pieces: grid, heights, rivers, path network, buildings for one settlement window."""
import json,math,pickle,re,ctypes,numpy as np,rasterio,duckdb,shapely
from rasterio.merge import merge
from rasterio.warp import reproject,Resampling,transform_bounds
from rasterio.transform import from_origin
from rasterio.features import rasterize
from shapely.geometry import LineString,Polygon,Point,MultiLineString
from shapely.ops import linemerge,polygonize,unary_union
from shapely import STRtree
from scipy import ndimage
from scipy.spatial import cKDTree
from pyproj import Transformer
import glob
R=__import__('os').environ.get('ESCAPE_DIR','./work/escape'); C=json.load(open(R+'/escape_config.json')); CRS='EPSG:32645'
TR=Transformer.from_crs(4326,CRS,always_xy=True); BK=Transformer.from_crs(CRS,4326,always_xy=True)
CS=C['grid_m']; HALF=C['window_half_m']; NX=NY=int(2*HALF/CS)
LIB=ctypes.CDLL(R+'/scripts/walk.so')
MAIN=re.compile(r'trishuli|trisuli|bhote ?ko|bhotek|kyirong|gyirong|gandaki|त्रिशुली|त्रिशूली|भोटेकोशी|गण्डकी|吉隆',re.I)
def window(s):
    x,y=TR.transform(s['lon'],s['lat']); x=round(x/CS)*CS; y=round(y/CS)*CS
    return x,y,from_origin(x-HALF,y+HALF,CS,CS)
def dem(s):
    x,y,T=window(s); b=transform_bounds(CRS,4326,x-HALF-300,y-HALF-300,x+HALF+300,y+HALF+300)
    fs=[rasterio.open(f) for f in sorted(glob.glob(R+'/data/Copernicus*.tif'))]
    fs=[f for f in fs if not(f.bounds.right<b[0] or f.bounds.left>b[2] or f.bounds.top<b[1] or f.bounds.bottom>b[3])]
    a,t=merge(fs,bounds=b); z=np.zeros((NY,NX),'f4'); reproject(a[0],z,src_transform=t,src_crs=4326,dst_transform=T,dst_crs=CRS,resampling=Resampling.bilinear)
    n=NX*CS//30+20; T3=from_origin(x-HALF-300,y+HALF+300,30,30); z3=np.zeros((n,n),'f4'); reproject(a[0],z3,src_transform=t,src_crs=4326,dst_transform=T3,dst_crs=CRS,resampling=Resampling.bilinear)
    gx=ndimage.sobel(z3,1)/240; gy=ndimage.sobel(z3,0)/240; sl=np.degrees(np.arctan(np.hypot(gx,gy))).astype('f4')
    s10=np.zeros((NY,NX),'f4'); reproject(sl,s10,src_transform=T3,src_crs=CRS,dst_transform=T,dst_crs=CRS,resampling=Resampling.bilinear)
    return z,s10,T
def osm(i,when): return pickle.load(open(R+'/data/osm_%02d.pkl'%i,'rb'))[when]
def line(o,w):
    p=[(o['node'][r]['lon'],o['node'][r]['lat']) for r in w['refs'] if r in o['node']]
    if len(p)<2: return None
    a=np.array(p); return np.column_stack(TR.transform(a[:,0],a[:,1]))
def walkable(t):
    h=t.get('highway'); return bool(h) and h not in C['not_walkable'] and t.get('area')!='yes' and not(t.get('access') in('no',) and 'foot' not in t)
def rivers(o):
    """river centre lines (id,tags,xy) and river water polygons"""
    L=[(i,w['tags'],line(o,w)) for i,w in o['way'].items() if w['tags'].get('waterway')=='river']; L=[q for q in L if q[2] is not None]
    P=[]; isr=lambda t:t.get('waterway')=='riverbank' or (t.get('natural')=='water' and t.get('water') in('river','rapids'))
    for w in o['way'].values():
        if isr(w['tags']):
            a=line(o,w)
            if a is not None and len(a)>3 and w['refs'][0]==w['refs'][-1]: P.append(Polygon(a).buffer(0))
    bad=0
    for r in o['relation'].values():
        if isr(r['tags']):
            ls=[line(o,o['way'][m]) for k,m,ro in r['mem'] if k=='way' and m in o['way'] and ro!='inner']; ls=[LineString(a) for a in ls if a is not None]
            q=list(polygonize(unary_union(ls))) if ls else []; P+=q; bad+=not q
    return L,P,bad
def main_river(L):
    """main river line, by name; the packet's rivers"""
    return [q for q in L if any(MAIN.search(v) for k,v in q[1].items() if k.startswith('name') or k=='alt_name')]
def level(z,T,M):
    """river points every 10 m with a level that never rises downstream"""
    pts=[];lev=[]; inv=~T
    ml=linemerge(MultiLineString([LineString(a) for _,_,a in M])) if len(M)>1 else LineString(M[0][2])
    for g in(ml.geoms if hasattr(ml,'geoms') else [ml]):
        n=max(2,int(g.length//10)); p=np.array([g.interpolate(d).coords[0] for d in np.linspace(0,g.length,n)])
        c,r=inv*(p[:,0],p[:,1]); c=c.astype(int);r=r.astype(int); ok=(c>=0)&(r>=0)&(c<NX)&(r<NY)
        if ok.sum()<5: continue
        mn=ndimage.minimum_filter(z,size=9,mode='nearest'); v=mn[r[ok],c[ok]]; v=ndimage.median_filter(v,5,mode='nearest')
        if v[-10:].mean()>v[:10].mean(): v=np.minimum.accumulate(v[::-1])[::-1]
        else: v=np.minimum.accumulate(v)
        pts.append(p[ok]);lev.append(v)
    return np.vstack(pts),np.concatenate(lev)
def network(o,z,T,L,P):
    """path network densified to <=10 m. returns node cells, node z, CSR edges with length and crossing flag, and per-way info"""
    tree=[LineString(a) for _,_,a in L]+P; st=STRtree(tree) if tree else None
    inv=~T; nid={}; ncell=[];nz=[];nxy=[];E=[]; ways={}
    def node(key,x,y,zz=None):
        if key in nid: return nid[key]
        c,r=inv*(x,y); c=int(c);r=int(r)
        if not(0<=c<NX and 0<=r<NY): return -1
        nid[key]=len(ncell); ncell.append(r*NX+c); nz.append(z[r,c] if zz is None else zz); nxy.append((x,y)); return nid[key]
    for wid,w in o['way'].items():
        t=w['tags']
        if not walkable(t): continue
        ref=[r for r in w['refs'] if r in o['node']]; a=line(o,w)
        if a is None: continue
        ls=LineString(a); hit=[tree[k] for k in st.query(ls,predicate='intersects')] if st else []
        br=t.get('bridge','no') not in('no',''); tun=t.get('tunnel','no') not in('no','')
        cr=bool(hit) and not tun; seq=[]
        zi=None
        if br or tun:
            def zz(q): c,r=inv*q; c=min(max(int(c),0),NX-1);r=min(max(int(r),0),NY-1); return z[r,c]
            zi=(zz(a[0]),zz(a[-1]),ls.length); 
        d=0
        for j in range(len(a)):
            if j: 
                seg=math.dist(a[j-1],a[j]); m=max(1,math.ceil(seg/CS))
                for q in range(1,m):
                    f=q/m; x=a[j-1][0]+(a[j][0]-a[j-1][0])*f; y=a[j-1][1]+(a[j][1]-a[j-1][1])*f
                    seq.append(node((wid,j,q),x,y,None if zi is None else zi[0]+(zi[1]-zi[0])*(d+seg*f)/zi[2]))
                d+=seg
            seq.append(node(ref[j],a[j][0],a[j][1],None if zi is None else zi[0]+(zi[1]-zi[0])*d/max(zi[2],1e-6)))
        ways[wid]=dict(tags=t,line=ls,cross=cr,bridge=br,first=a[0],last=a[-1])
        for u,v in zip(seq,seq[1:]):
            if u<0 or v<0 or u==v: continue
            f=0
            if cr: f=1 if br else int(any(h.intersects(LineString([nxy[u],nxy[v]])) for h in hit))
            E.append((u,v,max(1.,math.dist(nxy[u],nxy[v])),f))
    n=len(ncell); E=np.array(E) if E else np.zeros((0,4)); 
    u=np.r_[E[:,0],E[:,1]].astype('i4'); v=np.r_[E[:,1],E[:,0]].astype('i4'); l=np.r_[E[:,2],E[:,2]].astype('f4'); f=np.r_[E[:,3],E[:,3]].astype('u1')
    o_=np.argsort(u,kind='stable'); off=np.zeros(n+1,'i4'); np.add.at(off,u+1,1); off=np.cumsum(off).astype('i4')
    return dict(cell=np.array(ncell,'i4'),z=np.array(nz,'f4'),xy=np.array(nxy).reshape(-1,2),off=off,adj=v[o_],src=u[o_],len=l[o_],cross=f[o_],ways=ways)
def zones(z,T,pts,lev):
    """height above the main river, and for each flood height the zone and the safe ground"""
    yy,xx=np.mgrid[0:NY,0:NX]; X=T.c+(xx+.5)*CS; Y=T.f-(yy+.5)*CS
    _,k=cKDTree(pts).query(np.column_stack([X.ravel(),Y.ravel()])); hand=(z.ravel()-lev[k]).reshape(NY,NX).astype('f4')
    c,r=(~T)*(pts[:,0],pts[:,1]); seed=np.zeros((NY,NX),bool); seed[r.astype(int),c.astype(int)]=True
    out={}
    for h in C['heights_m']:
        lab,_=ndimage.label((hand<h)|seed,np.ones((3,3))); ids=np.unique(lab[seed]); fz=np.isin(lab,ids[ids>0])
        sf=(hand>=h+C['safe_margin_m'])&~fz; lb,m=ndimage.label(sf,np.ones((3,3))); sz=np.bincount(lb.ravel()); big=np.flatnonzero(sz*CS*CS>=C['safe_patch_ha']*1e4); big=big[big>0]; out[h]=(fz,np.isin(lb,big))
    return hand,out
def buildings(i,s,o):
    """Overture 2026-11-18 plus pre-flood OSM outlines that overlap none of them; >=15 m2; centre points"""
    b=pickle.load(open(R+'/data/osm_%02d.pkl'%i,'rb'))['bbox']
    q=duckdb.connect().execute("select wkb,src from '%s/data/overture_buildings.parquet'"%R).fetchall()
    G=shapely.from_wkb([bytes(x[0]) for x in q]); c=shapely.get_coordinates(shapely.centroid(G)); k=(c[:,0]>b[0])&(c[:,0]<b[2])&(c[:,1]>b[1])&(c[:,1]<b[3])
    f=lambda a:np.column_stack(TR.transform(a[:,0],a[:,1])); P=[shapely.transform(g,f) for g in G[k]]; src=['overture:'+str(x[1]) for x,kk in zip(q,k) if kk]
    st=STRtree(P); add=[]
    for w in o['way'].values():
        if w['tags'].get('building','no')!='no' and w['refs'][0]==w['refs'][-1]:
            a=line(o,w)
            if a is not None and len(a)>3:
                g=Polygon(a).buffer(0)
                if g.area>0 and not len(st.query(g,predicate='intersects')): add.append(g)
    P+=add; src+=['osm_before_only']*len(add); ar=np.array([g.area for g in P]); xy=shapely.get_coordinates(shapely.centroid(np.array(P,dtype=object)))
    k=ar>=C['min_building_m2']; xy=xy[k]; src=np.array(src)[k]
    al=C['settlements']+C['other_places']; pt=np.array([TR.transform(p['lon'],p['lat']) for p in al]); d=np.hypot(xy[:,None,0]-pt[None,:,0],xy[:,None,1]-pt[None,:,1])
    m=(d[:,i]<=C['radius_m'])&(d.argmin(1)==i); return xy[m],src[m]
def cost(d,dz,f=None,v0=1.0,floor=True):
    f=C['tobler']['offpath_factor'] if f is None else f
    if d<=0: return 0.
    t=d/(f*v0*math.exp(-3.5*abs(dz/d+.05))/math.exp(-.175))
    return min(t,max(d/(f*v0),abs(dz)/(C['climb_floor_m_per_h_at_1p4']/3600*v0/1.4))) if floor else t
def solve(z,ok,safe,K,net,fl,drop,v0=1.0,floor=True):
    p=lambda a,t:a.ctypes.data_as(ctypes.POINTER(t)); f,u,ii=ctypes.c_float,ctypes.c_ubyte,ctypes.c_int; n=len(net['cell'])
    Tc=np.zeros(NX*NY,'f4');X=np.zeros(NX*NY,'u1');B=np.zeros(NX*NY,'f4');Tn=np.zeros(max(n,1),'f4');XN=np.zeros(max(n,1),'u1');BN=np.zeros(max(n,1),'f4'); ok=np.ascontiguousarray(ok,'u1');safe=np.ascontiguousarray(safe,'u1'); fl=np.ascontiguousarray(fl,'u1')
    w=C['climb_floor_m_per_h_at_1p4']/3600*v0/1.4 if floor else 0.
    e=LIB.solve(NX,NY,ctypes.c_double(CS),p(z,f),p(ok,u),p(safe,u),K,n if K>=0 else 0,p(net['cell'],ii),p(net['z'],f),p(net['off'],ii),p(net['adj'],ii),p(net['len'],f),p(fl,u),drop,ctypes.c_double(v0),ctypes.c_double(C['tobler']['offpath_factor']),ctypes.c_double(w),p(Tc,f),p(X,u),p(B,f),p(Tn,f),p(XN,u),p(BN,f))
    assert e==0; Tc[Tc>1e30]=np.inf; Tn[Tn>1e30]=np.inf; return Tc,X,B,Tn[:n],XN[:n],BN[:n]
