from pairs import units
from published import optical,radar
from pathlib import Path
import numpy as np, pandas as pd,geopandas as g,shapely as sh,hashlib,json
for l in open('out/frozen.sha256'):
 h,p=l.rstrip().split('  ');assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h,p
s=units()
p=pd.read_csv('out/pairs.csv')
def read(f):
 z=g.read_file('web/'+f).to_crs(32645);z.geometry=sh.make_valid(sh.force_2d(z.geometry.values));return z
def combined(names):return pd.concat([read(f) for f in names],ignore_index=True)
asm=read('asm.shp');field=combined(['166947.shp','166965.shp'])
q=combined(['eq1','eq2']);qq=q.drop_duplicates('fid')
r=pd.concat([g.read_file(f'zip://web/np.zip!Nepal/{y}.shp').to_crs(32645) for y in range(2015,2020)],ignore_index=True)
r.geometry=r.geometry.make_valid()
bgs='https://webapps.bgs.ac.uk/services/ngdc/accessions/index.html#item'
data={'V20':(optical(),'10.1002/esp.5775'),'L11':(radar(),'10.1038/s41598-022-10016-2'),
'Slump':(field[field.Type.str.contains('Slump',na=False)],bgs+'166947|'+bgs+'166965'),
'Field':(field[~field.Type.isin(['Ancient fan','Relict'])],bgs+'166947|'+bgs+'166965'),
'Reactivated':(asm[asm.Reactivate.str.upper()=='Y'],bgs+'166966'),
'Monsoon':(asm,bgs+'166966'),'RecentRain':(asm[pd.to_numeric(asm.Monsoon_Ye)>=2015],bgs+'166966'),
'Quake':(qq,'10.5066/P9GJS016'),'Rasuwa':(r,'10.1080/15481603.2023.2182057'),
'Cliffs':(combined(['Langtang.gpkg','Lirung.gpkg']),'10.1017/jog.2024.57')}
points=g.GeoSeries(g.points_from_xy(s.lon,s.lat,crs=4326),index=s.index).to_crs(32645)
cover=s.lon.between(85.75-99*.2/1039,85.75+1091*.2/1039)&s.lat.between(27.95-616*.1/587,27.95+40*.1/587)
print('V20 map centres',cover.sum(),s[cover].search_state.value_counts().to_dict())
un=s.old_was_unsearched;test=s.search_state.isin(['moving','no motion above X']);wide=un&(test|s.search_state.eq('searched, not measurable'))
main=p[p.design=='main']
ice=un&s.flag&s.rock&s.ice_free
s[ice&~s.index.isin(main.unit)].reset_index()[['unit_id','block','area_km2','face','height','slope']].to_csv('out/unmatched.csv',index=False)
s['group']=np.select([s.flag,s.search_state=='no motion above X'],['flag','quiet'],'other')
reverse=[];allhits=[];layers=[];objs=[];links=[];stats=[]
def ratio(a,b):
 if b==0:return np.inf if a else np.nan
 return a/b
def boot(a,b,v,own=False):
 c1=v.cell.values;c2=v.quiet_cell.values if own else c1
 cells=np.union1d(c1,c2);m=len(cells)
 if not m:return [0,np.nan,np.nan,0,0]
 def cnt(c,w):return np.bincount(np.searchsorted(cells,c),weights=w,minlength=m)
 counts=np.column_stack([cnt(c1,a),cnt(c2,b),cnt(c1,None),cnt(c2,None)])
 rng=np.random.default_rng(811)
 t=rng.multinomial(m,np.full(m,1/m),size=10000)@counts
 with np.errstate(invalid='ignore',divide='ignore'):z=(t[:,0]/t[:,2])/(t[:,1]/t[:,3])
 bad=np.isnan(z);bounds=[np.nan,np.nan]
 if m>=2 and not bad.all() and (a.sum() or b.sum()):bounds=np.quantile(z[~bad],[.025,.975],method='inverted_cdf')
 return [m,*bounds,bad.sum(),np.isposinf(z).sum()]
def analyze(k,hit,method,v,tag):
 x=hit.loc[v.unit].to_numpy(int); y=hit.loc[v.partner].to_numpy(int)
 n=len(x)
 for own in ([False,True] if tag=='main' and method=='1r' else [False]):
  stats.append([k,method,tag,'geographic' if own else 'paired',n,v.partner.nunique(),x.sum(),y.sum(),v.partner[y>0].nunique(),(x*y).sum(),ratio(x.sum(),n),ratio(y.sum(),n),ratio(x.sum(),y.sum()),*boot(x,y,v,own)])
def matched(k,hit,method,doi,design,dist=None):
 aa=p[p.design==design]
 for role,unit,partner in [('case','unit','partner'),('control','partner','unit')]:
  links.append(pd.DataFrame(dict(unit=aa[unit],inventory=k,source_doi=doi if doi.startswith('10.') else ('10.1038/s41467-021-26964-8' if k in ['Monsoon','RecentRain','Reactivated'] else ''),matched_partner=aa[partner],source=doi,role=role,hit=hit.loc[aa[unit]].to_numpy(),distance_m=dist.loc[aa[unit]].to_numpy() if dist is not None else np.nan,design=design)))
