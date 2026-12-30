from common import *
a=Audit(O); get=lambda t:read(O,t)
data=root/O/'frozen'
meta=pd.DataFrame(json.loads((data/'cases_all.json').read_text())).T
m=meta.loc[meta.excluded==''].copy()
order=(data/'order.txt').read_text().split()
rng=np.random.default_rng(20261224)
a.check('protocol order all 57 shuffled',0,sum(rng.permutation(sorted(m.index))!=order))
a.check('script order differences (shuffle nonseismic then sorted earthquakes)',0,sum(np.array(order)!=list(np.random.default_rng(20261224).permutation(sorted(m.index[m.earthquake==False])))+sorted(m.index[m.earthquake==True])))
eligible=(meta.narrowest_width_m>150)&(meta.mapped_ice_share<.5)&((meta.volume_m3>=1e6)|(meta.volume_m3.isna()&(meta.area_km2>=.05)))&meta.failure_utc.str[:4].between('2005','2026')
a.check('size date width ice screen disagrees with inclusions',0,sum(eligible!=(meta.excluded=='')))
a.check('drawn here, tried incl earthquake',[35,57],[m.outline_source.str.startswith('drawn here').sum(),len(m)])
D=get('speeds');g=get('like_slope_speeds').groupby(['site','window']).speed_m_yr.apply(np.array)
rng=np.random.default_rng(99);dist={}
issues=[];images=0;bad=0
for site in order:
    f=json.loads((data/f'frozen_{site}.json').read_text())
    perm=rng.permutation(len(f['like'])) if D[D.site==site].like_n.notna().any() else []
    for i,j in enumerate(perm):dist[f'{site}_L{j:03d}']=np.linalg.norm(np.array(f['like'][i])-f['centroid'])/1000
    for row in D[D.site==site].itertuples():
        end=int((pd.Timestamp(m.loc[site,'failure_utc'])-pd.Timedelta(days=1)).strftime('%Y%m%d'))-(100000 if row.window=='P2' else 0)
        dates={(k.split('|')[1],int(t['date'])) for k,h in f['windows'].items() if k.startswith(row.window+'|') for z in h for t in z}
        images+=len(dates);bad+=sum(not end-100000<=x<=end for _,x in dates)
        if pd.notna(row.images) and (row.images!=len(dates) or row.like_slopes_chosen!=len(f['like']) or (dates and (row.first_image!=min(x for _,x in dates) or row.last_image!=max(x for _,x in dates)))):issues.append((site,row.window))
a.check(f'out of window among {images} frozen sensor-dates',0,bad)
a.check('image counts/limits or selected control counts disagree',0,len(issues))
D['v']=[g.get((r.site,r.window),np.array([])) for r in D.itertuples()]
D['threshold']=D.v.map(lambda v:np.quantile(v,.95) if len(v) else np.nan)
D['lod']=[max(r.threshold-np.median(r.v),r.stable_ground_abs_p95_m_yr if r.stable_n>=10 else 0) if len(r.v) else np.nan for r in D.itertuples()]
D['n']=D.v.map(len);D['hit']=D.speed_m_yr>D.threshold;D['strict']=D.hit&(D.speed_m_yr>D.lod)
D['ok']=(D.n>=30)&D.speed_m_yr.notna()&(D.lod<=1)
D['nc']=[sum(r.v>r.threshold) for r in D.itertuples()]
for field,calc,tol in [('like_n','n',0),('like_p95_m_yr','threshold',.00101),('smallest_visible_creep_m_yr','lod',.00151),('above95','hit',0),('above95_and_visible','strict',0),('like_above95','nc',0)]:
    q=D[D[field].notna()];b=q[(q[field].astype(float)-q[calc].astype(float)).abs()>tol]
    a.check(f'{field} discrepancies from rounded rows (tolerance {tol})','none',','.join(b.site+' '+b.window) or 'none')
a.check('usable mismatches both periods',0,sum((D.status=='usable')!=D.ok))
W=D[(D.window=='W10')&~D.earthquake].set_index('site');U=W[W.ok];E=D[(D.window=='W10')&D.earthquake&D.ok]
P=D[(D.window=='P2')&~D.earthquake&D.ok].set_index('site');j=U.join(P.hit.rename('early'),how='inner')
a.check('paired n recent earlier both',[19,6,2,0],[len(j),j.hit.sum(),j.early.sum(),(j.hit&j.early).sum()])
a.check('tried unmeasured highLimit noSpeed_noTrack tooFew noResult',[52,13,9,2,1,1],[len(W),sum(~W.ok),sum((W.lod>1)&W.speed_m_yr.notna()),sum(W.status.str.startswith('slope')),sum(W.status.str.startswith('too')),sum(W.status.str.startswith('run'))])
a.check('5 clear speeds in report order',[2.7,1.5,1.3,1.1,.7],U[U.strict].speed_m_yr.sort_values(ascending=False).round(1).values)
for k in ['hit','strict']:
    a.check(k+' IDs',sorted(json.loads((root/O/'tables/summary.json').read_text())['above' if k=='hit' else 'above_strict']),sorted(U.index[U[k]]))
def evaluate(title,b):
    n=len(b);k=int(sum(b))
    if not n:return a.choice(title,'no data','cannot tell')
    v='drop' if k/n<.2 else 'useful' if n>=15 and k/n>=.4 and cp(k,n)[0]>.15 else 'undecided'
    a.choice(title,rate(k,n),('no, ' if v=='undecided' else 'yes, ')+v)
