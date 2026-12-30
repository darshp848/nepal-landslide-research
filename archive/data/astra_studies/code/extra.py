from common import *
from scipy.spatial.distance import pdist
a=Audit(O)
op=read(O,'dispositions');x=op.what_became_of_it.str.extract(r'^tried as (\S+)',expand=False).dropna()
a.check('tried disposition IDs vs frozen order',0,len(set(x)^set((root/O/'frozen/order.txt').read_text().split())))
sp=read(O,'speeds');raw=read(O,'cases')
u=sp[(sp.window=='W10')&~sp.earthquake&(sp.status=='usable')]
a.check('non-LE07 sensors among pre-2013 W10 with sensor recorded',0,sum(sp[(sp.window=='W10')&(sp.failure<'2013')&sp.sensors.notna()].sensors!='LE07'))
a.unknown('Tbilisi reason','no open heights','frozen image list exists, no result, cause unrecorded')
a.check('size class disagreements',0,sum(((raw.volume_m3>=5e6)|(raw.volume_m3.isna()&(raw.area_km2>=.25)))!=raw.size_class.str.startswith('5')))
a.check('speed case flags vs release table on usable rows',0,sum(u.above95.values!=raw.set_index('site').loc[u.site,'w10_above95'].values))
for idx,r in u.iterrows():
    if r.above95:
        a.choice('hit '+r.site,f'speed {r.speed_m_yr}, reported 5/95 {r.range5_m_yr} {r.range95_m_yr}, detection limit {r.smallest_visible_creep_m_yr}', 'pair ranges cannot be verified')
# Distribution-free bracketing of the false-positive probability for interpolation.
for how in [np.floor,np.ceil]:
    n=u.like_n.values
    p=(n-how((n-1)*.95))/(n+1)
    a.choice('null independent continuous exchangeable ranks '+how.__name__,f'expected hits {p.sum():.3f}, P(>=8) {st.poisson_binom.sf(7,p):.6f}','null sensitivity')
a.s=H
for k,lab in [('B','partB'),('T','historytest'),('C','partC'),('K','himalayatest')]:
    sc=read(H,'key/'+lab+'_scenes')
    for i in [1,2]:
        v=read(H,f'readings/{k}_r{i}').set_index('code')
        wrong=sum((v.verdict=='event')!=(v.p2km>=50))
        a.check(f'{k} reader {i} p and verdict contradictions',0,wrong)
        blanks=sc[(sc.n_in_barest==0)&(sc.n_pictures==0)]
        if k=='C':blanks=blanks[blanks.s2_spring.isna()&blanks.s2_autumn.isna()]
        skipped=sum(r.label not in str(v.loc[r.code,'bad_years']).split() for r in blanks.itertuples())
        a.check(f'{k} reader {i} blank years missing from bad_years among {len(blanks)}',0,skipped)
        ev=read(H,f'readings/{k}_events_r{i}')
        a.check(f'{k} reader {i} event rows outside 2km or below .1 km2 or p<30',0,int(((ev.dist_km>2)|(ev.size_km2<.1)|(ev.p<30)).sum()))
        counts=sc.groupby('code').size()
        over=v.bad_years.fillna('').str.split().str.len()>counts.loc[v.index]/2
        a.choice(f'{k} reader {i} none despite >half bad',str(sum(over&v.verdict.eq('none'))))
a.s=L
c=read(L,'frozen/cases_frozen').query("region!='HMA'")
for reg,g in c.groupby('region'):
    for rad in [500,1000,1500,2000]:
        used=[];rep=[]
        for r in g.sort_values(['first','last','id']).itertuples():
            if not(r.known500>=.5 and r.knownpatch>=.8 and r.cen>=0):continue
            if any(np.hypot(r.x-x,r.y-y)<rad for x,y in used):rep.append(r.id)
            else:used.append((r.x,r.y))
        if rad==1000:a.check(reg+' repeat IDs from raw x/y dates vs frozen',0,len(set(rep)^set(g[g.reason.str.startswith('repeat')].id)))
        else:a.choice(f'{reg} thinning radius {rad} m',f'{len(used)} before control-count screen, {len(rep)} repeats','full ranks unavailable')
