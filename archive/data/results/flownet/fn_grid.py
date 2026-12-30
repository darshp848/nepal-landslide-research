
"""Step 3. 30 m grid of both valleys: routing, 1 km river reaches (nodes), height above river, people, countries."""
import os,sys,time; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, json, zipfile, pandas as pd, shapely, pyarrow.parquet as pq; from fn_core import *; from numba import njit
from rasterio.features import rasterize
D=sys.argv[1]; C=sys.argv[2]; BB=(84.25,27.55,86.05,29.15); E=32645; t0=time.time()
def say(*a): print(round(time.time()-t0),"s",*a,flush=True)
z,T=mosaic(D,[f"{D}/dem_N{a}E0{b}.tif" for a in (27,28,29) for b in (84,85,86)],BB,E); h,w=z.shape; say("dem",z.shape,float(np.nanmin(z)),float(np.nanmax(z)))
zr=carve(z,T,E,D+"/ov_water_main.parquet"); say("carved")
down,order=priority_flood(zr); say("flood"); down=steepest(zr,down,order); acc=accumulate(down,order); dist=dist_out(down,order,w,RES); say("routed")
STR=5.0/9e-4
@njit
def nodes(down,order,acc,dist,zf,STR,step):
    n=down.size; bed=zf.copy(); main=np.full(n,-1,np.int32); node=np.full(n,-1,np.int32)
    for k in range(order.size-1,-1,-1):
        i=order[k]; d=down[i]
        if d>=0 and acc[i]>=STR:
            if bed[i]<bed[d]: bed[d]=bed[i]
            if main[d]<0 or acc[i]>acc[main[d]]: main[d]=i
    nn=0; 
    dn=np.full(400000,-1,np.int32); rep=np.zeros(400000,np.int32)
    for k in range(order.size):
        i=order[k]
        if acc[i]<STR: continue
        d=down[i]
        if d>=0 and node[d]>=0 and main[d]==i and int(dist[i]/step)==int(dist[d]/step): node[i]=node[d]
        else:
            node[i]=nn; dn[nn]=node[d] if d>=0 else -1; rep[nn]=i; nn+=1
    # every other cell takes the river cell it drains to
    riv=np.full(n,-1,np.int32)
    for k in range(order.size):
        i=order[k]
        if node[i]>=0: riv[i]=i
        elif down[i]>=0: riv[i]=riv[down[i]]
    return bed,node,dn[:nn],rep[:nn],riv
bed,node,dn,rep,riv=nodes(down,order,acc,dist,z.ravel(),STR,1000.0); nn=dn.size; say("nodes",nn)
hand=np.full(z.size,np.nan,np.float32); m=riv>=0; hand[m]=np.maximum(z.ravel()[m]-bed[riv[m]],0); cn=np.full(z.size,-1,np.int32); cn[m]=node[riv[m]]
tr=xy(E); 
def rc(lo,la): a,b=~T*tr.transform(lo,la); return int(b)*w+int(a)
def snapto(lo,la,rad=25,amin=100.0):
    i=rc(lo,la); y,x=i//w,i%w; best=None
    for yy in range(max(0,y-rad),min(h,y+rad+1)):
        for xx in range(max(0,x-rad),min(w,x+rad+1)):
            j=yy*w+xx
            if acc[j]*9e-4>=amin:
                q=(yy-y)**2+(xx-x)**2
                if best is None or q<best[0]: best=(q,j)
    return best[1]
pA=path(down,snapto(85.3785,28.2772)); pB=path(down,snapto(84.8850,28.3620)); sA=set(pA.tolist())
j=next(i for i in pB if i in sA); say("confluence at",j//w,j%w)
iA=pA[np.where(pA==j)[0][0]-1]; iB=pB[np.where(pB==j)[0][0]-1]
@njit
def upstream(down,order,o):
    u=np.zeros(down.size,np.uint8); u[o]=1
    for k in range(order.size):
        i=order[k]; d=down[i]
        if d>=0 and u[d]: u[i]=1
    return u
uA=upstream(down,order,iA); uB=upstream(down,order,iB); say("areas km2",uA.sum()*9e-4,uB.sum()*9e-4)
dev=snapto(84.4270,27.7420,40,5000.0)
# people
def pop(p):
    with rasterio.open(p) as s:
        a=s.read(1).astype(np.float32); a[(a==s.nodata)|(a<0)|~np.isfinite(a)]=0
        la=s.transform.f+s.transform.e*(np.arange(a.shape[0])+.5); cell=(111320*abs(s.transform.e))*(111320*s.transform.a*np.cos(np.radians(la)))
        dens=a/cell[:,None]; o=np.zeros((h,w),np.float32); reproject(dens.astype(np.float32),o,src_transform=s.transform,src_crs=s.crs,dst_transform=T,dst_crs=f"EPSG:{E}",resampling=Resampling.nearest)
        return o*900
P=pop(D+"/worldpop_npl.tif"); say("Nepal people on grid",float(P.sum()))
g=shapely.from_wkb(pq.read_table(D+"/ov_country_NP.parquet").to_pandas().geometry.values[0]); g=shapely.transform(g,lambda a:np.column_stack(tr.transform(a[:,0],a[:,1])))
NP=rasterize([(g,1)],out_shape=(h,w),transform=T,fill=0,dtype="uint8"); say("Nepal share",NP.mean())
src="worldpop"
if os.path.exists(D+"/worldpop_chn_win.tif"):
    Q=pop(D+"/worldpop_chn_win.tif"); Q[NP>0]=0; P[NP==0]=0; say("Tibet people on grid",float(Q.sum()),"in valley A",float(Q.ravel()[uA>0].sum())); P=P+Q
else: src="Nepal only"
if len(sys.argv)<4 or sys.argv[3]!="worldpop":   # people = mapped buildings x WorldPop people per building (WorldPop misses known villages)
    b=pq.read_table(D+"/ov_building.parquet")["bbox"].combine_chunks(); f=lambda k:np.asarray(b.field(k)); x0,x1,y0,y1=f("xmin"),f("xmax"),f("ymin"),f("ymax")
    big=(x1-x0)*98300*(y1-y0)*110700>=15; X,Y=tr.transform(((x0+x1)/2)[big],((y0+y1)/2)[big]); cx=((X-T.c)/30).astype(int); cy=((T.f-Y)/30).astype(int); ok=(cx>=0)&(cy>=0)&(cx<w)&(cy<h)
    n=np.bincount((cy*w+cx)[ok],minlength=h*w).reshape(h,w).astype(np.float32); per=float(P[NP>0].sum()/n[NP>0].sum()); say("people per building",per); P=n*per; src="buildings"
np.savez(C+"/grid.npz",z=z,down=down,order=order,acc=acc,dist=dist,bed=bed,node=node.astype(np.int32),dn=dn,rep=rep,hand=hand,cn=cn,uA=uA,uB=uB,pop=P,NP=NP,T=np.array(T)[:6],dev=dev,iA=iA,iB=iB)
say("people within 100 m above rivers: A",float(P.ravel()[(uA>0)&(hand<100)].sum()),"B",float(P.ravel()[(uB>0)&(hand<100)].sum())); print("DONE",src)