storm=U.index.isin([x+'_2011' for x in ['akatani','akatanieast','ui','kuridaira','nagatono']])
prior=U.motion_known_before.str.contains('^yes|known')
groups=[U.hit,U.strict,None,None]+[b.hit for k in ['kind','size_class','ground'] for _,b in U.groupby(k)]+[U[~storm|(U.index==U[storm].index[0])].hit,U[U.n>=50].hit,U[~U.outline_source.str.startswith('drawn here')].hit,U[prior].hit,U[~prior].hit,E.hit]
scores=get('scores')
for i,b in enumerate(groups):
    r=scores.iloc[i]
    if b is None:
        a.unknown(r.score,fmt(r.iloc[1:6]),'first-run rows absent')
        k,n=(11,48) if i==2 else (7,48)
        a.check('conditional arithmetic '+r.score,list(r.iloc[3:6]),np.round([k/n,*cp(k,n)],4));continue
    k,n=sum(b),len(b);a.check(r.score+' hits n share CP95',list(r.iloc[1:6]),np.round([k,n,k/n,*cp(k,n)],4))
    evaluate(r.score,b)
a.check('5% binomial tail',.00059512312,st.binom.sf(U.hit.sum()-1,len(U),.05))
a.check('matched OR profile95 cases controls',list(get('odds_ratio').iloc[0,1:]),np.round([*odds([(int(r.hit),r.hit+r.nc,r.n+1) for r in U.itertuples()]),len(U),U.n.sum()],3))
a.unknown('pooled OR and 3/9 first run','5.257 [2.553,9.966]','first run missing, scoring also adds .001 to first-run control thresholds')
for i,r in get('watch_list').iterrows():
    b=groups[[0,1,2][i//3]];k,n=(sum(b),len(b)) if b is not None else (11,48)
    p=[k/n,*cp(k,n)][i%3]
    a.check('assume 1/1000 and 5% false '+r.score+' '+r.estimate,list(r.iloc[2:]),np.round([p,49.95+p,1+49.95/p],3))
for p in [.0001,.001,.01]:
    a.choice(f'prevalence {p}',f'watched per catch {1+(1-p)*.05/(p*U.hit.mean()):.2f}')
q=get('repro_two_cases')
a.check('repair comparison unequal saved cells excluding largest-difference rows',0,sum(q.first_run.iloc[:-4]!=q.rerun_with_repair.iloc[:-4]))
a.check('repair literal zero control difference (saved precision may explain)',0,q.rerun_with_repair.iloc[-4:].max())
a.unknown('pre-repair files, outlines, registration, raw stable noise and pair resampling','as described','rasters, pair results and first-run protocol absent')
evaluate('known-motion correction retain South Lhonak',U[~prior|(U.index=='sikkim_2023')].hit)
evaluate('all including earthquakes',pd.concat([U.hit,E.hit]))
evaluate('paired earlier only',j.early);evaluate('paired recent only',j.hit)
for p in [.9,.925,.95,.975,.99]:
    for how in ['linear','higher','lower']:
        evaluate(f'percentile {p} {how}',[r.speed_m_yr>np.quantile(r.v,p,method=how) for r in U.itertuples()])
for ties in [0,.5,1]:
    evaluate(f'empirical >=95% ties weight {ties}',[np.mean((r.v<r.speed_m_yr)+ties*(r.v==r.speed_m_yr))>=.95 for r in U.itertuples()])
for t in [.5,.75,1.25,1.5,2]:evaluate(f'visibility <= {t}',W[(W.n>=30)&W.speed_m_yr.notna()&(W.lod<=t)].hit)
for t in [1,1.3,1.6]:evaluate(f'only original match tolerance <= {t}',U[U.like_tolerance<=t].hit)
for t in [60,70,80]:evaluate(f'min controls {t}',U[U.n>=t].hit)
for title,mask in [('before 2013',U.failure<'2013'),('2013 onward',U.failure>='2013'),('known volume',U.volume_million_m3.notna()),('no mapped ice',m.loc[U.index].mapped_ice_share==0),('no debris',U.ground!='debris'),('omit storm',~storm),('width >300 m',m.loc[U.index].narrowest_width_m>300),('only no previous evidence found',U.motion_known_before=='none found')]:evaluate(title,U[mask].hit)
for t in [0,1]:evaluate(f'bound if all 13 missing = {t}',np.r_[U.hit,np.full(len(W)-len(U),t)])
for t in [True,False]:evaluate(f'omit one {"hit" if t else "miss"}',U.drop(U[U.hit==t].index[0]).hit)
for x in ['LC08','LE07','S2']:
    p=U[x+'_percentile'].dropna();evaluate(x+' reported ranks only >95',p>95)
# Recover distance only in memory from the documented order. Never publish linked control coordinates.
l=get('like_slope_speeds');l=l[l.window=='W10'].copy();l['km']=l.anonymous_id.map(dist)
for low,high in [(0,15),(0,20),(5,25),(10,25)]:
    b=[]
    for s,v in l[l.km.between(low,high)].groupby('site'):
        if s in U.index and len(v)>=30:b.append(U.loc[s,'speed_m_yr']>v.speed_m_yr.quantile(.95))
    evaluate(f'controls {low}-{high} km, keep initial visibility, min 30',b)
a.choice('redraw new terrain or refit image windows','unselected matches and pixels missing','cannot tell')
U[['hit','strict','failure']].to_csv('photo_calls.tmp')
a.save()
