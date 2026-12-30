from native import *
from concurrent.futures import ProcessPoolExecutor
import functools,time
def history(v,t,d,t0):
 # shape time x draws, finite pattern is common across replicates
 b=np.full_like(v,np.nan)
 ok=np.isfinite(v[:,0]); ids=np.flatnonzero(ok)
 n=len(t);lag=90//d+1
 need=max(3,(60+d-1)//d)
 # seasonal replacement takes precedence over b
 m=t.month.to_numpy();y=t.year.to_numpy()
 for month in np.unique(m):
  years=[]
  for year in np.unique(y[m==month]):
   j=np.flatnonzero((m==month)&(y==year))
   if len(years)>=2:
    vix=j[t[j]>=t0+pd.DateOffset(years=2)]
    if len(vix):b[vix]=np.median(years,axis=0)
   j=j[ok[j]]
   if len(j):years.append(np.median(v[j],axis=0))
 for j in np.flatnonzero(ok&np.isnan(b[:,0])):
  sel=ids[:np.searchsorted(ids,j-lag,side='right')]
  if len(sel)>=need:b[j]=np.median(v[sel],axis=0)
 return b
def path(c,t,strict):
 x=c['x'];a=x.reindex(t).values
 if not strict and c['mode'] in ('coarse','mix','abs'):
  dates=x.index.asi8//86400000000000;target=t.asi8//86400000000000
  j=np.searchsorted(dates,target);ii=j.clip(1,len(dates)-1)
  m=(j>0)&(j<len(dates))&(dates[ii]-dates[ii-1]<=max(30,2.5*c['step']))
  for u in range(a.shape[1]):a[m,u]=np.interp(target[m],dates,x.values[:,u])
 return a
def panel(chans,t,d,strict,rng,k):
 # Last dimension is displacement coordinate (E,N for LS11).
 x=np.stack([path(c,t,strict) for c in chans.values()])
 n=x.shape[1];noise=rng.standard_normal((len(x),n,200,x.shape[2]))
 for sd in (0,5,10):
  projection=1 if sd==0 else .7
  y=x[:,:,None,:]*projection
  if sd:y=y+sd*noise
  dist=np.linalg.norm(np.diff(x,axis=1,prepend=np.nan)*projection,axis=-1)
  delta=np.diff(y,axis=1,prepend=np.nan)
  vel=(np.linalg.norm(delta,axis=-1) if x.shape[-1]>1 or k=='Njintout' else delta[:,:,:,0])/d
  for band,limit in ([('none',np.inf)] if sd==0 else [('none',np.inf),('C',14),('L',60)]):
   lost=dist>limit
   good=np.isfinite(x).all(-1)&~lost
   pairs=good&np.roll(good,1,axis=1);pairs[:,0]=False
   lost2=lost&np.roll(lost,1,axis=1)
   query=(lost2&~np.roll(lost2,1,axis=1)).any(0)
   v=np.where(pairs[:,:,None],vel,np.nan)
   g=np.minimum(v,np.roll(v,1,axis=1))
   ratios=[]
   for i,c in enumerate(chans.values()):
    ok=np.flatnonzero(good[i])
    if not len(ok):ratios.append(np.full_like(v[i],np.nan));continue
    base=history(v[i],t,d,t[ok[0]])
    ratios.append(g[i]/np.maximum(base,max(projection*c['res'],np.sqrt(2)*sd)/d))
   q=quorum(k,chans)
   z=np.partition(np.nan_to_num(ratios,nan=-np.inf),-q,axis=0)[-q]
   valid=np.isfinite(z[:,0]);high=np.round(z[valid],9)>=6
   onset=high&~np.roll(high,1,axis=0)
   if len(onset):onset[0]=high[0]
   lead=(date(S.loc[k].event_or_end)-t).days.to_numpy()
   l=lead[valid]
   rec=dict(sigma=sd,band=band,draws=z.shape[1],phase_valid=int(((l>=7)&(l<=90)).any()),valid1=int((l<=90).any()),n_scenes=n,images=x.shape[0]*n,absent=int((~np.isfinite(x[:,:,0])).sum()),lost=int(lost.sum()),usable=len(l),false_mean=onset[l>90].sum()/z.shape[1],early_days=d*(l>90).sum(),query_false=int(query[lead>90].sum()))
   for h in [7,1]:
    question=lead[query&(lead>=h)&(lead<=90)]
    hit=(l>=h)&(l<=90)
    first=np.max(l[hit,None]*onset[hit],axis=0,initial=0)
    rec['p'+str(h)]=(first>0).mean()
    rec['lead_sum'+str(h)]=first.mean()
    rec['query'+str(h)]=int(len(question)>0)
    rec['either'+str(h)]=max(rec['p'+str(h)],int(len(question)>0))
   yield rec
def worker(arg):
 k,chans,d=arg
 rid=int(hashlib.sha256(k.encode()).hexdigest()[:8],16)
 t0=min(c['x'].index.min() for c in chans.values())
 end=date(S.loc[k].event_or_end)
 rows=[]
 for phase in range(d):
  t=pd.date_range(t0+pd.Timedelta(phase,'D'),end-pd.Timedelta(1,'D'),freq=str(d)+'D')
  for strict in ([False,True] if any(c['mode'] in ('mix','coarse','abs') for c in chans.values()) else [False]):
   rng=np.random.default_rng([6042026,rid,d,phase])
   for row in panel(chans,t,d,strict,rng,k):
    rows.append(dict(place=k,panel=S.loc[k].panel,days=d,phase=phase,source='dates' if strict else 'main',**row))
 print(k,d,flush=True)
 return rows
def run():
 D=getall()
 a=pd.read_csv(O/'scores.csv').query("level==6 and variant=='primary' and warn7==warn7")
 args=[(k,D[k],d) for k in a.place for d in (6,12,24)]
 with ProcessPoolExecutor(max_workers=4) as pool:
  phase=pd.DataFrame([row for group in pool.map(worker,args) for row in group])
 # Dates-only is identical on daily series
 dup=phase[~phase.place.isin(phase.loc[phase.source=='dates','place'])].copy();dup.source='dates'
 phase=pd.concat([phase,dup],ignore_index=True)
 phase.to_csv(O/'phases.csv',index=False,float_format='%.10g')
 group=['place','panel','source','days','sigma','band']
 g=phase.groupby(group)
 out=g[['p7','p1','either7','either1','query7','query1','lead_sum7','lead_sum1','false_mean','query_false','early_days']].mean()
 for h in ('1','7'):out['mean_lead'+h]=out.pop('lead_sum'+h)/out['p'+h].replace(0,np.nan)
 out['n_phases']=g.size();out['draws_per_phase']=g.draws.first()
 out['phases_scored7']=g.phase_valid.sum();out['phases_scored1']=g.valid1.sum()
 for col in ['lost','images','absent','usable','n_scenes']:out[col]=g[col].sum()
 out=out.reset_index()
 assert (out.n_phases==out.days).all()
 out.to_csv(O/'satellite.csv',index=False,float_format='%.10g')
 g=out.groupby(group[1:])
 s=g[['p7','p1','either7','either1','query7','query1','false_mean','query_false']].mean()
 s['evaluable']=(out.phases_scored7/out.days).groupby([out[i] for i in group[1:]]).mean()
 s['n']=g.size();s['lost_share']=g.lost.sum()/(g.images.sum()-g.absent.sum())
 s.to_csv(O/'satellite_summary.csv',float_format='%.9g')
if __name__=='__main__':run()
