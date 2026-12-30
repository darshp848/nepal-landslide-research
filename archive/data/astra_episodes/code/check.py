"""Independent joins and count checks for this release. No network."""
import csv,collections,os,math
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1])
def load(path):
 with open(path+'.csv',encoding='utf8',newline='') as f:
  rows=list(csv.DictReader(f))
 assert all(None not in x and None not in x.values() for x in rows)
 return rows
sites=load('slopes');eps=load('episodes')
s={r['slope_id']:r for r in sites}
assert len(s)==len(sites)==122 and len(load('catalogue_audit'))==73
assert sum(r['new_to_catalogue']=='yes' for r in sites)==96
assert len(set(e['episode_id'] for e in eps))==len(eps)==147
sources={r['url'] for r in load('sources')}
for r in sites+eps:
 assert r['source'] in sources and r['locator'] and r['read_status']
 assert all(s[r['slope_id']][k]==r[k] for k in ('name','region','group','entry'))
assert len(load('evidence/weeks'))==1050
assert all(r['source'] in sources for r in load('evidence/weeks'))
assert len(load('evidence/montblanc_screen'))==24*94
assert len(load('evidence/preonzo_screen'))==2260
assert len(load('evidence/veslemannen_alerts'))==16
assert not [r for r in load('region_checks') if r['comparable']=='yes']
for r in load('rates'):
 sel={i:t for i,t in s.items() if (r['cohort']=='all' or t['entry'] in ('programme','survey')) and (r['group']=='pooled' or t['group']==r['group']) and (r['frame']=='register yield' or (t['rate_frame'] and r['frame'] in ('screened',t['rate_frame'])))}
 x=[e for e in eps if e['include']=='yes' and e['category']=='exceptional' and e['slope_id'] in sel]
 years=sum(float(t['rate_years'] or t['span_years']) for t in sel.values())
 assert math.isclose(years,float(r['years']),abs_tol=.00001) and int(r['slopes'])==len(sel)
 assert len(x)==int(r['episodes']) and abs(len(x)/years-float(r['per_year']))<1e-6
 counts=collections.Counter(e['outcome'] for e in x)
 for outcome,field in zip(['fell','part fell','slowed down','still fast','cannot tell'],['fell','part_fell','slowed','still_fast','cannot_tell']):
  assert counts[outcome]==int(r[field])
assert len(Path('episodes.md').read_text().split())<=500
print('Register, joins, evidence dimensions, exposure, counts, rates and summary length checked.')
