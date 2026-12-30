from data import *
def speed(x,mode,step,res,err):
 daily=mode in ('daily','mix','vector')
 if daily:
  y=x.asfreq('D'); dx=y.diff().values
  net=y.diff(7).values
  if mode=='vector':
   norm=np.linalg.norm(dx,axis=1)
   mat=np.lib.stride_tricks.sliding_window_view(np.pad(norm,(6,0),constant_values=np.nan),7)
   removed=dx[np.arange(len(y))-6+np.argmax(mat,axis=1)] if len(y)>=7 else dx
   v=np.linalg.norm(net,axis=1)/7
   g=np.minimum(v,np.linalg.norm(net-removed,axis=1)/7)
   a=pd.Series(v,index=y.index); b=pd.Series(g,index=y.index)
   a[y.iloc[:,0].rolling(8).count().fillna(0)<8]=np.nan;b[a.isna()]=np.nan
  else:
   a=y.iloc[:,0].diff(7)/7
   b=a-y.iloc[:,0].diff().rolling(7).max().clip(lower=0)/7
   a[b.isna()]=np.nan
  v=a.reindex(x.index);g=b.reindex(x.index);f=pd.Series(res/7,index=x.index);wt=pd.Series(1.,index=x.index)
 if not daily or mode=='mix':
  dt=x.index.to_series().diff().dt.days.astype(float)
  if mode=='velocity':
   dt=x.index.to_series().dt.days_in_month.astype(float)
   w=x.iloc[:,0];h=np.minimum(w,w.shift()).where(x.index.to_series().diff().dt.days<=31)
   floor=err.reindex(x.index).fillna(res).where(lambda t:t>0,res)
  else:
   w=(x.iloc[:,0].diff()/dt).where(dt<=max(30,step*2.5))
   if mode=='abs':w=w.abs()
   h=np.minimum(w,w.shift());floor=res/dt
  if mode=='mix':
   m=v.notna();v=v.where(m,w);g=g.where(m,h);f=f.where(m,floor);wt=wt.where(m,dt)
  else:v,g,f,wt=w,h,floor,dt
 t=x.index;yr=t.year;mo=t.month
 tab=pd.DataFrame(dict(v=v,g=g,f=f,wt=wt))
 old=pd.DataFrame(dict(med=v.expanding(3).median(),days=wt.clip(upper=30).where(v.notna(),0).cumsum()))
 base=old.med.where(old.days>=60).reindex(t-pd.Timedelta(91,'d'),method='ffill').values.copy()
 method=np.where(np.isfinite(base),'b','-')
 yearmed=v.groupby([mo,yr]).agg(['median','count'])
 yearmed=yearmed['median'].where(yearmed['count']>=(14 if daily and mode!='mix' else 1))
 for (m,j) in yearmed.index:
  mask=(yr==j)&(mo==m)&(t>=t[0]+pd.DateOffset(years=2))
  if not mask.any():continue
  sub=yearmed.loc[m];sub=sub[sub.index<j].dropna()
  if len(sub)>=2:base[mask]=sub.median();method[mask]='a'
 tab['base']=base;tab['method']=method
 return tab
def quorum(k,streams):
 ids=set(s.split('_')[0] if d['mode']=='vector' else s for s,d in streams.items())
 return 1 if k=='Gradenbach' or len(ids)==1 else 2
def score(k,channels,q,scale=1,raw=False):
 # Segment names with the same Swiss station ID do not overlap.
 z=pd.concat(channels,names=['sensor','day']).reset_index()
 z['usual']=np.maximum(z.base,z.f*scale)
 z['ratio']=(z.v if raw else z.g)/z.usual
 z['ratio']=z.ratio.round(9)
 z=z.dropna(subset=['ratio']).sort_values(['day','ratio','sensor'],ascending=[True,False,True])
 z['floor_hit']=z.base<z.f*scale
 z['rank']=z.groupby('day').cumcount()+1
 z=z[z['rank']<=q].copy()
 z['support']=z.groupby('day').wt.transform('min')
 z['anyfloor']=z.groupby('day').floor_hit.transform('max')
 z=z[z['rank']==q].set_index('day')
 # Avoid counting time twice in mixed support.
 z['support']=np.minimum(z.support,z.index.to_series().diff().dt.days.fillna(z.support))
 return z
def starts(r,level):
 high=r>=level
 return high&~high.shift(fill_value=False)
