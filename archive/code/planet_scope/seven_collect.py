from seven_compare import d,read,write,sites
import json,statistics as st
from pathlib import Path
def get(root,name):
 l=[row for f in sorted((d/root).glob('*/'+name+'.csv')) for row in read(f)]
 if l:write(name.replace('*_','')+'.csv',l)
 return l
sen=get('control','*_sensitivity')
group=get('control','*_groups')
tr=get('topography','terrain_models')
held=get('topography','spatial_holdouts')
a=read(d/'comparison.csv')
rows=[]
for k in sites:
 for pair in ('first','repeat','base','later'):
  p=[r for r in a if r['site']==k and r['pair']==pair]
  m,n=[next(r for r in p if r['band']==b and r['mode']=='screened') for b in ['red','nir']]
  def cm(r,field='axis_m'):
   return round(100*float(r[field]),2) if r and r.get(field,'')!='' else ''
  t=next((r for r in sen if r['site']==k and r['pair']==pair),None)
  ok=m['quality']=='OK';nir=n['quality']=='OK'
  if pair in ('first','repeat') and ok:assert t and abs(cm(t,'signed')-cm(m))<.02
  b=next((r for r in tr if r['site']==k and r['pair']==pair and r['model']=='terrain'),None)
  pos=[r for r in p if r['mode'] in ('north','south','east','west') and r['quality']=='OK']
  red=cm(m) if ok else ''
  group90=cm(m,'group90') if ok else ''
  expected=cm(m,'pred_m')
  criteria=bool(ok and nir and group90!='' and group90<expected and abs(red-expected)<=group90 and cm(n)>0 and cm(m,'plane_axis_m')>0)
  x=dict(site=k,pair=pair,start=m['start'],end=m['end'],rate_cm_y=m['rate_cm_y'],projected_cm=expected,red_cm=red,affine_cm=cm(m,'plane_axis_m') if ok else '',nir_cm=cm(n) if nir else '',cross_cm=cm(m,'cross_m') if ok else '',alternative_unit_axis_cm=cm(m,'unit_axis_m') if ok else '',group90_cm=group90,abs_axis90_cm=cm(t,'abs_axis90'),backward_cm=cm(t,'backward'),terrain_cm=cm(b,'along_m'),injection_response_cm=cm(t,'recovered_plus'),unshifted_fraction=t['false_positive_fraction'] if t else '',injected_fraction=t['signal_threshold_fraction'] if t else '',translated_usable=len(pos),translated_positive=sum(float(r['axis_m'])>0 for r in pos),overlap_pct=round(float(m['clear']),1),target=m['target'],background=m['background'],quality=m['quality'],direction='unresolved' if not ok else 'downhill' if red>0 else 'uphill' if red<0 else 'zero',meets_pair_check=criteria if pair in ('first','repeat') else '')
  rows.append(x)
  if ok and pair in ('first','repeat'):print(k,pair,*(x[key] for key in ['projected_cm','red_cm','nir_cm','affine_cm','terrain_cm','backward_cm','group90_cm','abs_axis90_cm','injection_response_cm']))
write('site_checks.csv',rows)
q=[r for r in rows if r['pair'] in ('first','repeat') and r['quality']=='OK']
if q:print('quality',len(q),'above threshold',*[round(st.mean(float(r[key]) for r in q if r[key]!=''),3) for key in ['unshifted_fraction','injected_fraction']])
for model in ['median','terrain','position','combined']:
 r=[x for x in tr if x['model']==model and x['pair'] in ('first','repeat')]
 print(model,len(r),'median error',round(st.median(float(x['median_radial']) for x in r),3),'wins',sum(float(v['median_radial'])<float(m['median_radial']) for v in r for m in tr if m['model']=='median' and m['site']==v['site'] and m['pair']==v['pair']))