for k,(z,doi) in data.items():
 z=z.reset_index(drop=True)
 assert z.crs.to_epsg()==32645 and z.is_valid.all()
 tree=sh.STRtree(z.geometry.values)
 inds,di=tree.query_nearest(points.values,return_distance=True,all_matches=False)
 assert np.array_equal(inds[0],np.arange(len(s)))
 dist=pd.Series(di,index=s.index)
 for mult in [1,0,.5,1.5]:
  method=str(mult)+'r';hit=dist<=s.radius*mult
  if mult==1:
   matched(k,hit,method,doi,'main',dist)
   ix=s.index[hit]
   allhits.append(pd.DataFrame(dict(unit=ix,inventory=k,source=doi,distance_m=dist.loc[ix].values,radius_m=s.radius.loc[ix].values,search_state=s.search_state.loc[ix].values,previously_unsearched=un.loc[ix].values)))
  layers.append([k,len(z),method,hit.sum(),(hit&un).sum(),(hit&un&s.flag).sum(),(hit&ice).sum(),(hit&un&(s.group=='quiet')).sum(),(hit&un&s.flag&s.rock&s.dual&s.repeat).sum(),(hit&ice&s.dual&s.repeat).sum()])
  for tag,v in p[p.design!='internal'].groupby('design'):
   analyze(k,hit,method,v,tag)
  if k=='V20':
   sub=main[cover.loc[main.unit].values & cover.loc[main.partner].values]
   analyze(k,hit,method,sub,'covered')
  if k in ['V20','L11']:
   for j,t in z.iterrows():
    dd=points.distance(t.geometry);mask=dd<=s.radius*mult
    for nm,sample in [('new_tested',un&test),('all_tested',test),('new_broad',wide)]:
     u=s[mask&sample];neg=u[u.group=='quiet']
     faster=neg.X_cm_per_yr<t.cm_yr
     objs.append([k,method,nm,t.source_id,t.cm_yr,len(u),u.flag.sum(),len(neg),int(faster.sum()),int((faster&(neg.X_tested_up_to_cm_per_yr>=t.cm_yr)).sum()),dd[sample].min(),t.geometry.area/1e6,t.km2])
     if len(u):
      for ind,b in u.iterrows(): reverse.append([k,method,nm,t.source_id,ind,b.search_state,t.cm_yr,b.X_cm_per_yr,b.X_tested_up_to_cm_per_yr])
for k,hit in [('internal_RG10',s.rock_glacier_share>=.1),('internal_RGany',s.rock_glacier_share>0)]:
 a=p[p.design=='internal'];analyze(k,hit,'unit',a,'internal')
 matched(k,hit,'unit','packet rock_glacier_share (not independent)','internal')
 analyze(k,hit,'unit',p[p.design=='allquiet'],'allquiet')
def emit(a,n,c):
 df=pd.DataFrame(a,columns=c.split());df.to_csv('out/'+n+'.csv',index=False,float_format='%.7g',na_rep='NA');return df
res=emit(stats,'ratios','inventory radius design bootstrap n_pairs n_controls_unique flagged_hits quiet_hits_weighted quiet_hits_unique both_hits flagged_rate quiet_rate ratio cells low95 high95 undefined_draws infinite_draws')
print(res[(res.design.isin(['main','internal','covered']))&(res.bootstrap=='paired')&(res.radius.isin(['1r','unit']))].to_string(index=False))
print(emit(layers,'counts','inventory features radius hits_full hits_new flags_811 flags_395 negatives_4559 strict50 strict49').query('radius=="1r"').to_string(index=False))
pd.concat(links).to_csv('out/overlaps.csv',index=False,float_format='%.3f')
pd.concat(allhits).to_csv('out/all_hits.csv',index=False,float_format='%.3f')
d=emit(objs,'objects','inventory radius sample object published_cm_y units flags quiet numerical_above_X above_X_within_ceiling nearest_unit_m approx_km2 published_km2')
emit(reverse,'reverse_links','inventory radius sample object unit state published_cm_y X ceiling')
R=[]
for key,a in d.groupby(['inventory','radius','sample']):
 b=a[a.units>0];n=len(b);ff=(b['flags']>0).sum();xx=((b['flags']==0)&(b.quiet>0)).sum();fast=((b['flags']==0)&(b.numerical_above_X>0)).sum()
 R.append([*key,len(a),n,ff,ratio(ff,n),xx,fast,ratio(fast,n),b.published_cm_y.count(),a.nearest_unit_m.min()])
print(emit(R,'reverse','inventory radius sample mapped on_ground flagged flagged_share X_only X_only_faster_numeric share_numeric speed_known closest_m').query('radius=="1r"'))
flags=s[un&s.flag]
v=flags
funnel=[]
for title,rule in [('new flags',np.ones(len(flags),bool)),('rock or soil',flags.rock),('both flag',flags.dual),('repeat',flags.repeat),('ice free',flags.ice_free),('positive all-years speed',flags.speed_all_cm_per_yr>0),('no mapped rock glacier share',flags.rock_glacier_share==0),('zero ice and glacier shares',(flags.ice_share_2021==0)&(flags.glacier_share_2010==0))]:
 v=v.loc[rule if isinstance(rule,np.ndarray) else rule.loc[v.index]]
 funnel.append([title,len(v),v.block.nunique(),v.cell.nunique(),v.line_of_sight.str.startswith('towards',na=False).sum()])
print(emit(funnel,'filters','cumulative n blocks cells towards'))
a=s[ice&s.dual&s.repeat].copy()
a['both_half']=a.looks_measuring.str.contains('A',na=False)&a.looks_measuring.str.contains('D',na=False)
a['first_review']=a.both_half&(a.rock_glacier_share==0)
a.reset_index()[['unit_id','block','both_directions','looks_measuring','years','repeats','ice_free','ice_share_2021','glacier_share_2010','rock_glacier_share','line_of_sight','speed_all_cm_per_yr','both_half','first_review']].to_csv('out/review.csv',index=False)
