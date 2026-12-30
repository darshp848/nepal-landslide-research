"""Descriptive spatial comparison only. Targets selected elsewhere. Overlapping rings."""
import csv,math,sys
from pathlib import Path
import numpy as np
from scipy.ndimage import distance_transform_edt
from fixed import arrays
D=Path(__file__).resolve().parent
rows=list(csv.DictReader(open(D/'radar.csv')))
out=[]
for k,t in [('P179','048'),('P179','098'),('P523','048'),('P523','098'),('P523','149')]:
 group=[v for v in rows if v['site']==k and v['track']==t and v['why']=='ok' and v['start']>='20260629' and v['end']<='20261217']
 stack=[]
 for v in group:
  f=D.parent/'Lband'/('_'.join(v[h] for h in ('track','start','end','series'))+'.npz')
  gg,m,a,ctrl=arrays(f,k)
  if stack:assert grid==gg
  grid=gg;stack.append(m)
 s=np.sum(stack,axis=0)
 for i in range(-1,16):
  angle=2*math.pi*i/16
  x,y=(0,0) if i<0 else (round(15*math.sin(angle)),round(-15*math.cos(angle)))
  b=np.roll(a,(y,x),axis=(0,1));d=distance_transform_edt(~b)*80
  assert min(d[0].min(),d[-1].min(),d[:,0].min(),d[:,-1].min())>480
  ring=(d>160)&(d<=480)
  M=s[np.isfinite(s)&b];B=s[np.isfinite(s)&ring]
  med=lambda z:round(float(np.median(z)),3) if len(z) else ''
  out.append(dict(site=k,track=t,location='origin' if i<0 else str(i),dx_m=x*80,dy_m=-y*80,n=len(M),possible=b.sum(),reference=len(B),target_mm=med(M),ring_mm=med(B),contrast_mm=round(float(np.median(M)-np.median(B)),3) if len(M) and len(B) else '',eligible=int(len(M)>=max(4,math.ceil(.4*b.sum())) and len(B)>=20)))
with open(D/'placebo.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
for r in out:
 if r['location']!='origin':continue
 others=[q for q in out if q['site']==r['site'] and q['track']==r['track'] and q['location']!='origin' and q['eligible']]
 print(r['site'],r['track'],r['contrast_mm'],r['eligible'],len(others),sum(q['contrast_mm']>=r['contrast_mm'] for q in others),max([q['contrast_mm'] for q in others],default=''))

