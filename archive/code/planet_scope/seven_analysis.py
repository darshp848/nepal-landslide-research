"""Render the two rounds and create an auditable, local comparison with no account links."""
from seven_compare import d,sites,read,write,Path
import json,statistics as st,hashlib,math,re
from shapely.geometry import mapping
from shapely import from_wkt
assert d.name=='full'
c=Path(__file__).parent
h=d/'holdout'
sets=[d,h]
for r in read(h/'locked.csv'):
 assert hashlib.sha256((c/Path(r['Path']).name).read_bytes()).hexdigest().upper()==r['Hash']
scenes=[read(root/'scenes.csv') for root in sets]
extra=json.loads((h/'sites.json').read_text())
for k in sites:
 x,y=sites[k]['ids'],extra[k]['ids']
 assert len(set(i[:8] for i in x+y))==8
 for ix,r in enumerate([x,y]):assert {a['scene'] for a in scenes[ix] if a['site']==k}==set(r)
checks=[read(root/'site_checks.csv') for root in sets]
slope=read(d/'radar.csv')
raw=[read(root/'comparison.csv') for root in sets]
base={r['site']:r for r in slope}
def result(n,k,p):
 rec,=[x for x in checks[n] if x['site']==k and x['pair']==p]
 return rec
def usable(pair):return all(m['quality']=='OK' for m in pair)
def positive(pair):return usable(pair) and all(m['direction']=='downhill' for m in pair)
def support(pair,all_pairs):
 return usable(all_pairs) and all(m['meets_pair_check']=='True' for m in pair)
def show(v,digits=1,signed=True):
 if v=='':return '&mdash;'
 return format(float(v),('+' if signed else '')+'.'+str(digits)+'f').replace('-', '&minus;')
def twos(pair,col='red_cm',sign=True):
 return ' / '.join(show(m[col],1,sign) for m in pair)
def tr(cells):
 return '<tr>'+''.join('<td>'+str(x)+'</td>' for x in cells)+'</tr>'
quiet=read(Path('data/cloud/signtest/signtest_all/signtest_quiet.csv'))
reference=[];radar_table=''
for k in ['P276','P128','P493','P426','P397','P388','P370']:
 v=sites[k]['radar'];p=base[k]
 assert v['line_of_sight']=='away from the satellite'
 q=[float(r['speed_72_96d']) for r in quiet if r['kind']=='AWAY' and r['block']==v['block'] and p['frame'].startswith(r['look']+'_') and r['speed_72_96d']!='']
 desc=['yes' if p[col]=='True' else 'no' for col in ('first_period_flag','later_period_flag')]
 reference.append(dict(**p,block=v['block'],radar_line=v['line_of_sight'],n_context=len(q),context_median_cm_yr=st.median(q) if len(q)>=10 else '',context_higher=sum(z>=float(p['rate_cm_y']) for z in q) if len(q)>=10 else ''))
 obs=str(len(q))+' / '+(show(st.median(q),2,True) if len(q)>=10 else '&mdash;')
 radar_table+=tr([k,p['frame'][:4],show(p['short_cm_y'],2,False),'<b>'+show(p['rate_cm_y'],2,False)+'</b>',show(p['lo_cm_y'],2,False)+' to '+show(p['hi_cm_y'],2,False),' / '.join(desc),show(p['weakest_low'],2,False),obs])
write('radar_context.csv',reference)
rows=[];geo=[];table='';directions={};report=[];textrows=''
for k in ['P426','P397','P493','P276','P370','P388','P128']:
 p=base[k]
 r=dict(site=k,unit=p['unit'],lat=p['lat'],lon=p['lon'],radar_cm_y=float(p['rate_cm_y']),radar_low=float(p['lo_cm_y']),radar_high=float(p['hi_cm_y']),radar_frame=p['frame'],ground=p['ground'])
 cols=[f'<b>{k}</b>',show(r['radar_cm_y'],2,False)]
 textcols=[k]
 for n,label in enumerate(['initial','new']):
  both=[result(n,k,pair) for pair in ('first','repeat')]
  four=both+[result(n,k,pair) for pair in ('base','later')]
  ok=usable(both);dn=positive(both);sup=support(both,four)
  directions[n,k]=[ok,dn,sup]
  for i,m in enumerate(both):
   for v in ('red_cm','projected_cm','group90_cm','nir_cm','terrain_cm','quality'):
    a=m[v]
    r[label+'_'+str(i+1)+'_'+v]=(a if v=='quality' else float(a) if a else None)
  r[label+'_both_measured']=ok;r[label+'_both_down']=dn if ok else None;r[label+'_resolved']=sup
  link=('holdout/' if n else '')+'index.html#'+k
  cols.append(f'<a href="{link}" aria-label="{k} {label} images">'+twos(both)+'</a>')
  texture=[]
  for pair in ('first','repeat'):
   m,=[j for j in raw[n] if j['site']==k and j['pair']==pair and j['mode']=='screened' and j['band']=='red']
   good=m['loss']!='' and float(m['ring'])>=.60 and float(m['clear'])>=60
   texture.append(show(m['loss'],2) if good else '&mdash;')
  textcols.append(' / '.join(texture))
  if n==1:cols.extend([twos(both,'projected_cm',False),twos(both,'group90_cm',False)])
 status='Below error scale' if ok and all(m['group90_cm'] and float(m['projected_cm'])<float(m['group90_cm']) for m in both) else 'Only one pair' if any(m['quality']=='OK' for m in both) else 'No usable pair' if not ok else 'Check details'
 if sup:status='Meets criteria'
 cols.append(status)
 table+=tr(cols);textrows+=tr(textcols)
 rows.append(r)
 geo.append(dict(type='Feature',properties=dict(**r,interpretation='Exploratory radar candidate, status describes optical resolution only'),geometry=mapping(from_wkt(sites[k]['patch']['outline_wkt']))))