def summarize(k,z,L=6,variant='primary',details=False):
 r=S.loc[k];event=date(r.event_or_end);fail=pd.notna(event)
 a=dict(place=k,panel=r.panel,kind=r.kind,size_m3=r.m3,origin=r.origin,event=r.event_or_end,level=L,variant=variant)
 z=z.copy()
 z['start']=starts(z.ratio,L);z['lead']=(event-z.index).days if fail else np.nan
 early=z[z.lead>90] if fail else z
 n=early.start.sum();ex=early.support.sum()/365.25
 a.update(decisions=len(z),false_starts=n,years=ex,per_year=n/ex if ex else np.nan,starts=z.start.sum(),first_high=bool(len(z) and z.start.iloc[0]),any_floor=bool(z.anyfloor.any()),share_floor=z.anyfloor.mean(),methods=''.join(sorted(set(z.method))))
 if fail:
  w=z[z.lead.between(7,90)]
  a.update(judged=bool(len(w)),n_week=len(w),support_week=sum(np.minimum(w.support,91-w.lead)),judged1=bool(z.lead.between(1,90).any()))
  for h in [7,1]:
   d=z[z.lead.between(h,90)&z.start]
   a['warn'+str(h)]=int(len(d)>0) if a['judged' if h==7 else 'judged1'] else np.nan
   a['lead'+str(h)]=int(d.lead.iloc[0]) if len(d) else np.nan
  for h in [30,14,7,3,1]:
   a['max_last_'+str(h)]=z.ratio[z.lead<=h].max()
   a['at_'+str(h)]=z.ratio[z.lead==h].max()
   a['max90_to_'+str(h)]=z.ratio[z.lead.between(h,90)].max()
  accel=z.lead[(z.lead<=90)&(z.ratio>=2)].max()
  a['speedup_days']=accel
  a['speedup_group']='absent' if pd.isna(accel) else '1-14' if accel<=14 else '15-45' if accel<=45 else '46-90'
  a['standing_in']=bool(len(early) and early.ratio.iloc[-1]>=L)
  point=w[w.start].head(1) if w.start.any() else w.tail(1)
 else:point=z.tail(1)
 if len(point):
  b=point.iloc[0]
  a.update(reference_day=str(point.index[0].date()),sensor=b.sensor,method=b.method,median_mm_d=b.base,usual_mm_d=b.usual,usual_mm_yr=b.usual*365.25,resolution_mm_d=b.f,floored=b.floor_hit)
 if details:
  z['place']=k;z['panel']=r.panel;z['level']=L
  rows=[]
  for year,g in early.groupby(early.index.year):
   days=g.support.sum()
   rows.append(dict(place=k,panel=r.panel,level=L,year=year,decisions=len(g),starts=g.start.sum(),days=days,starts_per_year=g.start.sum()*365.25/days))
  return a,z,rows
 return a
def run():
 D=getall();rows=[];log=[];years=[];events=[];elig=[]
 for k,d in D.items():
  ch={s:speed(**v) for s,v in d.items()};q=quorum(k,d)
  z=score(k,ch,q)
  for s,y in ch.items():elig.append(dict(place=k,sensor=s,need=q,valid_speeds=y.v.count(),with_usual=(y.g.notna()&y.base.notna()).sum(),a=(y.g.notna()&(y.method=='a')).sum(),b=(y.g.notna()&(y.method=='b')).sum()))
  for L in (3,4,6,8,11):
   a,t,h=summarize(k,z,L,details=True);rows.append(a);years+=h
   if L==6:log.append(t.reset_index())
   events.append(t[t.start].reset_index())
  for name,m,b in [('half_floor',.5,False),('double_floor',2,False),('unguarded',1,True)]+([('units_m',.001,False)] if k=='Galterengraben' else []):
   rows.append(summarize(k,score(k,ch,q,m,b),6,name))
 for f,x in [('scores',pd.DataFrame(rows)),('annual',pd.DataFrame(years)),('starts',pd.concat(events)),('eligibility',pd.DataFrame(elig)),('decisions',pd.concat(log))]:
  x.to_csv(O/(f+'.csv'),index=False,float_format='%.14g')
 a=pd.DataFrame(rows).query("level==6 and variant=='primary'")
 print(a[a.event!='-'][['place','panel','judged','n_week','support_week','warn7','lead7','lead1','false_starts']].to_string(index=False))
 print(a[a.panel=='control'][['place','years','false_starts','per_year']].to_string(index=False))
 print(a.groupby('panel').agg({'warn7':['sum','count'],'per_year':'mean'}))
if __name__=='__main__':run()
