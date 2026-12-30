"""Audit LiCSAR processed product comparison separately from unfiltered phase."""
from compare import wrap,pred,read,write,st
import datetime
previous=read('s1_pairs.csv')
assert len(previous)==64
wanted={(r['frame'][:4],r['pair']):r for r in previous if float(r['coh'])>=.3}
assert len(wanted)==21
rows=read('processed.csv')
assert len(rows)==len(wanted) and {(r['frame'][:4],r['pair']) for r in rows}==set(wanted)
results=[];points=[]
for r in rows:
 t=r['frame'][:4];v=wanted[t,r['pair']]
 assert abs(float(r['coh'])-float(v['coh']))<=.0002
 if r['point_mm'] in ('','nan','NA'):continue
 assert float(r['coh'])>=.3 and int(r['nref'])>=20 and float(r['R'])>=.5
 m=float(r['point_mm']);assert -13.876<=m<=13.876
 y=next(v['wrapped_mm'] for v in pred if v['frame']==t)
 points.append(dict(frame=t,pair=r['pair'],product=r['product'],signed=m,expected=y,error=round(abs(wrap(m-y)),5),null_error=round(abs(m),5),flipped_error=round(abs(wrap(m+y)),5)))
for t,product in sorted(set((r['frame'],r['product']) for r in points)):
 v=[r for r in points if r['frame']==t and r['product']==product]
 item=dict(frame=t,product=product,n=len(v),**{k:round(st.median(w[k] for w in v),4) for k in ('signed','expected','error','null_error','flipped_error')},positive=sum(w['signed']>0 for w in v))
 print(item);results.append(item)
write('s1_residuals.csv',points)
write('s1_processed_summary.csv',results)

