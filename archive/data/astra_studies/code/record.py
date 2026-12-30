"""Manual comparisons from the supplied notes, protocols, source inspection and manifests."""
from common import *
a=Audit('packet')
def note(study,statement,reported,finding,status='cannot be told'):
    a.r.append([study,statement,reported,finding,status])
yes='matches';no='differs'
note('packet','Actual order of first measurements, all 24 Dec 2026','rules frozen before measuring','Manifest times are assertions. 240 ZIP entries share 09:35:20 local metadata and three landform control exports show 09:35:48. Claims use 07:36 and 09:08 to 09:17 without UTC offsets. Neither time system independently dates execution. No immutable timestamps, earlier copies or launch logs.')
note('packet','Claim 74','12 faults and six patches','Unrelated build review and prototypes absent. No code or evidence for this claim.')
note(O,'Chronology per frozen.txt','rules and cases 11:33:59 UTC, images, controls and scoring 12:06:01 UTC','Both stages consistent for supplied bytes. Zero motion files asserted at stage 2. Stage 3 undated, results only. Missing original protocol, tracker and run logs prevent proof of continuity or order.')
note(O,'Departures from first run, protocol2 and README','same main score','New cases, rolling P2, no P1, corrected southern grid, per-site caches and expanded avoidance polygons disclosed. Two repair checks cannot establish universal equivalence. Post-score release cases and figures are outside stages 1 and 2.')
note(O,'Selection and order, make_cases, new_cases and pool','narrowest width and random order','Uses short side of bounding rectangle and rounded size/ice. Only nonseismic rows shuffled, then sorted seismic cases. Multiple workers, order list rewritten on each launch. Frozen order matches this implementation.',no)
note(O,'W10 and P2 imagery, new_cases','separate decades','Both date windows specified with shared endpoint. No inference of independence. Missing imagery and unchosen controls prevent changing sensors or seasons from scratch.')
note(O,'Case labels and evidence, cases.csv','motion known before','South Lhonak tagged yes though papers found later. Butangbunasi growth read from images. Prior indicator also picks up instability and old-slide wording. Labels retained, alternatives shown.',no)
note(O,'Rounded speed reconstruction','exact equality','Two control exceedance counts off by one in a P2 and an unusable W10, no main case switch. Reported repair maxima .0005 are compatible with rounding. Profile cutoff 3.841 versus full precision shifts upper OR by .001.')
note(O,'Watch list corrected claim 71','about 245 (138 to 538)','Conditional on one actual fall per 1000 and exactly 5% false alarms. Bounds invert sensitivity limits. This is scenario arithmetic.',yes)
note(H,'A chronology, frozen.txt and README','11:11:40 UTC rules and key, 11:16:44 answers','Hashes consistent with account. Plain keys elsewhere on same machine, no access logs. Two readers skipped some teaching sheets. Teams shared pictures. Reader independence cannot be verified.')
note(H,'B/C chronology, frozen.txt','11:53:31 UTC rules, cases, power and keys','12:11:57 amendment after missed teaching example replaced layout, haze filter and rule texts and added T. Earlier sheets reportedly discarded unseen. 12:34:44 repair skips bad pictures. Latest files match. Original and amended scripts and original rule versions cannot all be compared. C reportedly used the missing intermediate script.')
note(H,'Scoring chronology','12:55:24 T/B/C answers, 12:56:17 K added, 13:07:34 K answers','B was scored before K was added. C code hashed after readings, although C criteria in amended rules. B control and case keys unchanged. No per-session access records or scene manifests fixed by the listed hashes.')
note(H,'Implementation details, b2_sheets and scoring_B','all usable pictures and change from previous year','At most two pictures per month at >=35% clear for composite. Carries earlier pixels across gaps. Count can include skipped files. Program accepts composite coverage as well as a single picture. Landsat Level 1 omitted.',no)
note(H,'A date gaps and extra tests','image gaps, detections in correct year','a3_score uses inventory brackets. T tests right year without requiring joint hit. K permits first sighting a year late. 2026 forced into last column by start cap. Neither extra test guards the main verdict.',no)
note(H,'B design limitations, b1_draw and README','one per slope, matched and blind','Hand-listed cases, month-start dates and 365-day cut. Some footprints assumed. Two points at lake or debris cone. Four overlapping circles, no joint positives among affected slopes. Volume range uses upper end. Full eligible pool missing.')
note(H,'B power statement','reliably show about OR 4','No single minimum. Assumed control prevalence 10% gives 75% at four, below planned 80%. Observed 4/96 is below every planned prevalence. New scenarios in choices.csv.',no)
note(H,'Claim 73 qualified','no earlier collapse seen at 2026 points','No qualifying event in C. One control listing p=42, below threshold. Chamar B has two p=30 listings. Different 2015 slope explicitly excluded from this wording. The images and external history cannot be checked.',yes)
note(L,'Chronology, notes 1-2 and rules','no list scores before 14:44:08 UTC','Dry run printed real B lists 1 and 3. Case and gap info and center slopes known. Matching retuned after 1.2 degree imbalance. Copernicus exception for 2026 added after dry run. No supplied evidence dates first excess-score measurement.',no)
note(L,'Original control pools and extra code','frozen sets','Only CSV replacements for three hashed parquet files. Canadian tile fetch added later according to notes. Check and figure code outside freeze. Missing ground, height files and measurement parquet tables.')
note(L,'Eligibility sequence, l2_freeze and l2b','date, gaps, repeats, shaking, controls','Code consumes a site before quake and control screens and assigns too-few before shaking. No Alaska conflict affects counts. 2026 held out with repeat bypass and Jan 1–2 shaking window instead of full year.',no)
note(L,'Measurement, lib.primary and l3_measure','patch area and 20 nearest walls','Denominator counts finite patch cells. Cut uses valid values among 20 with minimum five. Ice at foot uses whole-glacier rates. Frozen area field also used where the linked survey treats area as total. No source-only reconstruction.',no)
note(L,'Height gaps and other checks','pre-event heights','Fill provenance and source gaps unverified. Exploratory before/after uses 50% joint patch coverage. Ice masking zeroes ice excess after computing the surface. Slope-only, other angles, simulated scaling and decoy rank comparison do not change primary rules.')
note(L,'Test B weighting, l4_tests','regional gain interval','Prediction uses fixed .1 km2. Old list lacks permafrost and thinning. Ties at cutoff included. Gain draws score model 2 on up to 6000 weighted centers but reuse full-ground list 1. Refit and full interval unavailable.')
note(L,'Claim 76 denominator','25/83 vs 3/83','Consistent with regional table sums only. Different region counts and held-out ground targets do not imply a single threshold on all land.',yes)
note(F,'Chronology, protocol and frozen.txt','14:32:14 UTC before heights','Lists known when drafting. Addendum knew 16 long outcomes. Only combined protocol and completed cases hashed, no separate evidence of pre-label timing. Directions saved after freeze. Path code repaired after height trials L01/L05. Scoring code hashed with results.')
note(F,'Corrections, A1 vs 04_score','exclude weak L07/L09 as sensitivity','After results L07 removed for list eligibility and L15 downgraded B to C. Weak pair changed to L09/L15. L09 source replacement mentioned but code changes note only. L11 also exactly 10 km, better grade. Frozen and revised counts shown separately.',no)
note(F,'Scoring marks, A6-A10','gate and modeling specified','Gate specified. Study protocol lacks final 85% and gain/drop decision text. Original task unavailable. Used 04_score criteria. Reported weak-case fit below gate is diagnostic only. Feature scoring weights classes equally, falls back to size, and fills one missing slope from pooled data before splitting.')
note(F,'Measurement and inclusion, 01_cases and 03_paths','river, entry and full lengths','First drainage cell may be icy. Short reaches truncate angle or gradient windows. Missing slope in STE188. Survey date substitutes used for season. Duplicates use year, distance under 4 km and area comparison. Generic survey place IDs are event-specific. Inventory completeness and whether water ran farther are unknown.')
note(F,'Case evidence','lists as specified','Kharismalatri missing and Schneider replaced by Christen. L04, L13 and L16 disputed. Estimated volumes use different formulas for source and total areas. Some short labels rest only on debris. Flow onset, 2026 outcomes and hazard-model assumptions not independently verifiable.')
note(F,'Corrected claim 77','equal 40% false vs training threshold','13 vs 11 is an interpolated pooled comparison. 63% training false overall, 87% on outside rows with same fit, 62% outside with refitting. Place bootstrap treats held-out scores as fixed. Width was explored afterwards.',yes)
note(F,'Corrected claim 78','0/339 at most 1.1%','Exact upper bound conditional on mapped outcomes and independent draws. One doubtful survey event omitted. No conversion rate for Nepal follows.',yes)

