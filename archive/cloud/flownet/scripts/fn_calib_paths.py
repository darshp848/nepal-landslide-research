
"""Step 2a. River paths of the pre-2026 fit events from the DEM."""
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, json; from fn_core import *
D=sys.argv[1]; C=sys.argv[2]; os.makedirs(C,exist_ok=True)
def snap(acc,r,c,rad):
    y0,x0=max(r-rad,0),max(c-rad,0); s=acc[y0:r+rad+1,x0:c+rad+1]; k=np.unravel_index(np.argmax(s),s.shape); return y0+k[0],x0+k[1]
EV={
 "chamoli":dict(tiles=["N30E079"],bbox=(79.45,30.25,79.95,30.70),epsg=32644,src=(79.732,30.376),
    pts={"Rishiganga HPP (Raini)":(79.6975,30.4865),"Tapovan barrage":(79.6270,30.4925),"Joshimath (Vishnuprayag)":(79.5755,30.5625)},end=(79.5755,30.5625)),
 "seti":dict(tiles=["N28E083","N28E084"],bbox=(83.80,28.15,84.25,28.62),epsg=32645,src=(84.0600,28.5270),
    pts={"Kharapani":(83.9570,28.3590),"Seti dam, Pokhara":(83.9745,28.2470)},end=(83.9745,28.2470)),
 "lhonak":dict(tiles=["N27E088","N28E088"],bbox=(88.10,27.50,88.80,28.10),epsg=32645,src=(88.2060,27.9075),
    pts={"Chungthang":(88.6460,27.6030)},end=(88.6460,27.6030)),
}
for n,e in EV.items():
    z,T=mosaic(D,[f"{D}/dem_{t}.tif" for t in e["tiles"]],e["bbox"],e["epsg"]); tr=xy(e["epsg"])
    zr=carve(z,T,e['epsg'],f"{D}/ov_water_{ {'seti':'main'}.get(n,n) }.parquet"); down,order=priority_flood(zr); down=steepest(zr,down,order); acc=accumulate(down,order).reshape(z.shape); h,w=z.shape
    rc=lambda lo,la:(lambda q:(int(q[1]),int(q[0])))(~T*tr.transform(lo,la))
    r,c=rc(*e["src"]); 
    if n=="lhonak": r,c=snap(acc,r,c,20)
    P=path(down,r*w+c); dd=np.hypot(np.diff(P//w),np.diff(P%w))*RES; d=np.concatenate([[0],np.cumsum(dd)]); zz=mono(z.ravel()[P]); a=acc.ravel()[P]*9e-4
    if n=="seti":   # the slot gorge is not in the DEM and the traced path wanders 22 km for 7.7 km as the crow flies: set it so that
        a0,a1=5800.0,27500.0; L=28000.0-(40810.0-a1)-a0        # Kharapani is 28 km from the source (published 26 km, ICIMOD; 29 km, NASA)
        d=np.where(d<a0,d,np.where(d<a1,a0+(d-a0)*L/(a1-a0),d-(a1-a0)+L))
    out={}
    for k,(lo,la) in e["pts"].items():
        rr,cc=rc(lo,la); s=np.hypot(P//w-rr,P%w-cc)*RES; j=int(np.argmin(s)); out[k]=[float(d[j]),float(s[j]),float(zz[j])]
    print(n,z.shape,"start z",round(float(zz[0])),{k:[round(x/1000,2) for x in v[:2]]+[round(v[2])] for k,v in out.items()},flush=True)
    np.savez_compressed(f"{C}/path_{n}.npz",d=d,z=zz,a=a,E=P%w,N=P//w,pts=json.dumps(out))
print("DONE")
