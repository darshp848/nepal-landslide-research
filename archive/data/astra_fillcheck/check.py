"""Independent checks of archived outputs. No network. Run in parent of out/."""
from pathlib import Path
import pandas as pd,numpy as np,hashlib,zipfile
o=Path('out')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(o/'frozen.sha256')==(o/'seal.txt').read_text().splitlines()[1].split()[0]
for row in (o/'frozen.sha256').read_text().splitlines():
 h,f=row.split('  ')
 if Path(f).exists():assert h==sha(Path(f)),f
def read(n):return pd.read_csv(o/(n+'.csv'))
p=read('pairs');a=p.query("design=='main'");assert len(a)==385 and a.unit.nunique()==385 and a.partner.nunique()==287
assert a.height_diff.max()<=400 and a.slope_diff.max()<=8 and a.facing_diff.max()<=35 and a.area_factor.max()<=2
assert len(read('unmatched'))+len(a)==395
x=read('overlaps');stats=read('ratios');hits=read('all_hits')
for (k,tag),rows in x.groupby(['inventory','design']):
 cases=rows[rows.role=='case'];ctls=rows[rows.role=='control']
 assert (cases.unit.values==ctls.matched_partner.values).all() and (cases.matched_partner.values==ctls.unit.values).all()
 if tag=='main':
  assert (cases.unit.values==a.unit.values).all()
  assert (rows.hit==rows.unit.isin(hits[hits.inventory==k].unit)).all()
 rec=stats[(stats.inventory==k)&(stats.design==tag)&(stats.radius.isin(['1r','unit']))&(stats.bootstrap=='paired')].iloc[0]
 assert rec.flagged_hits==cases.hit.sum() and rec.quiet_hits_weighted==ctls.hit.sum()
 if not rec.flagged_hits and not rec.quiet_hits_weighted:assert pd.isna(rec.ratio) and pd.isna(rec.low95) and pd.isna(rec.high95)
 if rec.quiet_hits_weighted:assert abs(rec.ratio-cases.hit.mean()/ctls.hit.mean())<1e-6
 if k.startswith('internal'):
  # Distinct implementation, sample actual cell indices using a second seed.
  cell=p[p.design==tag].cell.values
  tot=pd.DataFrame(dict(x=cases.hit.to_numpy(),y=ctls.hit.to_numpy(),c=cell)).groupby('c').sum().values
  draw=tot[np.random.default_rng(42).integers(0,len(tot),(20000,len(tot)))].sum(1)
  lo,hi=np.percentile(draw[:,0]/draw[:,1],[2.5,97.5])
  assert max(abs(lo-rec.low95),abs(hi-rec.high95))<.08
rev=read('reverse');assert (rev.on_ground==0).all() and rev.flagged_share.isna().all()
assert (rev.closest_m>3756).all() and len(rev)==24
z=read('review');assert len(z)==49 and z.both_half.sum()==7 and z.first_review.sum()==4
assert (z.line_of_sight=='away from the satellite').all()
assert len(read('terrain'))==11401
assert len((o/'fillcheck.md').read_text().split())<=700
print('Frozen files present on disk verified. Pair links, hits, controls, ratios, independent interval simulation, reverse coverage and review filters passed.')