a.s=F
q=pd.read_csv('flow_calls.tmp').merge(read(F,'cases_frozen'))
# verify case count comparison against independently validated ranks
e=read(F,'scores_unseen_region').set_index('case_id').loc[q.case_id];z=q.outcome.eq('yes').values
def pooled(v):
    b=np.sort(v[~z])[::-1];i=int(.4*len(b));cut=b[i]
    return sum(v[z]>cut)+sum(v[z]==cut)*(.4*len(b)-sum(b>cut))/sum(b==cut)
a.check('claim 77 equal false long hits model, size+fall, long n, operating false n, total short',[13,11,15,247,392],[pooled(q['rank'].values),pooled(e.rank_base1.values),sum(z),sum(q.call[~z]),sum(~z)])
for name,group in q.groupby('region'):
    # Report how the pooled fractional budget is distributed geographically
    cutoff=np.sort(q.loc[~z,'rank'])[::-1][156]
    false=q.loc[~z,'rank']
    fraction=(.4*len(false)-sum(false>cutoff))/sum(false==cutoff)
    positive=(group['rank']>cutoff).astype(float)+fraction*(group['rank']==cutoff)
    h=group.outcome=='yes'
    a.choice('equal pooled threshold, '+name,f'caught {positive[h].sum():.4f}/{sum(h)}, false {positive[~h].sum():.4f}/{sum(~h)}')
