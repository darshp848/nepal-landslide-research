import pandas as pd,numpy as np,statsmodels.formula.api as sm
from scipy.spatial import cKDTree
s=pd.read_csv('packet/fillcat/states.csv').merge(pd.read_csv('out/terrain.csv'),validate='1:1')
s=s[s.old_was_unsearched&s.search_state.isin(['moving','no motion above X'])&s.block_trustworthy].copy()
s['flag']=s.search_state.eq('moving').astype(int)
s['north']=((s.downslope_direction_deg+45)%360<90).astype(int)
s['east']=np.sin(np.radians(s.downslope_direction_deg))
s['delta']=abs((s.dem_face-s.downslope_direction_deg+180)%360-180)
s['cell']=np.floor(s.lon*10)*1000+np.floor(s.lat*10)
s['lnarea']=np.log(s.area_km2)
s['look']=s.looks_measuring.fillna('')
s['A']=s.look.str.contains('A').astype(int);s['D']=s.look.str.contains('D').astype(int)
s['none']=((s.A+s.D)==0).astype(int)
s['dual']=s.both_directions.str.startswith('ascending',na=False)
s['toward']=s.line_of_sight.str.startswith('towards',na=False)
s['away']=s.line_of_sight.str.startswith('away',na=False)
s['repeat']=s.repeats=='yes'
s['only019']=s.looks_flagging.eq('019D')
s['ring']=np.array([s.flag.iloc[k].sum()-v for k,v in zip(cKDTree(s[['lon','lat']]*[98000,111000]).query_ball_tree(cKDTree(s[['lon','lat']]*[98000,111000]),1500),s.flag)])
z=s[s.flag==1]
print(s.groupby('flag')[['height','slope','bare','snow','vegetated','relief','delta','area_km2','north','ring','A','D','none']].mean().T)
print(z.groupby('ground')[['dual','repeat','toward','away','only019','north']].sum(),z.speed_all_cm_per_yr.describe(),z.speed_look.value_counts(),z.ice_free.value_counts())
print('strict',z[z.ground.eq('rock or soil slope')&z.dual&z.repeat].ice_free.value_counts())
print('angle',s.delta.describe(),s.height.describe())
groups={'north':s.north==1,'high':s.height>=5000,'vegetated':s.vegetated>=.5,'snow':s.snow>=.1,'ice':~s.ice_free,'glacier':s.glacier_share_2010>0,'cold':(s.height>=5000)|(s.snow>=.1)|~s.ice_free,'relief':s.relief>=200,'bare':s.bare>=.5,'small':s.area_km2<.3,'discordant_face':s.delta>=45,'neighbour':s.ring>=1,'cluster':s.ring>=3,'RG':s.rock_glacier_share>0,'north_cold':(s.north==1)&(s.height>=5000),'north_warm':(s.north==1)&(s.height<5000),'north_icefree':(s.north==1)&s.ice_free,'onlyD':(s.D==1)&(s.A==0),'onlyA':(s.D==0)&(s.A==1),'bothMeasuring':(s.D==1)&(s.A==1)}
rows=[]
for k,v in groups.items():
 f=v[s.flag==1]; c=v[s.flag==0];rows.append([k,f.sum(),len(f),f.mean(),c.sum(),len(c),c.mean(),f.sum()-len(f)*c.mean(),z[f].repeat.sum(),z[f].toward.sum()])
pd.DataFrame(rows,columns='screen flags all_flags fraction quiet all_quiet quiet_fraction excess_at_quiet_share repeats towards'.split()).to_csv('out/screens.csv',index=False,float_format='%.5f')
s['sector']=((s.downslope_direction_deg+22.5)%360//45).map(dict(enumerate('N NE E SE S SW W NW'.split())))
s.groupby(['sector','A','D']).agg(n=('flag','size'),flags=('flag','sum'),rate=('flag','mean'),towards=('toward','sum'),away=('away','sum'),median_height=('height','median')).to_csv('out/view.csv')
models=[]
for name,data in [('all',s),('ice-free',s[s.ice_free]),('no ice markers',s[(s.ice_share_2021==0)&(s.glacier_share_2010==0)&(s.rock_glacier_share==0)])]:
 for extra in ['',' + C(block)+lnarea+slope+height+I((height/1000)**2)+east',' + C(block)+lnarea+slope+height+I((height/1000)**2)+east+A+D+vegetated+snow+relief+ice_share_2021+glacier_share_2010+rock_glacier_share']:
  formula='flag ~ north'+extra
  a=data if 'A+' not in extra else data[data.none==0]
  if "C(block)" in formula:a=a[a.groupby("block").flag.transform("nunique")==2]
  if name=="no ice markers":formula=formula.split("+ice_share")[0]
  mod=sm.logit(formula,a).fit(disp=False,cov_type='cluster',cov_kwds={'groups':a.cell})
  for term in mod.params.index:
   models.append([name,formula,len(a),a.flag.sum(),term,np.exp(mod.params[term]),*np.exp(mod.conf_int().loc[term])])
pd.DataFrame(models,columns='sample model n cases term odds_ratio low high'.split()).to_csv('out/models.csv',index=False)
