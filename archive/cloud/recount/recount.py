"""Python 3.11+, numpy, pandas >=2.0 and scipy. Run python recount.py /path/to/unpacked_packet
from the desired output directory. Only reads tables/ and findings_current.md.
The page transcriptions and study definitions below are inputs, not evidence.
Rows without underlying observations are deliberately unverified. References
use study/unique filename (resolved recursively). See recount.md for decisions.
"""
import sys,csv,re,json,math
from decimal import Decimal,ROUND_HALF_UP
from pathlib import Path
import numpy as np,pandas as pd
from scipy.stats import beta,chi2,binom,poisson
from scipy.spatial.distance import cdist
from scipy.sparse.csgraph import connected_components
from itertools import product
base=Path(sys.argv[1] if len(sys.argv)>1 else '.')
root=base/'tables'
page=(base/'findings_current.md').read_text().splitlines()
def path(s):
 d,f=s.split('/')
 a=[x for x in (root/d).rglob(f+'*') if x.is_file()]
 assert len(a)==1,a
 return a[0]
def r(s):return pd.read_csv(path(s),comment='#' if s=='netalarm/places' else None)
def refs(*ss):
 return ' + '.join(str(path(s).relative_to(root)) for s in ss)
def fmt(x):return f'{x:.4g}'
def rng(x):return '–'.join(map(fmt,x))
def cp(k,n):
 return 100*np.array([beta.ppf(.025,k,n-k+1) if k else 0,beta.ppf(.975,k+1,n-k) if k<n else 1])
def gar(k,t):
 return np.array([chi2.ppf(.025,2*k) if k else 0,chi2.ppf(.975,2*k+2)])/(2*t)
def boot(y,g,den=1,scale=100):
 # Resample all rows of each sampled unit. Ratio of totals, not mean of ratios.
 z=pd.DataFrame(dict(y=np.asarray(y,float),d=den,g=np.asarray(g))).groupby('g')[['y','d']].sum().values
 n=len(z)
 assert n and np.isclose(z[:,1].sum(),np.broadcast_to(den,len(y)).sum())
 gen=np.random.default_rng(6421)
 a=np.concatenate([z[gen.integers(n,size=(1000,n))].sum(axis=1) for _ in range(40)])
 return f'blocks {n} [{rng(np.quantile(scale*a[:,0]/a[:,1],[.025,.975]))}]'
def share(y,g=None):
 k,n=int(y.sum()),len(y)
 return f'{k}/{n} = {100*k/n:.4g}% exact [{rng(cp(k,n))}]'+(' '+boot(y,g) if g is not None else '')
def rate(k,t,y=None,g=None,d=None):
 return f'{k}/{t:.6g} live years = {k/t:.5g}/yr exact [{rng(gar(k,t))}]'+(' '+boot(y,g,d,1) if g is not None else '')
def risk(n,p,k=None):
 m=math.ceil(p*n-1e-10)
 return f'Pass >= {m}/{n} at {p:.2%}. P(miss mark) {binom.cdf(m-1,n,p):.3%}'+(f', P(<= {k}) {binom.cdf(k,n,p):.4g}' if k is not None else '')
def cap(t,l):
 return f'Cap {l}/yr, max {math.floor(t*l)}. P(exceed at cap) {poisson.sf(math.floor(t*l),t*l):.3%}'
def cluster(df,km=10):
 lat=np.radians(df.lat.to_numpy());lon=np.radians(df.lon.to_numpy())
 xyz=6371*np.column_stack((np.cos(lat)*np.cos(lon),np.cos(lat)*np.sin(lon),np.sin(lat)))
 return connected_components(cdist(xyz,xyz)<=km,directed=False)[1]
def events(df):
 g=cluster(df)
 g[df.time_utc.str.startswith('2009-08')&df.lon.between(120,122)]=-1
 return g
rows=[]
M='matches';D='differs';U='cannot be told from these tables'
def put(l,label,v,t,answer,verdict=U):
 assert page[l-1].strip()
 rows.append([l,label,t,str(v),str(answer),verdict])
def unknown(l,pairs,t='No corresponding observations',why='No independent rows in packet'):
 for x in pairs.split('|'):
  v,label=x.split(' ',1);put(l,label,v.replace('_',' '),t,why)
def num(l,label,v,t,x,detail='',digits=None):
 # Reported string retains trailing zeroes. Round half up at printed precision.
 s=str(v).replace(',','').rstrip('%')
 if digits is None:digits=len(s.partition('.')[2])
 same=Decimal(str(x)).quantize(Decimal(1).scaleb(-digits),rounding=ROUND_HALF_UP)==Decimal(s)
 ans=f'{x:.8g}' if isinstance(x,(float,np.floating)) else str(x)
 put(l,label,v,t,ans+(' | '+detail if detail else ''),M if same else D)
def counts(l,name,k,n,t,y,g=None,details='',pct=None):
 s=share(y,g)+(' | '+details if details else '')
 num(l,name+' count',k,t,int(y.sum()),s)
 num(l,name+' denominator',n,t,len(y))
 if pct:
  for a,b,x in zip(['percent','lower 95%','upper 95%'],pct,[100*y.mean(),*cp(y.sum(),len(y))]):
   num(l,name+' '+a,b,t,x,share(y,g))
def dated(l,label,v,t,x):
 put(l,label,v,t,x,M if v==x else D)
# Event inputs
unknown(1,'24_December_2026 page date')
e=r('nepalpast2/nepalpast2_events');source=e[e.place.str.startswith('Langtang Lirung')].iloc[0]
station=r('runup/case_results')
t=refs('runup/case_results','nepalpast2/nepalpast2_events')
for i,place,date in [(0,'Langtang','26 August 2026'),(1,'Chamar','10 October 2026')]:
 dt=pd.Timestamp(station.set_index('case').loc[place,'failure_utc'])
 dated(3,place+' UTC date in inputs',date,t,dt.strftime('%d %B %Y'))
 if i==0:dated(3,'UTC time in inputs','02:52:10',t,dt.strftime('%H:%M:%S'))
for label,x,v in [('latitude N',source.lat,28.288),('longitude E',source.lon,85.527)]:num(3,label+' in input',v,t,x)
unknown(3,'100 Langtang million m³',refs('oldphotos/speeds','nepalpast2/nepalpast2_events'),'Volume is an input. No volume measurements or distribution establish a midpoint.')
unknown(3,'second sequence of collapses',t,'Chamar is later. No complete event record.')
unknown(5,'01:00 previous version')
unknown(7,'one paragraph heading|pair radar passes|a_minute detection|first sensor priority')
f=r('netalarm/places');border,bet=[f[f.place.str.contains(n)].iloc[0] for n in ['Rasuwagadhi','Betrawati']]
t=refs('netalarm/places','lastmile/lastmile_places','escape/escape_sett')
num(12,'border km in inputs',22,t,border.km)
num(12,'border minutes',7.7,t,(border.lo_min+border.hi_min)/2,'midpoint of camera bracket '+rng([border.lo_min,border.hi_min]))
for label in ['Betrawati minutes','agency estimate minutes']:
 unknown(12,'43 '+label,t,f'Gauge bracket {bet.lo_min}–{bet.hi_min} min. Lower edge rounds to 43, midpoint {(bet.lo_min+bet.hi_min)/2}. No source record.')