a.s=O
a.check('corrected claim 71 flagged per catch, lower, upper rounded',[245,138,538],np.round(1+49.95/np.array([8/39,*cp(8,39)[::-1]])))
a.s=H
case=read(H,'partB_cases').merge(pd.read_csv('history_calls.tmp'))
a.check('B years, cases, 2026 cases, Nepal',[2000,2026,33,2,5],[int(case.date.min()[:4]),int(case.date.max()[:4]),len(case),sum(case.date.str.startswith('2026')),case.nepal.sum()])
a.s=L
a.check('Test A primary disposition from supplied ranks','drop','drop' if (read(L,'testA_decoys').E40_below>=.95).mean()<=.08 and read(L,'testA_summary').iloc[0].hi<.25 else 'other')

# Explicit study verdict checks and link to manual interpretation
a.s=O
u=pd.read_csv('photo_calls.tmp');h=u.hit.sum()
a.check('main verdict','undecided','drop' if h/len(u)<.2 else 'useful' if len(u)>=15 and h/len(u)>=.4 and cp(h,len(u))[0]>.15 else 'undecided')
a.s=H
h=read(H,'key/partB_key').merge(read(H,'readings/B_r1')).merge(read(H,'readings/B_r2'),on='code',suffixes=('_1','_2'))
v=h[(h.verdict_1!='cannot')&(h.verdict_2!='cannot')].copy()
assert len(v)==129 and (h.verdict_1.eq('cannot')==h.verdict_2.eq('cannot')).all()
v['flag']=((v.p2km_1+v.p2km_2)>=100).astype(int)
o,lo,hi=odds([(g.loc[g.role.eq('case'),'flag'].iloc[0],g.flag.sum(),len(g)) for _,g in v.groupby('set')])
a.check('main verdict','undecided','helps' if o>=2 and lo>1 else 'does not help' if o<1.3 and hi<2.5 else 'undecided')

# Confirm that the separate 2026 and pre-existing site histories are not
# silently turned into negatives or treated as additional independent trials.
a.s=H
k=read(H,'key/partB_key')
ch=k.loc[(k.name=='Chamar')&(k.role=='case'),'code'].iloc[0]
ev=read(H,'readings/B_events_r2')
a.check('B Chamar reader 2 listed first-with years below threshold',[2016,2025],sorted(ev.loc[(ev.code==ch)&(ev.p<50),'first_with'].str[1:].astype(int)+1987))
a.s=L
a.check('Asia first-set n and exposure excluding quake and 2026',[17,1],[len(read(L,'asia').query('year<2026 and id!="ZH02_1"')),int((read(L,'asia').query('year<2026 and id!="ZH02_1"').below_1>=.95).sum())])
a.s=F
a.check('survey by region numerators and denominators STE GLBA CHU',[0,218,0,23,0,98],[v for name in ('StElias','GlacierBay','Chugach') for v in (sum((q['list']==name)&(q.outcome=='yes')),sum(q['list']==name))])
a.save('record')
