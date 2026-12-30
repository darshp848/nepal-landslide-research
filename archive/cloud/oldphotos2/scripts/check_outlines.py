"""Contact sheets: drawn outline on the first clear picture after the failure (and the picture before)."""
import sys,json,datetime as dt,numpy as np,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from concurrent.futures import ThreadPoolExecutor
from pyproj import Transformer
import chips; from outlines2 import D,ll
def one(k):
    lon,lat,d,p=D[k]; P=ll(lon,lat,p); c=P.centroid; T=Transformer.from_crs(4326,f'+proj=laea +lat_0={c.y} +lon_0={c.x} +datum=WGS84',always_xy=True); xy=np.array([T.transform(a,b) for a,b in P.exterior.coords]); half=max(600,np.abs(xy).max()*1.9); D0=dt.date.fromisoformat(d); g=lambda n:(D0+dt.timedelta(days=n)).isoformat(); r=[]
    for a,b in ((-1100,-3),(3,1600 if k.startswith('guins') else 500)):
        try: r.append(chips.best(c.x,c.y,half,g(a),g(b),n=360))
        except Exception as e: r.append(None)
    try: H=chips.dem(c.x,c.y,half,200)
    except Exception: H=None
    return k,xy,half,r,H
ks=[k for k in D if len(sys.argv)<3 or k in sys.argv[2:]]
with ThreadPoolExecutor(6) as ex: R=list(ex.map(one,ks))
for s in range(0,len(R),9):
    fig,ax=plt.subplots(3,6,figsize=(21,10.8),layout='constrained'); [a.axis('off') for a in ax.ravel()]
    for j,(k,xy,h,r,H) in enumerate(R[s:s+9]):
        for m in (0,1):
            a=ax[j//3,2*(j%3)+m]
            if r[m]: a.imshow(r[m][0],extent=(-h,h,-h,h))
            if H is not None: a.contour(np.linspace(-h,h,200),np.linspace(h,-h,200),H,levels=np.arange(0,9000,50),colors='yellow',linewidths=.3,alpha=.6)
            a.plot(xy[:,0],xy[:,1],'r',lw=1.2); a.set_title(f"{k} {'before' if m==0 else 'after'} half {h:.0f}",fontsize=9)
    fig.savefig(f'{sys.argv[1]}_{s//9}.png',dpi=95); plt.close(fig); print(s)
