"""Descriptive follow-up only. No independence assumed between slopes."""
from seven_compare import read,write,d,sites,Path
from statistics import median,mean
from collections import Counter
def ranks(y):
 return [sum(i<j for i in y)+(sum(i==j for i in y)+1)/2 for j in y]
def rho(a,b):
 from statistics import correlation
 return correlation(ranks(a),ranks(b))
def ranktest(rows):
 a=[x for x in rows if x['selected']]
 b=[x for x in rows if not x['selected']]
 return dict(selected=len(a),others=len(b),median_selected=median(r['cm_yr'] for r in a),median_others=median(r['cm_yr'] for r in b),higher=mean((x['cm_yr']>y['cm_yr'])+.5*(x['cm_yr']==y['cm_yr']) for x in a for y in b),rank_correlation=rho([r['texture'] for r in rows],[r['cm_yr'] for r in rows]))
rad={r['unit_id']:r for r in read(Path('data/cloud/truthtest/truthtest_all/moving.csv'))}
patches={r['patch_id']:r for r in read(Path('data/cloud/patches/patches_all/patches.csv'))}
rows=[]
for s in read(d.parent/'screen.csv'):
 if s['comparison']!='early':continue
 k=s['candidate']; p=patches[k];a=rad[p['unit_id']]
 assert a['airtest']=='passes' and p['survives_any_year_left_out']=='yes'
 rows.append(dict(site=k,unit=p['unit_id'],selected=k in sites,quality=s['result'],texture=float(s['loss']),cm_yr=float(a['speed_pairs_72_96d']),short_cm_yr=float(a['speed_pairs_to_24d']) if a['speed_pairs_to_24d'] else '',block=a['block'],frame=p['look_frame'],ground=a['ground'],height=float(p['mean_height_m']),slope=float(p['mean_slope_deg']),radar_pixels=int(p['n_pixels']),year=s['new'][:4],bright=float(s['bright']),ice_free=p['ice_free']))
assert len(rows)==len({r['unit'] for r in rows})==195
write('population.csv',rows)
ok=[r for r in rows if r['quality']=='OK']
assert len(ok)==106 and sum(r['selected'] for r in ok)==7
for label,z in [('passed',ok),('nominally ice free',[r for r in ok if r['ice_free']=='yes']),('rock only',[r for r in ok if r['ground']=='rock or soil slope'])]:
 print(label,ranktest(z))
print('block counts',Counter(r['block'] for r in ok),Counter(r['block'] for r in ok if r['selected']))
print('ground',Counter(r['ground'] for r in ok))
print('skyline',[(r['site'],r['cm_yr'],r['block'],r['year'],r['ground']) for r in ok if r['selected']])
for group in [[r for r in ok if r['selected']],[r for r in ok if not r['selected']],[r for r in rows if r['quality']!='OK']]:
 print('n, median height, slope, pixel, radar',len(group),*(median(r[t] for r in group) for t in ('height','slope','radar_pixels','cm_yr')))
print('omit each block in turn')
out=[]
for block in sorted(set(r['block'] for r in ok)):
 result=ranktest([r for r in ok if r['block']!=block])
 out.append(dict(omitted=block,**result))
write('leave_block.csv',out)
for name in ['higher','rank_correlation','median_selected','median_others']:print(name,min(r[name] for r in out),max(r[name] for r in out))
for field in ['texture','height','slope','radar_pixels','bright']:
 print(field,'vs texture, speed',*[round(rho([r[field] for r in ok],[r[x] for r in ok]),3) for x in ['texture','cm_yr']])
