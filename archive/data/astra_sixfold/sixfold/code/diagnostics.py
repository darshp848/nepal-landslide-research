"""Secondary diagnostics, no role in the frozen decision."""
from satellite import *
def run():
 a=pd.read_csv(O/'satellite.csv')
 s=pd.read_csv(O/'cases.csv').query("panel=='new' and warn7==warn7").set_index('place')
 x=a[a.panel=='new'].copy()
 x['native_warning']=x.place.map(s.warn7)
 x['case_type']=x.place.map(s.kind)
 x['quality']=x.place.map(s.origin)
 x['coverage']=x.phases_scored7/x.days
 sg=[]
 for label in ['native_warning','case_type','quality']:
  for (cohort,src,d,sig,b),y in x.groupby([label,'source','days','sigma','band']):
   sg.append(dict(split=label,group=cohort,source=src,days=d,sigma=sig,band=b,n=len(y),**y[['coverage','p7','either7','query7','p1']].mean().to_dict()))
 pd.DataFrame(sg).to_csv(O/'satellite_splits.csv',index=False,float_format='%.8g')
 # The plotted units in the 52 supplement may have been left unconverted.
 k='Galterengraben';D=getall()[k]
 for v in D.values():v['x']*=1000
 alt=pd.DataFrame([r for d in (6,12,24) for r in worker((k,D,d))])
 alt.groupby(['days','sigma','band'])[['p7','p1','either7','either1','query7','query1','phase_valid']].mean().to_csv(O/'galter_metres.csv')
 # Reconcile forecasts with independently summed alternative denominators
 r=pd.read_csv(O/'cases.csv').query("panel=='control'")
 out=[]
 for drop in r.place:
  b=r[r.place!=drop]
  out.append(dict(excluding=drop,mean_rate=b.per_year.mean(),pooled=b.false_starts.sum()/b.years.sum()))
 pd.DataFrame(out).to_csv(O/'leave_one_out.csv',index=False,float_format='%.7g')
if __name__=='__main__':run()
