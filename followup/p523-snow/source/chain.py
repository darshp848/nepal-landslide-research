"""Summarize original small radar chips. Require the same cells and a fixed phase reference throughout each chain."""
import csv,json,sys,math,hashlib,datetime as dt,collections,os
from pathlib import Path
for key in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','GDAL_NUM_THREADS']:os.environ[key]='1'
import numpy as np
from scipy.ndimage import distance_transform_edt
D=Path(__file__).resolve().parent
root=D.parents[1];sys.path.insert(0,str(root))
import reduce as old
def read(f):
 with f.open(encoding='utf-8-sig') as fp:return list(csv.DictReader(fp))
def write(f,rows):
 with (D/f).open('w',newline='') as fp:
  w=csv.DictWriter(fp,fieldnames=list(dict.fromkeys(k for r in rows for k in r)));w.writeheader();w.writerows(rows)
def day(x):return dt.date.fromisoformat(x)
def filename(v):return '_'.join(v[f] for f in ['track','start','end','series'])
sites=old.sites;idx=next(i for i,v in enumerate(sites) if v['patch_id']=='P523')
manifest={v['window']:v for v in read(root/'evidence/nisar_granules.csv')}
def chip(row):
 f=root/'Lband'/(filename(row)+'.npz')
 assert hashlib.sha256(f.read_bytes()).hexdigest()==manifest[f.stem]['sha256_chip']
 with np.load(f,allow_pickle=False) as z:
  assert str(z['pol'])=='HH'
  g=lambda n:z['P523_'+n]
  x,y=g('x'),g('y')
  grid=(x[0],y[0],len(x),len(y),int(z['epsg']) if 'epsg' in z else 32645)
  a,bg,mat,ctrl=old.setup(idx,*grid)
  ph=g('unwrappedPhase').astype(float);ion=g('ionospherePhaseScreen');cc=g('coherenceMagnitude');comp=g('connectedComponents')
  ok=np.isfinite(ph)&(ph!=0)&np.isfinite(cc)&(cc>=.4)&(comp>0)&(comp<65535)&np.isfinite(ion)
  u,c=np.unique(comp[a&ok],return_counts=True);valid=ok&(comp==u[c.argmax()])
  raw=ph*float(z['wl'])*1000/(4*np.pi);mm=(ph-ion)*float(z['wl'])*1000/(4*np.pi)
  assert int((a&valid).sum())==int(row['n'])
  inc=float(z['incidenceAngle'][idx])
  return grid,np.where(valid,mm,np.nan),np.where(valid,raw,np.nan),inc
def robust(mat,ref,s):
 sub=ref.copy()
 for j in range(3):
  if sub.sum()<80:return None
  coef,_,rank,_=np.linalg.lstsq(mat[sub],s[sub],rcond=None)
  if rank!=4:return None
  e=s-mat@coef;v=e[sub];med=np.median(v);scale=max(.2,np.median(abs(v-med))*1.4826)
  sub=ref&(abs(e-med)<3.5*scale)
 return e
def rnd(x):return round(float(x),4) if x is not None and np.isfinite(x) else ''
def summarize(links,stack):
 grid=stack[0][0]
 assert all(v[0]==grid for v in stack)
 a,bg,mat,ctrl=old.setup(idx,*grid)
 s=np.sum([v[1] for v in stack],axis=0)
 raw=np.sum([v[2] for v in stack],axis=0)
 ok=np.isfinite(s);ref=bg&ok;t=a&ok;d=distance_transform_edt(~a)*80
 ring=(d>160)&(d<=480)&ok
 threshold=max(4,math.ceil(.4*a.sum()))
 start=links[0]['start'];end=links[-1]['end']
 signed=sum(float(v['plane']) for v in links)
 duration=(day(end)-day(start)).days
 prior=sum((day(v['end'])-day(v['start'])).days*float(v['projection'])*29.592/365.25 for v in links)
 row=dict(track=links[0]['track'],start=start,end=end,days=duration,edges=len(links),versions='+'.join(sorted(set(v['series'] for v in links))),inc_deg=rnd(np.median([v[3] for v in stack])),cells=t.sum(),nominal=a.sum(),min_cells=threshold,n_ref=ref.sum(),n_ring=ring.sum(),changing_mm=rnd(signed),prior_mm=rnd(prior),coverage='low')
 if t.sum()<threshold or ref.sum()<80:return row
 e=robust(mat,ref,s);er=robust(mat,ref,raw)
 if e is None:return row
 row['coverage']='ok'
 bgs=[np.median(e[m&ok]) for m in ctrl if (m&ok).sum()>=threshold]
 row.update(fixed_mm=rnd(np.median(e[t])),medianref_mm=rnd(np.median(s[t])-np.median(s[ref])),near_mm=rnd(np.median(s[t])-np.median(s[ring])) if ring.sum()>=20 else '',noion_mm=rnd(np.median(er[t])) if er is not None else '',pos=int((e[t]>0).sum()),q25=rnd(np.percentile(e[t],25)),q75=rnd(np.percentile(e[t],75)),controls=len(bgs),p90_mm=rnd(np.percentile(np.abs(bgs),90)) if len(bgs)>=4 else '',max_ctrl=rnd(max(map(abs,bgs))) if bgs else '')
 if len(links)==1:assert abs(row['fixed_mm']-signed)<.00011
 return row
def main():
 rows=[v for v in read(root/'evidence/nisar_edges.csv') if v['site']=='P523']
 assert len(rows)==59
 write('input_edges.csv',rows)
 write('granules.csv',[manifest[filename(r)] for r in rows])
 groups=[]
 for v in sorted(rows,key=lambda x:(x['track'],x['start'])):
  if v['why']!='ok':continue
  if not groups or groups[-1][-1]['track']!=v['track'] or groups[-1][-1]['end']!=v['start']:groups.append([])
  groups[-1].append(v)
 records=[];edges=[]
 for n,part in enumerate(groups):
  stack=[chip(v) for v in part]
  for i in range(len(part)):
   r=summarize(part[i:i+1],stack[i:i+1]);edges.append(dict(chain=n,**r))
  r=summarize(part,stack);records.append(dict(chain=n,**r))
  print(n,*[r.get(x,'-') for x in ['track','start','end','edges','cells','n_ref','changing_mm','fixed_mm','medianref_mm','near_mm','controls','p90_mm']])
 assert len(edges)==48
 write('links.csv',edges);write('chains.csv',records)
if __name__=='__main__':main()

