import numpy as np,pandas as pd
from scipy.optimize import linear_sum_assignment
def units():
 s=pd.read_csv('packet/fillcat/states.csv').merge(pd.read_csv('out/terrain.csv'),validate='1:1').sort_values('unit_id').set_index('unit_id')
 s['cell']=(np.floor(s.lon*10)*1000+np.floor(s.lat*10)).astype(int)
 s['radius']=np.sqrt(s.area_km2*1e6/np.pi)
 s['face']=s.downslope_direction_deg
 s['logarea']=np.log(s.area_km2)
 s['rock']=s.ground=='rock or soil slope'
 s['dual']=s.both_directions.str.startswith('ascending',na=False)
 s['repeat']=s.repeats=='yes'
 s['flag']=s.search_state=='moving'
 return s
def match(s,mode):
 ok=s.block_trustworthy&s.old_was_unsearched&s.ice_free
 yes=ok&s.rock&s.flag
 no=ok&(s.search_state=='no motion above X')&(s.rock_glacier_share<.1)
 if mode=='symmetric':yes &=s.rock_glacier_share<.1
 if mode=='allquiet':no=ok&(s.search_state=='no motion above X')
 if mode=='strict':yes &=s.dual&s.repeat
 if mode=='internal':yes=ok&s.flag;no=ok&(s.search_state=='no motion above X')
 rows=[]
 for block,a in s[yes].groupby('block'):
  b=s[no&(s.block==block)]
  if b.empty:continue
  def diff(c):return abs(a[c].values[:,None]-b[c].values)
  h,t,f,l=diff('height'),diff('slope'),diff('face'),diff('logarea');f=np.minimum(f,360-f)
  dist=(h/300)**2+(t/6)**2+(f/30)**2+(l/np.log(2))**2
  valid=(h<=400)&(t<=8)&(f<=35)&(l<=np.log(2))
  if mode=='local':valid &= diff('cell')==0
  if mode=='view':
   for look in ['A','D']:
    valid &= a.looks_measuring.fillna('').str.contains(look).values[:,None]==b.looks_measuring.fillna('').str.contains(look).values
   dist+=(diff('vegetated')/.3)**2+(diff('snow')/.12)**2
  cost=np.where(valid,dist,1e6)
  if mode=='unique':ii,jj=linear_sum_assignment(cost)
  else:ii,jj=np.arange(len(a)),cost.argmin(axis=1)
  for i,j in zip(ii,jj):
   if valid[i,j]:rows.append([mode,a.index[i],b.index[j],block,a.cell.iloc[i],b.cell.iloc[j],h[i,j],t[i,j],f[i,j],np.exp(l[i,j]),dist[i,j]])
 return pd.DataFrame(rows,columns='design unit partner block cell quiet_cell height_diff slope_diff facing_diff area_factor cost'.split())
if __name__=='__main__':
 s=units();s['cos']=np.cos(np.radians(s.face));s['sin']=np.sin(np.radians(s.face))
 p=pd.concat([match(s,k) for k in ['main','symmetric','allquiet','unique','view','strict','local','internal']],ignore_index=True)
 p.to_csv('out/pairs.csv',index=False,float_format='%.6f')
 print(p.groupby('design').agg(n=('unit','size'),unique=('partner','nunique'),cells=('cell','nunique')))
 r=[]
 for k,v in p.groupby('design'):
  for c in ['height','slope','cos','sin','logarea','snow','vegetated','bare','ice_share_2021','rock_glacier_share','glacier_share_2010']:
   a=s.loc[v.unit,c].values;b=s.loc[v.partner,c].values
   r.append([k,c,a.mean(),b.mean(),abs(a-b).mean(),(a.mean()-b.mean())/np.sqrt((a.var()+b.var())/2)])
 pd.DataFrame(r,columns='design field flagged_mean quiet_mean mean_absolute_gap standardized_difference'.split()).to_csv('out/balance.csv',index=False,float_format='%.5f')
