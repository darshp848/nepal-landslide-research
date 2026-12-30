import sys,os; sys.path.insert(0,'./work/results/nepalpast2/scripts'); W=os.environ['CS_WORKDIR']+'/.cache'
import match,sheets,pandas as pd,numpy as np
from pyproj import Transformer
reg=sheets.Region(W+'/glba2'); g=match.glba(W); g=g[g.t1>='1986-06-01']; g=g[g['area']>=.3].copy(); a=g['area'].values.copy(); g=g.to_crs(32608); m=reg.m['transform']
rows=[]
for (i,e),ar in zip(g.iterrows(),a):
    b=e.geometry.bounds; cx=((b[0]+b[2])/2-m[2])/30; cy=(m[5]-(b[1]+b[3])/2)/30; half=max(50,.8*max(b[2]-b[0],b[3]-b[1])/30)
    r,_=sheets.row(reg,e.id[5:]+' %.1f'%ar,cx,cy,half,e.t0.toordinal(),e.t1.toordinal()); rows.append(r)
for k in range(0,len(rows),16): sheets.sheet(rows[k:k+16],W+f'/ev{k//16}.jpg')
print(len(rows))
