from seven_compare import *
import re
C=Path(__file__).parent
metrics=read(d/'comparison.csv'); scenes=read(d/'scenes.csv')
assert len(metrics)==168 and len(scenes)==28
def get(k,pair,band='red',mode='screened'):
 v,=[r for r in metrics if r['site']==k and r['pair']==pair and r['band']==band and r['mode']==mode]
 return v
def fmt(m,c='axis_m',dec=0,scale=100,strict=True):
 if m[c]=='' or (strict and m['quality']!='OK'):return '&mdash;'
 x=float(m[c])*scale
 return f'{x:+.{dec}f}' if c in ('axis_m','plane_axis_m','cross_m','loss') else f'{x:.{dec}f}'
def cm(m,field='axis_m'):return fmt(m,field,1)
def row(cells):return '<tr>'+''.join('<td>'+str(c)+'</td>' for c in cells)+'</tr>'
records={};rows='';options=''
notes=json.loads((C/('same_notes.json' if d.name=='holdout' else 'seven_notes.json')).read_text(encoding='utf-8-sig'))
for k in notes['order']:
 s=sites[k];r=rads(k);a=get(k,'first');b=get(k,'repeat')
 n=sum(m['quality']=='OK' for m in (a,b))
 rows+=row([f'<button data-id="{k}">{k}</button>',f"{r['rate_cm_y']:.2f}",fmt(a,'pred_m',1,100,False),cm(a),cm(b),' / '.join(fmt(m,'p90',0,100,False) for m in (a,b)),['Neither pair','One pair','Both pairs'][n]])
 options+=f'<option>{k}</option>'
 title=f"{k} &middot; {r['lat']} N, {r['lon']} E &middot; {r['height_m']} m &middot; {r['slope_deg']} deg slope &middot; {r['frame'][:4]}"
 detail='<table><tr><th>Pair</th><th>Days</th><th>Clear*</th><th>Target / reference</th><th>Downhill cm</th><th>Affine cm</th><th>NIR cm</th><th>Group P90 cm</th><th>Texture loss</th><th>Checks</th></tr>'
 for pair,label in [('first','First'),('repeat','Repeat'),('base','Within '+a['start'][:4]),('later','Within '+b['end'][:4])]:
  m=get(k,pair);nir=get(k,pair,'nir')
  detail+=row([label,round(float(m['years'])*365.25),fmt(m,'clear',0,1,False)+'%',m['target']+' / '+m['background'],cm(m),cm(m,'plane_axis_m'),cm(nir) if m['quality']=='OK' else '&mdash;',fmt(m,'group90'),fmt(m,'loss',2,1,False),m['quality']])
 detail+='</table><small>*Both dates after screening. The final column lists failed red-band checks or OK. NIR uses the near-infrared band. Group P90 uses clusters the size of the accepted target sample.</small>'
 detail+=f"<p>Radar estimate <b>{r['rate_cm_y']:.2f} cm/yr</b> along the slope, with a resampling interval of {r['lo_cm_y']:.2f} to {r['hi_cm_y']:.2f}. The shorter pairs gave {r['short_cm_y']:.2f} cm/yr. The patch covers {r['pixels']} radar pixels and faces {r['bearing_deg']:.0f}&deg; clockwise from north. The broader unit faces {r['unit_bearing_deg']:.0f}&deg;.</p>"
 detail+='<p class="caption">With the footprint moved 72 m north, east, south and west, respectively, the red-band estimates in cm are '
 detail+=' and '.join(' / '.join(cm(get(k,p,'red',mode)) for mode in ('north','east','south','west'))+' for the '+p+' pair' for p in ('first','repeat'))+'. Missing estimates failed image checks.</p>'
 info=json.loads((d/(k+'_outline.json')).read_text())
 dates=[date(i).strftime('%d %b %Y') for i in s['ids']]
 clear=[round(float(next(m['screened'] for m in scenes if m['scene']==i))) for i in s['ids']]
 records[k]=dict(**info,title=title.replace('&middot;',chr(183)),note=notes[k],detail=detail,dates=dates,clear=clear)
 for i in range(4):
  for suffix in ('.png','_mask.png'):assert (d/(k+'_'+str(i)+suffix)).is_file()
assert set(records)==set(sites)
html=(C/'seven.html').read_text(encoding='utf-8-sig')
for key,val in dict(TABLE=rows,OPTIONS=options,DATA=json.dumps(records),LEDE=notes['lede'],FINDINGS=notes['findings'],METHODS=(C/'seven_methods.html').read_text(encoding='utf-8-sig')).items():html=html.replace('@@'+key+'@@',val)
if d.name=='holdout':
 html=html.replace('2019, 2023, 2024','2020, 2023, 2024').replace('2019','2020').replace('@@PHASE@@','New dates').replace('href="../../index.html"','href="../../../index.html"').replace('href="../index.html"','href="../../index.html"')
 html=html.replace('@@HOME@@','../analysis.html').replace('@@OTHER@@','../index.html').replace('@@OTITLE@@','Initial dates')
else:
 html=html.replace('@@PHASE@@','Initial dates').replace('@@HOME@@','analysis.html').replace('@@OTHER@@','holdout/index.html').replace('@@OTITLE@@','New dates')
assert '@@' not in html
for href in re.findall('href="([^"]+)"',html):
 if not href.startswith("'") and not href.startswith('https://') and href not in ('holdout/index.html','../index.html'):assert (d/href).is_file(),href
(d/'index.html').write_text(html,encoding='utf8')
print('Full report verified',len(records),'sites')

