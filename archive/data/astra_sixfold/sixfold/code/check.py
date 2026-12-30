from satellite import *
def check():
 # Hand-built edge cases
 t=pd.date_range('2000-01-01',periods=800)
 def daily(x):return speed(pd.DataFrame({'x':x},index=t[:len(x)]),'daily',1,1,None)
 a=daily(np.arange(800,dtype=float))
 assert np.isclose(a.g.iloc[-1],6/7) and a.method.iloc[156]=='-' and a.method.iloc[157]=='b' and a.method.iloc[731]=='a'
 y=np.arange(800,dtype=float);y[399:]+=1000
 assert np.isclose(daily(y).g.iloc[399],6/7)
 y[401]=np.nan
 assert daily(y).g.iloc[401:409].isna().all()
 # Prepending a new future cannot alter any past decision.
 for j in (158,370,740):
  pd.testing.assert_frame_equal(daily(y[:j]),daily(y).iloc[:j])
 r=pd.Series([1.,8.,9.,0.,7.],index=[-98,-95,-60,-23,-7])
 assert list(r.index[starts(r,6)])==[-95,-7]
 frame=pd.DataFrame({'x':[0.,99.,100.,205.,309.]},index=t[:60:12])
 b=speed(frame,'coarse',12,1,None)
 assert b.g.iloc[2]==1/12 and b.g.iloc[4]==104/12
 # Hand constructed twin control, only one can vote
 w=daily(np.r_[np.arange(300),np.arange(300,600)*15])
 assert score('T',{'1':a,'2':w},2).ratio.max()<6
 # Varying missing dates, compare satellite history against independent date filtering
 tt=t[::12];v=np.arange(len(tt)*2,dtype=float).reshape(-1,2);v[::7]=np.nan
 B=history(v,tt,12,tt[0])
 for j in range(len(tt)):
  if not np.isfinite(v[j,0]):continue
  old=[np.median(v[(tt.year==i)&(tt.month==tt[j].month)&np.isfinite(v[:,0])],axis=0) for i in range(2000,tt[j].year) if any((tt.year==i)&(tt.month==tt[j].month)&np.isfinite(v[:,0]))]
  broad=v[(tt<tt[j]-pd.Timedelta(90,'d'))&np.isfinite(v[:,0])]
  expected=np.median(old,axis=0) if len(old)>=2 and tt[j]>=tt[0]+pd.DateOffset(years=2) else np.median(broad,axis=0) if len(broad)>=5 else np.full(2,np.nan)
  assert np.allclose(B[j],expected,equal_nan=True)
 # Two losses on consecutive true pairs, subsequent valid readings must restart
 tx=pd.date_range(end='2023-06-14',periods=40,freq='6D')
 test=np.zeros(40);test[-5:]=[0,22,44,44,44]
 x={'x':pd.DataFrame({'x':test},index=tx),'res':1,'mode':'daily','step':1}
 z=list(panel({'x':x},tx,6,False,np.random.default_rng(4),'Brienz'))
 assert z[2]['lost']==2 and z[2]['query7']==1 and z[2]['p7']==0 and z[2]['either7']==1
 assert z[3]['lost']==0 and z[3]['query7']==0
 # Reconstruct starts from score rows without calling native state logic
 cases=pd.read_csv(O/'cases.csv').set_index('place')
 dec=pd.read_csv(O/'decisions.csv',parse_dates=['day'])
 assert not dec.duplicated(['place','day']).any()
 for k,d in dec.groupby('place'):
  prev=False;alarms=[];r=cases.loc[k]
  for b in d.itertuples():
   assert np.isclose(b.g/b.usual,b.ratio,rtol=1e-7)
   assert b.start==bool(b.ratio>=6 and not prev)
   if b.start:alarms.append(b.lead)
   prev=b.ratio>=6
  if pd.notna(r.warn7):
   assert d.day.max()<pd.Timestamp(r.event)
   for h in (7,1):
    lead=max([i for i in alarms if h<=i<=90],default=0)
    assert (lead>0)==r['warn'+str(h)] and (not lead or lead==r['lead'+str(h)])
  assert sum(pd.isna(i) or i>90 for i in alarms)==r.false_starts
  ex=d[(d.lead>90)|d.lead.isna()].support.sum()/365.25
  assert np.isclose(ex,r.years)
 annual=pd.read_csv(O/'annual.csv').query('level==6')
 for k,g in annual.groupby('place'):
  assert g.starts.sum()==cases.loc[k].false_starts and np.isclose(g.days.sum()/365.25,cases.loc[k].years)
 phase=pd.read_csv(O/'phases.csv');sat=pd.read_csv(O/'satellite.csv')
 assert len(phase)==22*42*7*2 and len(sat)==22*3*7*2
 assert not phase.duplicated(['place','source','days','phase','sigma','band']).any()
 assert (phase.p7<=phase.p1).all() and (phase.p7<=phase.either7).all()
 assert ((phase.phase_valid==0)&(phase.p7!=0)).sum()==0
 assert (phase.lost+phase.absent<=phase.images).all()
 assert set(phase.place)==set(cases.index[cases.warn7.notna()])
 for (k,s,d,m,b),g in phase.groupby(['place','source','days','sigma','band']):
  assert sorted(g.phase)==list(range(d))
  f=sat[(sat.place==k)&(sat.source==s)&(sat.days==d)&(sat.sigma==m)&(sat.band==b)]
  assert np.isclose(f.p7.item(),g.p7.mean())
 assert (cases.loc[cases.panel=='new','warn7'].sum(),cases.loc[cases.panel=='new','warn7'].count())==(9,17)
 assert cases.loc[cases.panel=='control','per_year'].mean()>2
 print('PASS | freeze hashes, daily and coarse guards, date boundaries, prefix invariance, two-point rule, satellite histories, loss semantics, decision ledger, annual exposures and all phase aggregates')
if __name__=='__main__':check()
