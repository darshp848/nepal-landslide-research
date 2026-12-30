"""Sensitivity check for changing spatial support, using the original 80 m local chips."""
import sys, pathlib, csv, collections, math
D=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
import reduce as r
import numpy as np
from datetime import date
rows=list(csv.DictReader(open(D/'radar.csv')))
def arrays(f,k):
 i=next(j for j,v in enumerate(r.sites) if v['patch_id']==k)
 with np.load(f,allow_pickle=False) as z:
  g=lambda n:z[k+'_'+n]
  x,y=g('x'),g('y')
  a,bg,mat,ctrl=r.setup(i,x[0],y[0],len(x),len(y),int(z['epsg']) if 'epsg' in z else 32645)
  ph=g('unwrappedPhase');cc=g('coherenceMagnitude');comp=g('connectedComponents');ion=g('ionospherePhaseScreen')
  ok=np.isfinite(ph)&(ph!=0)&np.isfinite(cc)&(cc>=.4)&(comp>0)&(comp<65535)&np.isfinite(ion)
  mm=(ph.astype(float)-ion)*float(z['wl'])*1000/(4*np.pi)
  u,c=np.unique(comp[a&ok],return_counts=True);ok&=(comp==u[c.argmax()])
  sub=ref=bg&ok
  for j in range(3):
   coef,_,rank,_=np.linalg.lstsq(mat[sub],mm[sub],rcond=None)
   e=mm-mat@coef;v=e[sub];med=np.median(v);scale=max(.2,np.median(abs(v-med))*1.4826)
   sub=ref&(abs(e-med)<3.5*scale)
  return (x[0],y[0],len(x),len(y)),np.where(ok,e,np.nan),a,ctrl
results=[]
for k,t in [('P179','048'),('P179','098'),('P523','048'),('P523','098'),('P523','149')]:
 group=[v for v in rows if v['site']==k and v['track']==t and v['why']=='ok']
 stack=[]
 for v in group:
  f=D.parent/'Lband'/('_'.join(v[h] for h in ('track','start','end','series'))+'.npz')
  gg,m,a,ctrl=arrays(f,k)
  if stack: assert grid==gg
  grid=gg
  assert abs(np.nanmedian(m[a])-float(v['plane']))<.00006
  stack.append(m)
 for start,end,label in [('20260629','20261217','common'),('20260601','20270101','June onward'),('20260601','20261015','early'),('20261015','20270101','late'),('20251101','20270101','full')]:
  ix=[i for i,v in enumerate(group) if v['start']>=start and v['end']<=end]
  if not ix:continue
  duration=sum((date.fromisoformat(group[i]['end'])-date.fromisoformat(group[i]['start'])).days for i in ix)
  s=np.sum([stack[i] for i in ix],axis=0)
  live=a&np.isfinite(s);n=live.sum()
  lim=max(4,math.ceil(a.sum()*.4))
  cs=[np.median(s[q&np.isfinite(s)]) for q in ctrl if np.sum(q&np.isfinite(s))>=lim]
  qtl=lambda p:round(float(np.percentile(s[live],p)),3) if n else ''
  results.append(dict(site=k,track=t,period=label,days=duration,edges=len(ix),all_pixels=int(a.sum()),common_pixels=n,min_needed=lim,changing_mm=round(sum(float(group[i]['plane']) for i in ix),3),fixed_mm=qtl(50),fixed25=qtl(25),fixed75=qtl(75),positive=int((s[live]>0).sum()),controls=len(cs),max_abs_ctrl=round(max(map(abs,cs)),2) if cs else ''))
with open(D/'fixed.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(results[0]));w.writeheader();w.writerows(results)
for v in results:
 if v['period'] in ['full','common']:print(','.join(map(str,v.values())))