write('two_rounds.csv',rows)
(d/'seven.geojson').write_text(json.dumps(dict(type='FeatureCollection',features=geo)))
def period(n):
 return [sum(directions[n,k][j] for k in sites) for j in range(3)]
initial,late=period(0),period(1)
orig=[k for k in sites if directions[0,k][0]]
print('both, positive, supported',initial,late)
print('replication',[(k,directions[1,k]) for k in orig])
print('nominal area',sum(4*x['area'] for x in sites.values()))
stats='';inj='';terrain='';detail=''
for n,root in enumerate(sets):
 name=['Initial','New dates'][n]
 good=[m for m in checks[n] if m['pair'] in ('first','repeat') and m['quality']=='OK']
 assert all(float(m['projected_cm'])>0 for m in good)
 def medcol(field):return st.median(float(m[field]) for m in good if m[field])
 def avgcol(field):return st.mean(float(m[field]) for m in good if m[field])
 stats+=tr([name,len(good),*period(n),show(medcol('projected_cm'),1,False),show(medcol('group90_cm'),1,False)])
 inj+=tr([name,len(good),show(medcol('projected_cm'),1,False),show(medcol('injection_response_cm'),1,False),show(medcol('abs_axis90_cm'),1,False),f"{100*avgcol('unshifted_fraction'):.1f}%",f"{100*avgcol('injected_fraction'):.1f}%"])
 trn=read(root/'terrain_models.csv')
 models=['median','position','terrain','combined']
 rr=[[float(t['median_radial'])*100 for t in trn if t['pair'] in ('first','repeat') and t['model']==model] for model in models]
 assert len(set(map(len,rr)))==1
 terrain+=tr([name,len(rr[0])]+[show(st.median(x),1,False) for x in rr])
 for m in good:
  detail+=tr([name,m['site'],m['pair'],*[show(m[key]) for key in ('red_cm','backward_cm','nir_cm','affine_cm','terrain_cm')],m['translated_positive']+' / '+m['translated_usable']])
 print(name,'N',len(good),'projected cm median',medcol('projected_cm'),'noise',medcol('group90_cm'),'injection',avgcol('unshifted_fraction'),avgcol('injected_fraction'))
 print('all',[(m['site'],m['pair'],m['direction']) for m in good])
# Dot plot of the predicted horizontal change relative to grouped reference residuals.
def dotplot():
 series=[]
 for n in [0,1]:
  for m in checks[n]:
   if m['pair'] not in ('first','repeat') or m['quality']!='OK' or not m['group90_cm']:continue
   series.append((n,m['site'],m['pair'],*[float(m[k]) for k in ('projected_cm','red_cm','group90_cm')]))
 maxval=max(max(abs(v) for v in r[3:]) for r in series)
 span=math.ceil(maxval/25)*25
 step=25 if span<=150 else math.ceil(span/100)*25
 span=math.ceil(span/step)*step
 h=44+len(series)*29
 xp=lambda z:600+z*420/span
 items=[f'<svg viewBox="0 0 1050 {h}" role="img" aria-label="Projected and observed downhill offsets against local reference variability">']
 for z in range(-span,span+1,step):
  x=xp(z)
  items.append(f'<path d="M{x} 28V{h}" stroke="#d7e4df"/><text x="{x}" y="20" text-anchor="middle">{z}</text>')
 for j,(n,k,p,pred,obs,noise) in enumerate(series):
  y=j*29+47
  title=['Initial','New'][n]+' '+k+' '+['A','B'][p=='repeat']
  items.append(f'<text x="10" y="{y+4}">{title}</text><path d="M{xp(-noise)} {y} H{xp(noise)}" stroke="#cfdee2" stroke-width="9" stroke-linecap="round"/><circle cx="{xp(obs)}" cy="{y}" r="5.8" fill="#126f65"/><path d="M{xp(pred)} {y-10}v20" stroke="#c15f1b" stroke-width="3.6"/>')
 items.append(f'<path d="M600 29V{h}" stroke="#68838b" stroke-width="1.5"/></svg>')
 return ''.join(items)
panels=[read(f)[0] for f in sorted((d/'panel/results').glob('*/*_panel.csv'))]
assert len(panels)==7 and {r['site'] for r in panels}==set(sites)
dates=lambda k,seq:' / '.join((sites[k]['ids']+extra[k]['ids'])[int(i)][:8] for i in seq.split())
tab=''
for x in panels:
 k=x['site']
 for group in ['early','late']:x[group+'_dates']=dates(k,x[group])
 if int(x['panels'])>0:
  tab+=tr([k,x['targets']+' / '+x['references'],x['positive']+' / '+x['pairs'],show(x['predicted'],2,False),show(x['estimated'],2),show(x['drop_low'],2)+' to '+show(x['drop_high'],2),show(x['reference_p90'],2,False)])
write('common_windows.csv',panels)
assert sum(int(r['pairs'])>0 for r in panels)==2
template=(c/'seven_analysis.html').read_text(encoding='utf-8-sig')
style=(c/'seven.html').read_text(encoding='utf-8-sig').split('<style>')[1].split('</style>')[0]
notes=json.loads((c/'summary_notes.json').read_text(encoding='utf-8-sig'))
for name,value in dict(RADAR=radar_table,PANEL=tab,STYLE=style,STATS=stats,INJECT=inj,MODEL=terrain,RESULTS=table,TEXTURE=textrows,DETAIL=detail,CHART=dotplot(),**notes).items():
 template=template.replace('@@'+name+'@@',value)
assert '@@' not in template
(d/'analysis.html').write_text(template,encoding='utf8')