unknown(12,'two UN hours',t,'Quoted in input only')
lp=r('lastmile/lastmile_places');sms=lp.first_official_message_min.str.extract(r'SMS (\d\d:\d\d).(\d\d:\d\d)').dropna().drop_duplicates()
assert len(sms)==1
start=pd.Timestamp(station.loc[station.case=='Langtang','failure_utc'].item())+pd.Timedelta(hours=5,minutes=45)
mins=[(pd.Timestamp(str(start.date())+' '+hh)-start).total_seconds()/60 for hh in sms.iloc[0]]
for l,vs in [(7,[38]),(13,[38,39])]:
 for i,v in enumerate(vs):num(l,'first text elapsed min '+['low','high'][i],v,refs('runup/case_results','lastmile/lastmile_places'),mins[i],'UTC+05:45, quoted clocks only')
unknown(13,'a_minute detection')
unknown(14,'4,568 deaths|24_December_2026 date|4,456 declared dead|4,027 model death count|3_December earlier date',refs('lastmile/lastmile_places'),'Partial, overlapping counts. No national ledger or model inputs.')
# Missing studies
ni='NISAR measurements and pass log absent'
unknown(20,'26_July start|19_August end|61 displacement cm|60.6 estimate cm|11.8 uncertainty cm|11% patch share|190 comparison slopes|36 publication lead hours|19_August suspect image|10 lower error cm|20 upper error cm',ni,'Cannot rank or recover uncertainty. One case reclassification erases the reported single example.')
unknown(21,'one watched slope|40 threshold cm|0.5% ordinary pairs|0.17 lower|1.63 upper|40% unreadable|two failures|one moved|one still',ni,'No pair or exposure rows. One changed reading erases the sole positive. Cannot test the 1% mark or cluster by slope.')
unknown(22,'four refusals|five pairs|five surveyed refusals|90% random low|93% random high','No slopewatch output','No file or site trials. A refused key pair cannot trigger. Conditional failure probability 1 if refusal is fixed. One file failure defeats universal readability.')
unknown(23,'39 alerts|1,000 visible km²|a_month time unit|0 followed alerts|5,574 complete alerts|30 follow-up days|828 censored|two missed failures',ni,'No visible area-time, alert dates or labels. Keep recent alerts censored. One linked failure breaks zero. At hypothetical 50% recall P(0/2)=25%.')
# Legacy LiCSAR tracks. Fit each separately because origins differ.
t=refs('insar/table7');ts=r('insar/table7');ts['dt']=pd.to_datetime(ts.date.astype(str))
slopes=[np.polyfit((d.dt-d.dt.min()).dt.days/365.25,d.downslope_cm,1)[0] for _,d in ts.groupby('frame')]
for label in ['creep cm/year','post hoc creep repeated']:
 num(24,label,1.3,t,np.mean(slopes),'equal mean of track fits '+str(np.round(slopes,4))+'. Both positive, losing one breaks agreement. Corrected series unavailable.')
num(24,'first year',2015,t,ts.dt.min().year)
num(24,'end year',2025,t,ts.dt.max().year,str(ts.dt.max().date()))
a=r('insar/table6');m=a[a.measurable];scar=m[m.kind=='failed slope'].iloc[0]
rank=1+m.r_A.gt(scar.r_A).sum()
t=refs('insar/table6','failvscreep/grid')
for l in (24,78):
 unknown(l,('1.02 ranking rate cm/year|' if l==24 else '')+'57 corrected rank|5,661 corrected total',t,f'Only legacy rows. Rate {scar.r_A}, rank {rank}/{len(m)}. Substituting 1.02 in old controls gives rank {1+m.r_A.gt(1.02).sum()}.')
