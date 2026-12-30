"""Synthetic regression checks only, never persisted as observations."""
import score
from freeze import read
score.verify()
rows=read('predictions.csv')
def synthetic(k):
 return [dict(track=v['track'],start_utc=v['start_utc'],end_utc=v['end_utc'],mm=v[k],status='ok') for v in rows]
after='2027-10-01'
for model in ['motion_mm','zero_mm','snow_mm','median_mm']:
 obs=synthetic(model)
 _,summary=score.score(obs,after)
 assert all(r[model[:-3]+'_mae']==0 for r in summary)
 if model=='motion_mm':assert all(r['status']=='pattern_supported' for r in summary)
 if model in ('snow_mm','zero_mm'):assert all(r['status']=='pattern_not_supported' for r in summary)
assert all(r['status']=='insufficient' for r in score.score([r for r in obs if r['track']!='098'],after)[1])
assert all(r['status']=='pending' for r in score.score([], '2026-12-30')[1])
for rows,day in [(obs+[obs[0]],after),(obs,'2026-12-30')]:
 try:score.score(rows,day)
 except (AssertionError,ValueError):pass
 else:raise RuntimeError
print('Forecast file, coverage, timing, duplication and model checks passed')

