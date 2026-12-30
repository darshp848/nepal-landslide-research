import pandas as pd,numpy as np,json
from pathlib import Path
p=Path('packet/fillcat')
s=pd.read_csv(p/'states.csv')
j,g,h=[json.loads((p/f'{n}.json').read_text()) for n in ['summary','grid_alignment','posthoc']]
d=pd.read_csv(p/'speed_change.csv')
b=pd.DataFrame(j['blocks'])
a=b[b.run=='all']
u=s[s.old_was_unsearched]; m=u[u.new_state=='moving']; q=u[u.new_state=='no motion above X']
A=u.area_km2.sum()
assert s.unit_id.is_unique and (u.new_state==u.search_state).all()
rows=[]
def row(claim,value,source='states',status='match'):
 rows.append((claim,value,status,source))
def no(claim,reason):row(claim,'',reason,'cannot tell')
row('9073 previously unsearched',f'{len(u)} of {len(s)}, {A:.3f} km²')
row('10 blocks',a.block.nunique(),'summary all run')
for k,(n,f) in zip(['moving','no motion above X','searched, not measurable','not observable','not yet examined'],[(811,12),(4559,53),(3379,32),(314,3),(10,0)]):
 z=u[u.new_state==k]; v=z.area_km2.sum()/A*100
 assert len(z)==j['states_units'][k] and abs(v/100-j['states_ground'][k])<.000051
 row(f'{k} {n} / {f}% ground',f'{len(z)} / {v:.4f}%','states + summary, last category has no grid cell','match' if len(z)==n and round(v)==f else 'differ')
t=(u.new_state=='moving')|(u.X_cm_per_yr<=10); pe=u.people_within_10km_downstream=='yes'
for title,r,base,key in [('62% tested',t,u.index,'ground'),('76% above people',t&pe,pe,'ground_above_people'),('57% trusted contribution',t&u.block_trustworthy,u.index,'ground_trusted_blocks_only')]:
 v=u.area_km2[r].sum()/u.area_km2.loc[base].sum()
 assert abs(j['tested_answer_'+key]-v)<.000051
 row(title,f'{v:.5%}','states and summary, 57 uses all ground as denominator')
row('57% if discarding both blocks entirely',f'{u.area_km2[t&u.block_trustworthy].sum()/u.area_km2[u.block_trustworthy].sum():.4%}','states, literal reduced denominator','differ')
row('2 rejected blocks 15–16%',a[a.flagged_share>.05].set_index('block').flagged_share.to_dict(),'summary all')
row('22% ground ice or snow',u.area_km2[u.reason=='ice or snow'].sum()/A)
row('5 or 10 most X',q.X_cm_per_yr.value_counts().to_dict())
row('about half could miss >20',f'{(q.X_tested_up_to_cm_per_yr<=20).mean():.3%} have ceiling ≤20, {q.X_tested_up_to_cm_per_yr.value_counts().to_dict()}','states, not miss probabilities')
row('400 rock 130 debris 281 uncertain',m.ground.value_counts().to_dict())
row('5 cm/yr median',f'{m.speed_all_cm_per_yr.median()} n={m.speed_all_cm_per_yr.count()}')
for tr in [True,False]:
 z=a[a.flagged_share<=.05] if tr else a
 row('~3% patches '+('trusted' if tr else 'all searched'),np.average(z.flagged_share,weights=z.searched_km2),'summary area weighted, includes old units. Notebook trusted exact .026248','match' if tr else 'differ')
row('thresholds 50% 50% 5x','62,77,9.2 clear thresholds','RULES + summary. Original score specification absent')
for key in ['repeat_main','repeat_all_blocks','repeat_reversed','repeat_unsearched_only']:
 w=j[key]; r=w['flagged_again']/w['flagged_first']
 row({'repeat_main':'431/557 77% CI 72–82 vs 8%, 9x','repeat_all_blocks':'74%, 5x','repeat_reversed':'4/21','repeat_unsearched_only':'subset check'}[key],f"{w['flagged_again']}/{w['flagged_first']}={r:.4%} interval {w['share_ci']} vs {w['matched_share']} ratio {r/w['matched_share']:.3f}",'summary only. Ratios use rounded matched shares')