num(78,'withdrawn original rank',83,t,rank,'reproduces old table only')
num(78,'withdrawn original total',5662,t,len(m))
grid=r('failvscreep/grid');grid=grid[grid.case.str.startswith('langtang')]
num(78,'grid offset pixels (maximum per axis)',1,t,max(abs(int(i)) for s in grid.phase_offsets for ab in re.findall(r'\((-?\d+), (-?\d+)\)',s) for i in ab),f'{grid.affected.sum()}/{len(grid)} frames affected')
# Screen
a=r('failvscreep/cases.csv');b=r('failvscreep/results')
t=refs('failvscreep/cases.csv','failvscreep/results')
c=a[a.in_denominator & a.visible.notna()]
assert a.loc[~a.in_denominator|a.visible.isna()|a.visible.eq(False),'reason'].notna().all()
x=b[b.cutoff_offset_years.eq(0)];w=x[x.role.eq('failed slope')];controls=x[x.role.eq('control')]
j=w[w.measurable_share_A.ge(.25)].set_index('case_id')
assert set(j.index)==set(c[c.visible.eq(True)].id)
assert (controls.npx==controls.case_id.map(j.npx)).all()
assert controls.measurable.all()
rock=c[c.material=='rock'];kr=int(j[j.material=='rock'].flagged.sum())
counts(25,'unmeasurable',59,66,t,c.visible.eq(False),cluster(c),f'{len(a)} candidates, {(~a.in_denominator).sum()} excluded with reasons, one more lacks position. Rock {kr}/{len(rock)} flagged, '+risk(len(rock),.10,kr)+'. Brienz flagged below coverage floor.',[89,79,96])
hit=j[j.flagged].iloc[0];hitid=hit.name;q=controls[controls.case_id==hit.name]
diff=' / '.join(f'{k} {hit[k]:g} vs {q[k].mean():.4g}' for k in ['npx','mean_slope_deg','elevation_m','measurable_share_A'])
counts(25,'visible cases flagged',1,7,t,j.flagged,j.index,f'One flip removes lead. Sole hit {hit.name} vs {len(q)} controls, {diff}. Within-set random label probability {1/(len(q)+1):.4g}.')
counts(25,'visible controls flagged',0,198,t,controls.flagged,controls.case_id,f'{controls.match_widened.sum()} widened, {controls.duplicated(["lat","lon"]).sum()} duplicate coordinates. Only {controls.case_id.nunique()} sets. One flip breaks zero, {math.ceil(len(controls)/len(j))} control hits tie or exceed case share.')
# Heights: re-rank within each comparison set using rounded footprint scores.
t=refs('heights/cases','heights/scores')
h=r('heights/cases').set_index('case');b=r('heights/scores')
obs=b[b.failed.eq(1)].set_index('case')
co=b[b.failed.eq(0)&b.height_score.notna()]
ns=co.groupby('case').size()
exceed=(co.height_score>=co.case.map(obs.height_score)).groupby(co.case).sum()
idx=obs.index[obs.height_score.notna()&(ns.reindex(obs.index)>=50)]
hp=(exceed.loc[idx]+1)/(ns.loc[idx]+1)
yy=(hp<=.05)&obs.loc[idx].height_score.gt(0)
assert set(idx)==set(h[h.status.eq('measured')&h.height_p.notna()].index)
hh=h.loc[idx];cc=co[co.case.isin(idx)]
null=((cc.height_score.gt(0)&cc.height_p.le(.05)).groupby(cc.case).mean())
probs=np.array([1.])
for prob in null:probs=np.convolve(probs,[1-prob,prob])
plants=hh.planted_5m_recovered.str.split('/',expand=True).astype(int)
effects=(obs.loc[idx,['height_m','slope','upper_valid','lower_valid']]-cc.groupby('case')[['height_m','slope','upper_valid','lower_valid']].mean()).mean()
extra=f'{len(h)} listed, {len(obs)} processed, {obs.height_score.isna().sum()} unreadable, {sum(obs.height_score.notna()&obs.index.isin(ns[ns<50].index))} too few controls. Expected {null.sum():.3f}, independent P(>=observed) {probs[yy.sum():].sum():.4f}. '+risk(len(yy),.4,yy.sum())+f'. Deep rock n={sum(hh.group=="deep rock slide")}. Planted 5m {plants[0].sum()}/{plants[1].sum()} '+boot(plants[0],cluster(hh),plants[1])+'. Mean case minus set mean '+str(effects.round(3).to_dict())
counts(26,'height positives',3,39,t,yy,cluster(hh),extra)
unknown(26,'54 north latitude cutoff',t,f'Minimum listed latitude {h.lat.min()} N. Cannot identify sampling boundary.')
num(26,'median gap years',1.2,t,hh.years_before_failure.median(),'from case gaps')
# Old photographs
t=refs('oldphotos/speeds','oldphotos/like_slope')
s=r('oldphotos/speeds');c=r('oldphotos/like_slope')
s=s.join(c.groupby(['site','window']).speed_m_yr.quantile(.95).rename('q'),on=['site','window'])
s['hit']=s.speed_m_yr.gt(s.q)&s.q.notna()
l=s[s.site.str.startswith('langtang')].set_index('window')
for v,column,op in [(1988,'first_image',min),(2025,'last_image',max)]:num(27,column+' year',v,t,int(op(l[column]))//10000)
num(27,'periods usable',2,t,l.status.eq('usable').sum(),f'{l.hit.sum()} above control quantile. Two high-limit windows remain inconclusive.')
num(27,'all periods',4,t,len(l))
for period,val in [('P2',.43),('P4',.49),('P1',1.03),('P3',5.1)]:
 num(27,period+' visibility limit m/year in period row',val,t,l.loc[period,'smallest_visible_creep_m_yr'],'supplied sensitivity estimate, no raw plants to refit')
num(27,'periods inconclusive',2,t,l.status.ne('usable').sum())
a=s[s.window=='W10'];u=a[a.status=='usable'];hit=u[u.hit]
weak=hit.speed_m_yr.lt(hit.smallest_visible_creep_m_yr)
p=binom.sf(hit.shape[0]-1,len(u),.05)
k=next(k for k in range(len(hit)+1) if binom.sf(len(hit)-k-1,len(u),.05)>=.05)
counts(27,'final decade over control percentile',3,9,t,u.hit,u.site,f'{len(a)} tried. One-sided p={p:.5g} vs 5%, {k} flip to p>=.05. Removing weak hit from numerator gives p={binom.sf(len(hit)-weak.sum()-1,len(u),.05):.5g}. '+', '.join(f'{i.site} {i.speed_m_yr} vs {i.q:.4g}' for i in hit.itertuples()),[33,7,70])
put(27,'control percentile applied',95,t,'Re-ranking controls at 95% reproduces every usable flag. Protocol not independently available.')
assert (u.hit==u.above95).all()
num(27,'nominal years W10',10,t,int(a.window.iloc[0][1:]),'image dates span less than nominal window')
num(27,'below visibility limit',1,t,weak.sum())
num(27,'positives repeated',3,t,len(hit))
unknown(27,'two prior known movers',t,'Two other positives, Baige and Matai’an. Prior knowledge needs external records.')
unknown(28,'0 rule B hits|6 rule B cases|0 eligible by baseline|six baseline cases|0 rule A hits|3 rule A usable|five minimum','No coherence test rows','If baseline makes every trigger impossible, P(no hits)=1, versus 1/64 at hypothetical independent 50% recall over six eligible cases. Three cannot satisfy minimum five.')
t=refs('recheck/heat_mine','recheck/heat_left')
x=r('recheck/heat_mine');a=x[x.cold]
num(29,'cold events',53,t,len(a),f'{len(x)} ranked, {len(r("recheck/heat_left"))} exclusions logged. No duplicate place-day in cold set.' if not a.duplicated(['place','day']).any() else 'Review repeated place-days')
num(29,'mean seven-day heat rank',.51,t,a.T2M_7.mean(),boot(a.T2M_7,a.place,scale=1)+f'. Equal place mean {a.groupby("place").T2M_7.mean().mean():.4g}.')
num(29,'chance mean rank','0.50',t,(0+1)/2,'theoretical midpoint under uniform null')
# ML. Equal weights across locked regions, no geometry reruns.
t=refs('mlscan/table1_regions','mlscan/table2')
a=r('mlscan/table1_regions');rec=r('mlscan/table2')
test=rec[rec.region.isin(a.code[a.role=='locked'])&rec.false_per_100km2.eq(1)]
for task,comp,v1,v2 in [('planted','S4 frozen rule, loosened',46,33),('real','S1z stack',34,32)]:
 tab=test.pivot(index='region',columns='method',values=task+'_found')
 n=test[test.method=='trees'].set_index('region')[task+'_n'].reindex(tab.index)
 draws=np.array(list(product(range(len(n)),repeat=len(n))))
 diff=((n*tab.trees).round()-(n*tab[comp]).round())/n
 def band(d):return np.quantile(d[draws].mean(1),[.025,.975])*100
 # Find minimum individual tree successes to remove. Equal-weight mean and
 # paired bootstrap lower endpoint are monotone in each region's count.
 def flips(ci):
  y=diff.to_numpy();best=100000
  if ci and band(y)[0]<=0:return 0
  for i,N in enumerate(n):
   for b in range(1,int(round(tab.trees.iloc[i]*N))+1):
    z=y.copy();z[i]-=b/N
    if (band(z)[0] if ci else z.mean())<=1e-10:
     best=min(best,b);break
  # For mean, greedy smallest denominators. For bootstrap, certify minimality
  # using worst one-region loss and enumerating all smaller allocations.
  if not ci:
   costs=sorted(1/N for N,hits in zip(n,tab.trees) for _ in range(round(hits*N)))
   return int(np.searchsorted(np.cumsum(costs),y.sum()-1e-10))+1
  for j in range(1,best):
   for i1 in range(j+1):
    for i2 in range(j-i1+1):
     for i3 in range(j-i1-i2+1):
      losses=np.array([i1,i2,i3,j-i1-i2-i3])
      if band(y-losses/n.to_numpy())[0]<=1e-10:return j
  return best
 s=f'Paired region gain {100*diff.mean():.4g} points [{rng(band(diff.to_numpy()))}]. Tree hits to lose for tie/reversal {flips(False)}, for lower endpoint <=0 {flips(True)}. Sign test one-sided p={binom.sf((diff>0).sum()-1,len(n),.5):.4g}.'
 for name,v in [('trees',v1),(comp,v2)]:
  hits=(n*tab[name]).round().astype(int)
  assert ((hits/n-tab[name]).abs()<=.000051).all()
  # Infer unique integer counts at given regional precision. Macro means from
  # displayed rows and from reconstructed counts can round differently.
  macro=100*(hits/n).mean()
  detail='Regional fractions, no mover-level matches. '+s+f' Regional bootstrap [{rng(band((hits/n).values))}]. Pooled {hits.sum()}/{n.sum()} exact [{rng(cp(hits.sum(),n.sum()))}].'
  num(30,task+' '+name+' %',v,t,macro,detail)
# Regional logistic results only available as aggregates
p=r('pastplaces/cases.csv');p=p[p.region!='HMA']
a=r('pastplaces/partA_scores');a=a[(a.test=='main')&(a.kind=='logistic')&(a.model=='iii')]
t=refs('pastplaces/cases.csv','pastplaces/partA_scores')
joint=1.
for b in a.itertuples():
 n=sum(p.region==b.unseen);assert n==b.n_cases
 joint*=binom.sf(math.ceil(.30*n)-1,n,.30)
for b,v in zip(a.itertuples(),[0,22,0]):
 k=b.n_in5;n=b.n_cases
 put(31,b.unseen+' capture %',v,t,f'No event scores. Aggregate only {k}/{n}, conditional exact [{rng(cp(k,n))}]. '+risk(n,.30,k)+f'. P(any region fails) {1-joint:.3%} assuming independence.')
unknown(31,'5% top ground',t,'No control scores or ground mask')
# Spatial reconstruction. Use supplied projected grid coordinates (assumed metres) within region.
t=refs('pastplaces/cases.csv')
def history(minarea=0,order='id'):
 parts=[]
 for name,part in p.groupby('region'):
  early=part[part.year.between(1984,2004)]
  later=part[(part.year>2004)&part.area_km2.ge(minarea)].sort_values(['year',order]).copy()
  xy=later[['x','y']];dist=cdist(xy,xy)
  later['near']=cdist(xy,early[['x','y']]).min(axis=1)
  keep=[]
  for i in range(len(later)):
   if not any(dist[i,keep]<=500):keep.append(i)
  later['keep']=np.isin(np.arange(len(later)),keep)
  parts.append(later)
 return pd.concat(parts)
a=history();b=a[a.keep];hits=b.near.le(2000)&b.slope.ge(30)
big=history(1);big=big[big.keep]
detail=f'{len(a)} later, {sum(a.near<=500)} within 500m before deduplication. Greedy within 500m by year then ID. Last image tie-break gives {sum(history(order="last").eval("keep and slope>=30 and near<=2000"))}. Without steepness filter {sum(b.near<=2000)}/{len(b)}. '+share(hits,b.block)+' | '+boot(hits,b.region)+f' by region. At 1 km² {sum(big.near.le(2000)&big.slope.ge(30))}/{len(big)}.'
put(32,'distance km used',2,t,'Page-defined sensitivity. No mask for independent validation.')
num(32,'history start year',1984,t,p.year.min())
num(32,'last training year used',2004,t,p[p.year<=2004].year.max(),'page split used for reconstruction only')
unknown(32,'18% mapped area|18% steepness and height|47% terrain map',t,'Missing maps and paired flags. Against a fixed 18% benchmark, '+str(int(hits.sum()-math.floor(len(b)*.18)))+' hits must be removed to erase the lead. A paired reversal can cost two hits of margin. No advantage over stated terrain benchmark.')
num(32,'later events inside %',44,t,100*hits.mean(),detail)
for lim,v in [('lower',32),('upper',54)]:
 put(32,'published '+lim+' limit %',v,t,'Original blocks and interval method missing. Independent exact '+rng(cp(hits.sum(),len(b)))+'. '+boot(hits,b.block))
put(32,'large subgroup km² threshold used',1,t,'Group defined on page. '+share(big.near.le(2000)&big.slope.ge(30),big.block)+'. No comparator rows.')
unknown(32,'2020 citation')
# Nepal searches. Crosswalk to pre-existing survey by number and both image dates.
a=r('nepalpast2/nepalpast2_saint');a['id']=a.id.str[4:].astype(int).map('STE{:03d}'.format)
x=a.merge(p,on='id',validate='one_to_one');assert len(x)==len(a) and (x.survey_last_image_without==x['first']).all() and (x.survey_first_image_with==x['last']).all()
u=x[x.km2>=.5];t=refs('nepalpast2/nepalpast2_saint','pastplaces/cases.csv')
q=r('nepalpast/ste');kept=q[q.kind.eq('cand')&q.kept]
num(33,'distinct searches represented',2,refs('nepalpast/ste','nepalpast2/nepalpast2_saint'),len({path(s) for s in ['nepalpast/ste','nepalpast2/nepalpast2_saint']}))
counts(33,'second detector Alaska',33,59,t,u.found,u.block,risk(len(u),.6,int(u.found.sum()))+f'. Marked {u.change_step_marked_it.sum()}, ranked {u.passed_ranking.sum()}. '+boot(u.found,cluster(u,2))+' by 2 km place. Short by '+str(math.ceil(.6*len(u))-u.found.sum())+' hits.')
unknown(33,'28 first detector Alaska',refs('nepalpast/ste'),f'{len(kept)} kept candidate rows without event links. Cannot reconstruct recall. If same denominator, '+risk(len(u),.6)+'.')
unknown(33,'1 Nepal maximum|4 Nepal denominator',refs('nepalpast2/nepalpast2_events','nepalpast/nepal_past'),'Catalogues, no detector outcomes. Conditional on stated n, '+risk(4,.75,1)+'.')
unknown(34,'15 false evacuations|16 total evacuations')
# Network outcomes. Re-select from exposure and case fields.
t=refs('netalarm/netalarm_cases','recheck/va_cases_rerun')
n=r('netalarm/netalarm_cases');new=n[n.set.eq('new')&n.volume_Mm3.ge(10)];a=new[new.usable>=3]
assert set(a.case)==set(n[n.main_result].case)
caught=a.a_delay_s.between(0,300)&a.a_error_km.le(50)
early=caught&a.a_delay_s.le(60)
assert (caught==a.a_caught).all()
rr=r('recheck/va_cases_rerun');rr=rr[rr.main].set_index('case').reindex(a.case)
assert np.allclose(rr.delay_s,a.a_delay_s,equal_nan=True)
g=events(a);netgroups=g.copy();asia=a.lon.between(60,150)&a.lat.gt(0)
assert not caught[asia].any()
detail=risk(len(a),.5,caught.sum())+f'. {len(new)-len(a)} other new large cases below 3 stations. Operational yield {caught.sum()}/{len(new)}. Remove Taiwan cluster '+share(caught[g!=-1])+'. One loss falls below 30%, all six must flip to erase all catches.'
counts(39,'network within 300s',6,17,t,caught,g,detail,[35,14,62])
num(39,'Asian misses',7,t,(asia&~caught).sum(),share(caught[asia],g[asia]))
num(39,'Taiwan August 2009 group',4,t,int(sum(g==-1)),'proxy by calendar and longitude. Storm attribution unavailable.')
put(45,'program window minutes',5,t,'300s used as specified. Actual maximum caught delay '+str(a.a_delay_s.max())+'s. No protocol record.')
put(45,'minute threshold applied',1,t,'60s comparison definition. See delay rows below.')
counts(45,'within 60s',3,17,t,early,g,f'Delays {sorted(a.a_delay_s[early].tolist())} s, nominal time errors up to {a.time_error_s.max()} s. Three flips erase all.')
q=r('netalarm/netalarm_quiet');al=r('netalarm/false_level1');al=al[al.all_stations&~al.withdrawn]
assert not q.duplicated(['network','day']).any() and not al.duplicated(['network','issued_utc']).any()
t=refs('netalarm/netalarm_quiet','netalarm/false_level1')
def align(q,al,key):
 cols=[key,'day']
 assert not q.duplicated(cols).any()
 y=al.groupby(cols).size().reindex(pd.MultiIndex.from_frame(q[cols]),fill_value=0).values
 assert sum(y)==len(al)
 return y
yrs=q.live_h/(24*365.25)
qnet=yrs.sum()
for checked,v in [(False,25),(True,8)]:
 y=align(q,al[al.quake_M55.isna()] if checked else al,'network')
 if not checked:assert np.array_equal(y,q.level1)
 k=sum(y);T=yrs.sum()
 num(39,('after M5.5 list' if checked else 'raw')+' per network-year',v,t,k/T,rate(k,T,y,q.network,yrs)+'. '+cap(T,12)+f'. {sum(yrs==0)} zero-hour days, calendar denominator would give {365.25*k/len(q):.3g}. '+(f'{math.floor(12*T)+1-k} extra alerts exceed cap.' if checked else ''))
d=r('notquake/list_delay');d=d[d.g=='M5.5+']
t=refs('notquake/list_delay')
num(39,'median list minutes',17,t,d.first_min.median(),f'{len(d)} rows, {d.first_min.lt(0).sum()} negative, max {d.first_min.max():.1f}. First listing, not magnitude confirmation.')
num(39,'p90 minutes',28,t,d.first_min.quantile(.9),share(d.first_min.le(28))+' | At M5.5 by minute 28 '+share(d.first_m55_min.le(28))+'. One loss breaks 90% first-listed.')
num(39,'within 28 numerator per ten',9,t,10*d.first_min.le(28).mean())
put(39,'frequency base',10,t,'Per ten normalization. '+share(d.first_min.le(28)),M)
# Simple station rules, matched event subset. Inspect omitted cases and clocks.
t=refs('notquake/cases.csv','recheck/notquake_rerun')
z=r('notquake/cases.csv');b=z[z.tested.eq('yes')&z.volume_Mm3.ge(10)&z.near_station_km.le(150)]
assert z.tested.notna().all() and not b.duplicated(['time_utc','lat','lon']).any()
g=events(b);sr=r('recheck/notquake_rerun').set_index('case').reindex(b.case)
for rule,field in [('second_rule','second_rule'),('low_limit','low_limit_variant'),('rule_c','rulec'),('rival','rival')]:
 assert np.allclose(b[rule+'_alarm_s'],sr[field],equal_nan=True)
def ontime(rule):return b[rule+'_alarm_s'].between(0,180)
rules=['second_rule','low_limit','rule_c']
s=' | '.join(rule+' '+share(ontime(rule),g) for rule in rules)
old=r('notquake/case_scores_first');old=old[old.usable.eq(True)&old.volume.ge(10)&old.near_km.le(150)]
s+=f' | First run n={len(old)}. Left out later {set(old.case)-set(b.case)}. '+risk(len(b),.5)+f'. Drop below 30% probability {binom.cdf(math.ceil(len(b)*.3)-1,len(b),.5):.3%} at 50% truth.'
for v,agg in [(5,min),(9,max)]:num(40,'simple rules '+agg.__name__,v,t,agg(ontime(r).sum() for r in rules),s)
num(40,'eligible large',32,t,len(b),f'{len(z)} screened, {sum(z.tested=="yes")} tested, rest have explanations')
for v in [1,2]:num(40,'stations in layout',v,t,(1+b.second_station.notna().astype(int)).agg('min' if v==1 else 'max'),'single-near and pair designs. Second station present for '+str(b.second_station.notna().sum()))
slow=ontime('rival');checked=slow&b.rival_cancelled_by.isna()
num(77,'withdrawn slow-wave catches',26,t,slow.sum(),f'{b.rival_alarm_s.notna().sum()} flags, pre-start case IDs '+str(b.case[b.rival_alarm_s.lt(0)].tolist()))
num(77,'slow-wave denominator',32,t,len(b))
for v,y,label in [(24,slow,'timely slow'),(23,checked,'after list')]:
 num(77,label,v,t,y.sum(),share(y,g)+f'. {y.sum()-math.ceil(.5*len(b))+1} losses break 50% mark. In-service 0–180s count {sr.rival_in_service.between(0,180).sum()} before list.')
q=r('notquake/days');al=r('notquake/false_alarms')
assert not al.duplicated(['rule','pair','alarm_utc']).any()
yrs=q.live_h/(24*365.25);T=yrs.sum();qpair=T;t=refs('notquake/false_alarms','notquake/days')
for rule in ['rival','second_rule','low_limit_variant','rulec']:
 result=[]
 for check in [False,True]:
  y=align(q,al[al.rule.eq(rule)&(~al.struck_M55 if check else True)],'pair')
  k=sum(y);s=rate(k,T,y,q.pair,yrs)
  if rule=='rival':num(77,('checked' if check else 'raw')+' false per pair-year',222 if check else 561,t,k/T,s+'. '+cap(T,5))
  result.append(s)
 if rule!='rival':
  row=next(row for row in rows if row[0]==40 and row[1]=='eligible large')
  row[2]+=' + '+t if rule=='second_rule' else ''
  row[4]+=' | '+rule+' raw / checked '+' / '.join(result)
row[4]+=' | '+cap(T,5)
# Repeating tremors
t=refs('runup/case_results','runup/sweep_after')
a=station[station.role=='scored'];y=a.lead_h_similar.between(1,24)
sw=r('runup/sweep_after');sw=sw[sw.method.eq('similar')]
counts(41,'similar tremors',1,4,t,y,a.station,risk(len(y),.50,y.sum())+f'. One loss erases sole catch. {sum((sw.caught>=2)&(sw.max_rate<=12))}/{len(sw)} settings pass post hoc. Tracy S32K repeats event. Adding Chamar and Piz Cengalo gives {y.sum()}/{len(a)+2}.')
put(41,'at least one hour lead',1,t,f'Observed lead {a.lead_h_similar.dropna().tolist()} hours',M if a.lead_h_similar.max()>=1 else D)
unknown(41,'second detector sequence')
t=refs('runup/false_alerts_raw','runup/control_by_year','runup/sweep_after')
cy=r('runup/control_by_year');cy=cy[cy.method.eq('similar')&cy.station.isin(a.station)]
alerts=r('runup/false_alerts_raw');alerts=alerts[alerts.station.isin(a.station)]
assert not alerts.duplicated(['station','time']).any()
rtime=cy.groupby('station').data_share.sum()
times=alerts.merge(cy,on='station')
dt=pd.to_datetime(times.time,format='mixed')-pd.to_datetime(times.year_start)
times=times[(dt>=pd.Timedelta(0))&(dt<pd.Timedelta(days=365))]
assert len(times)==len(alerts) and not times.duplicated(['station','time']).any()
assert (cy.set_index(['station','year_start']).alerts==times.groupby(['station','year_start']).size().reindex(pd.MultiIndex.from_frame(cy[['station','year_start']]),fill_value=0)).all()
n=alerts.groupby('station').size().reindex(rtime.index,fill_value=0)
assert (n==cy.groupby('station').alerts.sum()).all()
s=rate(n.sum(),rtime.sum(),n,n.index,rtime)
for st,T in rtime.items():s+=f' | {st} '+rate(n[st],T)
survive=np.prod(poisson.cdf(np.floor(rtime*12),rtime*12))
num(41,'false per station-year',10.9,t,n.sum()/rtime.sum(),s+f'. P(any station exceeds 12 at cap) {1-survive:.3%}. P(miss either at both boundaries) {1-survive*binom.sf(1,len(y),.5):.3%} under independence.')
# Near-source sensors
v=r('valleyhead/cases.csv');sealed=v[v.part.eq('sealed')&v.volume_m3.ge(1e6)]
b=sealed[sealed.record=='healthy'];t=refs('valleyhead/cases.csv','valleyhead/split')
split=r('valleyhead/split');assert set(split.case)==set(v[v.part.ne('not used')].case)
assert b.case.is_unique and (split.set_index('case').part==v.set_index('case').part.reindex(split.case)).all()
y=b.rule_b_s.between(0,90);ya=b.rule_a_s.between(0,90)
pair=b[b.rule_c_pair.notna()]
counts(42,'chosen on sealed large',0,17,t,y,b.place,risk(len(b),.5,y.sum())+f'. Of {len(sealed)} large sealed, exclusions '+str(sealed.loc[sealed.record!='healthy','record'].tolist())+f'. Before repairs {b.as_frozen_b.eq(True).sum()}/{b.as_frozen_b.notna().sum()}.')
num(42,'one-station rule',1,t,b.groupby('case').station.nunique().max(),'nearest healthy station')
yp=pair.rule_c_aa.eq(True)|pair.rule_c_bb.eq(True)
num(42,'two-station design',2,t,pair.rule_c_pair.str.split('+',regex=False).str.len().min(),'Undecided. '+share(yp,pair.place)+f'. {pair.rule_c_aa.isna().sum()} blank pair outcome counted as link miss only, observed pairs '+share(yp[pair.rule_c_aa.notna()])+'. '+risk(len(pair),.5)+' conditional, place minimum may preclude pass.')
put(42,'deadline seconds applied',90,t,'Used 0 to 90 inclusive. No protocol record. Earliest late loudness '+str(b.rule_a_late_s.min())+'s.')
neg=b[b.rule_a_s.lt(0)]
num(42,'loudness within deadline',3,t,ya.sum(),share(ya,b.place)+f'. Stored flags {b.rule_a_caught.eq(True).sum()}. Early '+str(dict(zip(neg.case,neg.rule_a_s)))+f'. At 150 s at most {b.rule_a_s.fillna(b.rule_a_late_s).between(0,150).sum()}. '+risk(len(ya),.5,ya.sum())+'. One loss erases the only timely hit.')
counts(42,'visible shaking',16,17,t,b.shaking_visible.eq(True),b.place,f'{b.shaking_visible.eq(True).sum()-len(b)//2} reversals to lose majority, one to fall below 90%.')
counts(42,'Iliamna',8,17,t,b.place.eq('Iliamna'),b.place)
q=r('valleyhead/quiet_time');q=q[q.part.eq('sealed')&q.kind.eq('random days')].set_index('station')
al=r('valleyhead/alarms');al=al[al.part.eq('sealed')&al.kind.eq('random')]
assert not al.duplicated(['station','rule','utc']).any()
years=q.healthy_days/365.25
out=[]
for rule in 'ab':
 k=al[al.rule==rule].groupby('station').size().reindex(q.index,fill_value=0)
 assert (k==q[rule+'_alarms']).all()
 out.append(rate(k.sum(),years.sum(),k,q.index,years))
num(42,'loudness false per station-year',169,refs('valleyhead/quiet_time','valleyhead/alarms'),q.a_alarms.sum()/years.sum(),'Loudness / chosen '+ ' / '.join(out))
# Delayed scoring. All available station records for range, nearest for cases.
files=['valleyhead_extra/'+x for x in ['askja','steller','haast']]
t=refs(*files);more=[]
for f,year in zip(files,[2014,2005,2013]):
 records=[z for z in json.loads(path(f).read_text()) if z['status']=='ok']
 closest=min(records,key=lambda z:z['km']);more.append(closest)
 num(43,closest['case']+' year',year,refs(f),int(closest['case'].split()[-1]),'nearest '+closest['station'])
 if year==2014:
  times=[min(z[rule+'_alarms'])-z['onset'] for z in records for rule in 'ab']
  for val,op in [(55,min),(57,max)]:num(43,'Askja '+op.__name__+' s',val,refs(f),op(times),'all usable stations, one case. One flip loses this catch.')
 if year==2005:num(43,'Steller s',139,refs(f),min(closest['a_alarms'])-closest['onset'])
num(43,'extra events',3,t,len(set(d['case'] for d in more)),'Nearest only including sealed, chosen / loud '+ ' / '.join(share(np.r_[hits,[any(0<=tm-z['onset']<=90 for tm in z[rule+'_alarms']) for z in more]],list(b.place)+[z['case'] for z in more]) for rule,hits in [('b',y),('a',ya)]))
unknown(44,'2022 Tibet year|9 confirmed|2 false|1 earthquake|two experts')
# Model summaries: quote output rows only to locate the limitation, never as
# a reconstruction of missing simulations.
t=refs('recheck/lastmile_variants')
lm=r('recheck/lastmile_variants')
for pattern,change,fields in [('gauge timing, 36','alarm at 1 min','1 alarm minute|8% nearly always|4% lower|14% upper'),('gauge timing, 36','text alone','4% text alone'),('gauge timing, alarm','alarm at 1 min','3% measured frequency|1% low|8% high|3% repeated')]:
 row=lm[lm.timing.str.startswith(pattern)&lm.change.str.startswith(change)].iloc[0]
 unknown(45,fields,t,f'Summary median {row["median"]}, percentiles {row.p025}–{row.p975} only. No draws, population outcomes or flip count.')
unknown(46,'5 alarm minute',refs('escape/escape_sett','netalarm/places'),'No five-minute response trials. Map rated too poor at border.')
a=r('runup/station_inv');a=a[a.Network.eq('21')&a.case.eq('Langtang2026')].drop_duplicates('Station')
t=refs('runup/station_inv','runup/data_availability.csv')
num(47,'stations in network 21 south of source',7,t,a.Latitude.lt(source.lat).sum(),'inventory only, ownership unverified')
for op,v in [(min,25),(max,48)]:num(47,op.__name__+' km south (radial distance)',v,t,op(a.km),'station inventory distance')
assert a.EndTime.str[:10].nunique()==1
dated(47,'listing ends','31 December 2026',t,pd.Timestamp(a.EndTime.iloc[0]).strftime('%d %B %Y'))
unknown(47,'late_May_2026 data cutoff',t,'Sparse probes cannot establish last public timestamp.')
t=refs('recheck/orbits_rebuilt.csv','recheck/orbits_rebuilt_one')
orb=r('recheck/orbits_rebuilt.csv')
o=orb[(orb.group=='Sentinel-1 and NISAR')&orb.angles.str.startswith('typed')].iloc[0]
unknown(52,'18.0% unseen|14.5% lower|21.3% upper',t,f'Summary {o.unseen_pct} [{o.lo},{o.hi}]. Terrain cells and original draws absent.')
unknown(52,'one added group',t,'scenario design only')
for angles,lo,hi in [('typed angles',.5,1.7),("makers' angles",.3,.8)]:
 values=orb[orb.angles.eq(angles)&orb.group.isin(['both and ICEYE','both and Capella','both and Synspective StriX','both and iQPS'])].unseen_pct
 assert len(values)==4
 for op,v in [(min,lo),(max,hi)]:num(52,angles+' '+op.__name__+' across groups %',v,t,op(values),'Extremum of four scenario rows. No cell-level visibility check. One changed scenario can change this endpoint.')
unknown(53,'6 urgent low hours|12 urgent high hours|45 normal hours|28_September pause start|25_October pause end|20 covered|22 passes|30_October start|21_December_2026 end',ni,'No delivery log. If reported counts hold, one loss drops coverage below 90%.')
unknown(54,'1 Iridium usable|56 river sites|83.5 fixed east low|90 fixed east high|56 fixed visible|56 Starlink visible',refs('droneplace/sky_view'),f'{len(r("droneplace/sky_view"))} slope or relay sites, wrong population. One exception defeats universal visibility.')
unknown(54,'July_2026 licensing cutoff')
unknown(55,'15 payload kg|6,000 elevation m|two glacier sensors|one lost|0 Himalayan installations found|5 border limit km|3.5 scar distance km')
unknown(58,'24_December revision|Two advisers|6.3 model ID|0 Himalayan demonstrations')
unknown(60,'1 priority|26_August flood|first telephone report|09:00 phone time')
t=refs('netalarm/places','lastmile/lastmile_places')
unknown(60,'ten reporting interval minutes',t,'Ten-minute gauge brackets, no transmission logs.')
unknown(61,'08:50 Rasuwagadhi missing|09:00 silence deadline|two consecutive silent|09:20 water time|0 upstream lead',t,'No telemetry. Syabrubesi input instead says 08:40 last, silent at 08:50. Betrawati gauge silence is a bound.')
sy=lp[lp.place.eq('Syabrubesi')].flood_arrival_min_after_0837.item()
sytime=re.search(r'last gauge signal (\d+:\d+)',sy).group(1)
put(61,'Syabrubesi last gauge signal','08:50',t,sytime+' in place row, conflicting input only. No telemetry.',M if sytime=='08:50' else D)
for v,clock in [(20,'09:00'),(30,'08:50')]:
 put(61,'potential lead minutes from '+clock,v,t,f'Conditional subtraction {(pd.Timestamp("2000-01-01 09:20")-pd.Timestamp("2000-01-01 "+clock)).seconds//60} min only. No alert or telemetry records.')
unknown(62,'20 alarms|one season|3 debris flows|16 floods|1 false|5 lead low minutes|15 lead high minutes|34 detected|34 flows total','No river alarm data','Cannot check detection. One miss breaks a perfect record.')
unknown(63,'four years|first maintenance day')
unknown(64,'2 priority|26_August flight on foot')
unknown(65,'3 priority|one remote site|29 high rate|4,200 elevation m|900 low rate|2,800 high rate|two lower stations','No corresponding replay','Quiet stations in valleyhead are a different experiment. No site-specific exposure.')
unknown(66,'4 priority')
unknown(67,'5 priority')
sim=r('droneplace/sim_results');row=sim[sim.case.str.startswith('PRIMARY W1')].iloc[0]
N=int(row.runs);K=round(N*row.found_24h_or_false_per_year)
t=refs('droneplace/sim_results')
unknown(67,'5 units|5 cm/day|24 hours|8% detected',t,f'No trials. Conditional on aggregate only {K}/{N} exact [{rng(cp(K,N))}]. '+risk(N,.90)+f'. Drop below 60% at true 60% {binom.cdf(math.ceil(.6*N)-1,N,.6):.3%}, at true 90% <1e-300. Not field uncertainty.')
unknown(69,'8 minutes practical cutoff','No reliability trials','No threshold validation.')
unknown(74,'39% satellite then sensor|39% repeated',refs('recheck/forecast_check'),'Model summaries only. No trial outcomes or paired counterfactuals.')
unknown(75,'Two stations|90% perfect minutes','No matching simulation')
unknown(76,'1 initial alert|105.6 initial days|first detector|977 extended days|4.6 rate|30 days per rate','No first-detector exposure logs','Different detector from runup. Conditional on 977 days and assumed drop above 2 per 30 days, P(exceed at 2) '+f'{poisson.sf(math.floor(2*977/30),2*977/30):.3%}.')
unknown(77,'two Betrawati hours',refs('lastmile/lastmile_places'),'Conflicting reports. No hydrograph.')
unknown(77,'20% unseen|21% unseen',refs('recheck/orbits_rebuilt.csv'),'No underlying terrain rows or old configuration.')
# Include identifiers and purely editorial quantities separately.
for l in (24,52):put(l,'Sentinel identifier',1,'Page label','Instrument designation only')
# Audit candidate duplications. Do not silently coalesce adjacent failures.
def closepairs(df,col):
 date=pd.to_datetime(df[col].astype(str).str[:10],errors='coerce').to_numpy()
 days=abs((date[:,None]-date[None,:])/np.timedelta64(1,'D'))
 xy=df[['lat','lon']]; near=cdist(xy,xy)<.03
 return [(df.iloc[i][col],df.iloc[j][col]) for i,j in zip(*np.where(np.triu((days<=2)&near,1)))]
def append_detail(line,label,detail):
 target=[row for row in rows if row[0]==line and row[1]==label]
 assert len(target)==1,label
 target[0][4]+=' | '+detail

# Conditional calculations for claims lacking rows. These never change a verdict.
for line,label,k,N in [(21,'moved',1,2),(22,'refusals',4,5),(22,'surveyed refusals',5,5),
 (23,'followed alerts',0,5574),(23,'missed failures',2,2),(28,'rule B hits',0,6),
 (28,'rule A hits',0,3),(33,'first detector Alaska',28,59),(33,'Nepal maximum',1,4),
 (34,'false evacuations',15,16),(53,'covered',20,22),(54,'Iridium usable',1,56),
 (54,'fixed visible',56,56),(54,'Starlink visible',56,56),(62,'false',1,20),
 (62,'detected',34,34),(76,'initial alert',1,105.6)]:
 if line==76:
  extra=f'If 1 in 105.6 days, exact per 30 days [{rng(gar(1,N/30))}].'
 else:
  extra=f'If page counts {k}/{N} are valid independent trials, exact % [{rng(cp(k,N))}]. No raw verification.'
 append_detail(line,label,extra)
append_detail(23,'followed alerts','No Poisson exposure. Count alone cannot establish a rate.')
append_detail(28,'rule B hits','Rounded baseline values near a stated cutoff cannot prove impossibility. No independently verifiable pass rule.')
append_detail(25,'visible cases flagged count','Same hit flagged at earlier year offsets '+str(r('failvscreep/results').query('case_id==@hitid and cutoff_offset_years<0 and role.str.endswith("failed slope") and flagged').cutoff_offset_years.tolist())+'.')
append_detail(26,'height positives count','Hit IDs '+str(yy[yy].index.tolist())+'. Removing known Iceland case '+share(yy[yy.index!="hitardalur_2018"])+'. Planted exact % ['+rng(cp(plants[0].sum(),plants[1].sum()))+'].')
append_detail(30,'real trees %','Pass needs both gains clear. Four regions give minimum one-sided sign p=1/16. Actual bootstrap power needs paired outcomes and a true effect size.')
append_detail(32,'later events inside %','Against fixed 18% null, losses to one-sided binomial p>=.05 = '+str(next(j for j in range(int(hits.sum())+1) if binom.sf(hits.sum()-j-1,len(hits),.18)>=.05))+'. Paired map test unidentified.')
append_detail(39,'network within 300s count','At both boundaries, P(fail either) assuming independence '+format(1-binom.sf(8,17,.5)*poisson.cdf(math.floor(12*qnet),12*qnet),'.3%')+'.')
append_detail(40,'eligible large','At 50% recall and rate 5, P(fail either) assuming independence '+format(1-binom.sf(15,32,.5)*poisson.cdf(math.floor(5*qpair),5*qpair),'.3%')+'.')
append_detail(42,'chosen on sealed large count','Ever caught by place '+share(b.groupby('place').rule_b_s.count().gt(0))+' . Restrict to visible '+share(y[b.shaking_visible.eq(True)])+'.')
append_detail(42,'loudness within deadline','Ever timely by place '+share(ya.groupby(b.place).any())+'. Under perfect within-place dependence at p=.5, P(<=1 event) '+format(np.mean(np.array(list(product([0,1],repeat=b.place.nunique())))@b.place.value_counts().to_numpy()<=1),'.3%')+'.')
append_detail(41,'false per station-year','Extra alerts to break pooled cap '+str(math.floor(12*rtime.sum())+1-n.sum())+'.')
append_detail(67,'detected','At 90% truth, P(miss 90%) about one half. The survival mechanism and variance cannot be tested.')
# Additional cross-checks. Match alternate spellings across studies by dates
# and coordinates. Differences of one day can reflect the local clock.
heat=r('recheck/heat_mine')
for key,when in [('Taan',z[z.place.str.startswith('Taan')].time_utc.iloc[0]),('Chamar',station[station.case=='Chamar'].failure_utc.item())]:
 day=heat[heat.name.str.startswith(key)].day.item()
 assert abs((pd.Timestamp(day)-pd.Timestamp(when).normalize()).days)==1
 append_detail(29,'cold events',f'{key} heat date {day}, seismic UTC {when[:10]}, keep once. No weather rows for date shift.')
assert set(r('nepalpast2/nepalpast2_saint').id.str[4:].astype(int))==set(p[p.region.eq('STE')&p.year.ge(1999)].id.str[3:].astype(int))
append_detail(33,'second detector Alaska count','All 1999 onward Saint Elias IDs present. Precision cannot be recovered from survey hits alone.')
append_detail(42,'chosen on sealed large count',f'Whole-place all-or-none sensitivity, P(zero) at 50% = {.5**b.place.nunique():.4%}.')
append_detail(42,'loudness within deadline','If counting stored flags without time check, '+share(b.rule_a_caught.eq(True),b.place)+'.')
append_detail(39,'network within 300s count','If four Taiwan rows counted as one miss, '+share(np.r_[caught[netgroups!=-1],False])+'.')
append_detail(40,'simple rules min','At a true 30% drop boundary, P(below 30%) '+format(binom.cdf(9,32,.3),'.3%')+'.')
append_detail(77,'timely slow','Two hit losses are enough for exact 95% interval to include 50%.' if cp(22,32)[0]<=50<cp(23,32)[0] else 'See exact intervals.')
append_detail(26,'height positives count','Scoring required positive height score and upper-tail rank <=.05. Expected false positives sum measured control shares per set.')
append_detail(32,'later events inside %','Greedy deduplication within each region used supplied projected x,y, scoring distance to any early event. Block field supplied by survey.')
for data,col in [(new[new.usable>=3],'time_utc'),(sealed[sealed.record=='healthy'],'time_utc'),(r('recheck/heat_mine').query('cold'),'day'),(r('failvscreep/cases.csv').query('in_denominator'),'date')]:
 print('Nearby dates',closepairs(data,col))
# Follow page order. Separate repeated mentions even within a sentence.
order={
 3:[0,1,5,3,4,6,2],7:[0,1,2,4,3],12:[0,1,2,4,3],
 24:[7,0,2,3,4,5,6,1],27:[0,1,2,3,4,5,6,7,8,10,9,11,12,13,14,15,16,17,18],
 32:[0,1,2,3,6,7,8,4,5,9,10],39:[0,1,2,3,4,7,8,9,11,12,10,5,6],
 40:[3,4,0,1,2],41:[3,0,1,2,4],42:[2,3,1,0,4,5,10,6,7,8,9],
 43:[6,0,1,2,3,4,5],45:[4,5,6,7,8,9,10,11,0,2,3,1,12],
 47:[0,1,2,4,3],52:[8,0,1,2,3,4,5,6,7],60:[0,1,4,2,3],
 61:[0,5,1,2,3,6,7,4],77:[6,7,8,0,1,2,4,3,5],78:[2,3,4,0,1]}
ordered=[]
for line in sorted(set(row[0] for row in rows)):
 members=[row for row in rows if row[0]==line]
 seq=order.get(line,range(len(members)))
 assert sorted(seq)==list(range(len(members))),(line,[m[1] for m in members])
 ordered.extend(members[i] for i in seq)
rows=ordered
assert all(len(row)==6 and row[-1] in (M,D,U) for row in rows)
assert all(any(row[0]==i for row in rows) for i,line in enumerate(page,1) if re.search(r'\d',line))
with open('recount.csv','w',encoding='utf-8',newline='') as f:
 w=csv.writer(f);w.writerow(['line','statement','table','reported','recomputed','verdict']);w.writerows(rows)
print(len(rows),'entries',pd.Series([a[-1] for a in rows]).value_counts().to_dict())