a.check('ten km block IDs from x y',0,sum(c.block!=(c.region+'_'+(c.x//10000).astype(int).astype(str)+'_'+(c.y//10000).astype(int).astype(str))))
a.check('B split held-out regions',sorted(c.region.unique()),sorted(row[2] for row in json.loads((root/L/'frozen/split.json').read_text())['split']))
a.s=F
f=read(F,'cases_frozen');p=read(F,'paths')
final=pd.read_csv(root/F/'cases.csv').set_index('case_id').loc[f.case_id].reset_index()
changed=[]
for name in f.columns:
    if name=='area_m2' and (f.area_m2-final.area_m2).abs().max()<1e-8:continue
    for code in f.case_id[~(f[name].eq(final[name])|(f[name].isna()&final[name].isna()))]:
        changed.append(code+'.'+name)
a.check('frozen to final columns changed',sorted(['L07.outcome','L07.outcome_wide','L07.reason_left_out','L15.grade','L15.note']),sorted(changed))
ok=f.outcome.isin(['yes','no'])|(f.outcome_wide=='yes')
a.check('path IDs missing or extra',0,len(set(f[ok].case_id)^set(p.case_id)))
a.check('main size floor failures',0,sum(ok&~((f.volume_m3>=500000)|(f.area_m2>=1e5))))
m=f.merge(p).merge(pd.read_csv('flow_calls.tmp'))
a.check('path geometry fall/entry water inconsistencies',[0,0],[sum(abs(m.fall_m-(m.start_z-m.entry_z))>.001),sum(m.water_km2<10)])
a.check('height labels different from date/latitude rule',0,sum(m.dem_from_before!=((m.year>=2016)|((m.date>='2000-03')&(m.lat.abs()<60)))))
a.check('main cases with less than 500m before entry or 5km below',0,sum((m.entry_at_km<.5)|(m.below_km<5)))
a.check('survey directions STE and CHU absent',0,len(set(f[f['list'].isin(['StElias','Chugach'])].case_id)-set(read(F,'survey_slope_directions').case_id)))
a.check('weak, old and corrected long counts',[2,16,15],[sum((final.grade=='C')&(final.outcome=='yes')),sum(f.outcome=='yes'),sum(final.outcome=='yes')])
a.check('prior eligible long/short with pre-event heights',[12,116],[sum(m.dem_from_before&(m.outcome==v)) for v in ['yes','no']])
for name,b in [('all',m),('outsiders',m[~m['list'].isin(['StElias','Chugach','GlacierBay'])])]:
    l=b[b.outcome=='yes'];s=b[b.outcome=='no']
    a.choice('main fit training threshold '+name,'hit '+rate(l.call.sum(),len(l))+' false '+rate(s.call.sum(),len(s)))
s=m[m.outcome=='no'];l=m[m.outcome=='yes']
v=s['rank'].sort_values(ascending=False).iloc[int(len(s)*.4)]
for how in ['>','>=']:
    fn=np.greater if how=='>' else np.greater_equal
    a.choice('pooled cutoff ties '+how+str(v),f'caught {sum(fn(l["rank"],v))}/15 false {sum(fn(s["rank"],v))}/392','no, training false still fails, gain uncertainty retained for fractional comparison')
survey=m[m['list'].isin(['StElias','Chugach','GlacierBay'])]
for radius in [.5,1,2,4]:
    groups=[]
    for q in survey.sort_values('date').itertuples():
        if all(np.hypot((q.lat-y)*111.2,(q.lon-x)*111.2*np.cos(np.radians(y)))>radius for x,y in groups):groups.append((q.lon,q.lat))
    a.choice(f'survey unique places greedy chronological {radius}km',rate(0,len(groups)),'survey upper bound only')
g=c[(c.region=='GLBA')&(c.year<=2016)&(c.area_km2>=.1)]
a.unknown('same Glacier Bay coverage?','24 survey rows before river test',f'{len(g)} landform rows >=0.1 through 2016. Different editions possible, cannot assume complete or add missing outcomes.')
a.check('Repeated place codes in survey',0,int(survey.place.duplicated().sum()))
a.check('published long cases below nominal flow distance',0,sum(l.flow_ran_km<10))
a.choice('Zhong bounds among chosen 34 only',fmt([3/34,15/34]),'scenarios, no population rate')
a.save('extra')