z=s[s.ice_free&s.block_trustworthy]
no('431/557 from unit rows, interval and controls',f"repeats {z.repeats.value_counts().to_dict()} for trusted ice-free rows. yes records both flags without requiring either X, no needs first flag and second X. Missing X_p1 X_p2, both flags separately, reversed flags, matching attributes and indices. See fc_states.py repeat and notebook export")
row('0.90 rank correlation',d.speed_p1_cm_per_yr.corr(d.speed_p2_cm_per_yr,method='spearman'),'speed_change rounded speeds (different sample from repeat_main)')
row('461, 1 faster 4 slower past 2 sigma',f'{len(d)}, {(d.z>2).sum()}, {(d.z< -2).sum()}','speed_change and summary.change_trusted, trusted ice-free double flags with speed estimates')
row('2.2 cm/yr typical change',2*d.speed_change_sigma.median(),'speed_change')
row('chance 1 to 10 each way',j['change_trusted'],'summary only. Normal expectation 10.5, approximate')
row('1.2% towards, 0 uphill, ~5% tested',f"{h['towards']}, area share {357/(357+6570):.4%}",'posthoc only, summed looks')
w=j['agree'];row('536 two directions, 93 either 22 both 6 expected',f"{w}, independent expectation {w['asc']*w['desc']/w['units']:.4f}",'summary only. both_directions prioritizes dual flags even without two valid X')
row('4.9x and 2.8x rock glaciers',[.11844660194174757/.024009119081077213,.125969510564322/.044933653256819805],'notebook trusted only: rg and D. flagged share output, pixels vs neither glacier class, masks missing')
row('2425 pairs, 4 of 7 frames shifted',f"{sum(v['pairs'] for v in g.values())}, {[k for k,v in g.items() if any(any(x[0]) for x in v['label_groups'].values())]} of {len(g)}",'grid_alignment, amendments')
row('0–0.8 reversed per 100 km² under 1',f'{b.reversed_per100.min()}–{b.reversed_per100.max()} (all-years maximum {a.reversed_per100.max()})','summary across runs, not a bound on false positives')
row('last archive dates 019D / 085A / 012A / 121D','20240710 / 20250110 / 20251207 / 20250218 and 20251215','notebook index output, not exact pairs used')
no('2009–10 outlines, 2021 cover and 2015–25 radar acquisition dates','labels and notes consistent, no underlying scenes in tables')
row('2.6M km² above 3500 m','2598653 km²','notebook output only')
row('8h and 22000h at assumed 5 min each',f'{1341.6365/13.238/12:.2f} h per 1000 km², {1341.6365/13238/12*2598653:.0f} h total','notebook cluster count and area, not 811 units')
row('0.08 core h and ~220',f'{3701/3600/13.238:.4f}, scaled {3701/3600/13238*2598653:.2f}','notebook seconds assuming one core')
row('2.5 minutes and 4.5 days',f'{5877.9/3/60/13.238:.3f} min, {5877.9/3/86400/13238*2598653:.3f} days','notebook reader seconds assuming three concurrent')
no('1.7 GB and 4.3 TB','notebook 13.533 GB disk differs from network bytes. notes 21 GB implies 1.59 GB and 4.12 TB. displayed 1.7 x 2600 implies 4.42 TB')
no('26 Aug 2026 event identity','not evidenced by result tables. No unique footprint or event key')
row('six candidate units not flagged',s[s.unit_id.str[-8:].isin('54552994 55123045 55513018 55663057 55242997 55332934'.split())].search_state.value_counts().to_dict(),'states, notes candidates only')
row('one amendment before results','1 plus a later explanatory addendum','amendments.txt and notebook dates, self-reported ordering')
row('95% repeat intervals','2,000 draws, 2.5th and 97.5th percentiles','fc_states.py and summary, membership and draws unavailable')
row('radar method publication 2020','2020, DOI 10.1016/j.rse.2020.111983','Crossref metadata, separate from the event check')
no('26 August 2026 event date or opening order','cannot be established from unit data')
row('461 versus 431','466 trusted repeat yes, 461 with paired speeds in speed_change, 431 in summary after two X limits','different eligibility rules, not interchangeable')
row('speed completeness',f'{m.speed_all_cm_per_yr.isna().sum()} missing speeds','states, useful qualification to median')
pd.DataFrame(rows,columns=['claim','recount','status','evidence_and_limits']).to_csv('out/recount.csv',index=False)
