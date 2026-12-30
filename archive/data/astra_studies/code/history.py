from common import *
from scipy.spatial.distance import pdist,squareform
a=Audit(H);get=lambda f:read(H,f)
cs=get('partB_cases').set_index('set')
large=(cs.source_area_km2>=.25)|(cs.volume_1e6m3.str.split('~').str[-1].astype(float)>=10)
a.check('large flags disagree',0,sum(cs.large!=large))
def load(k):
    name=dict(A='partA',B='partB',C='partC',T='historytest',K='himalayatest')[k]
    z=get('key/'+name+'_key').set_index('code')
    for i in '12':z=z.join(get('readings/'+k+'_r'+i).set_index('code').add_suffix(i),validate='1:1')
    assert z[['verdict1','verdict2']].notna().all().all()
    same=z.verdict1.eq(z.verdict2);pe=sum((z.verdict1==v).mean()*(z.verdict2==v).mean() for v in ['event','none','cannot'])
    a.choice(k+' agreement',f'{same.sum()}/{len(z)}, kappa {(same.mean()-pe)/(1-pe) if pe<1 else np.nan:.4f}')
    return z
def call(z,field='p2km',bar=50,single=70):
    p=z[[field+'1',field+'2']].copy()
    for i in '12':p.loc[z['verdict'+i]=='cannot',field+i]=np.nan
    n=p.count(axis=1);h=p.mean(axis=1)
    return pd.Series(np.select([(n==2)&(h>=bar),(n==2),(n==1)&(h>=single)],['event','none','event'],'cannot'),index=z.index)
def compare(table,rows):
    ref=get(table+'_score');assert len(rows)==len(ref)
    for r,(k,n) in zip(ref.itertuples(),rows):
        interval=st.binomtest(int(k),int(n)).proportion_ci(method='wilson')
        x=[k,n,k/n,*interval]
        a.check(table+' '+r.measure+' | count n share Wilson95',list(r[2:7]),x,np.allclose(r[2:7],x,atol=.000501))
A=load('A');e=A.kind=='event';big=e&(A.area_km2>=.5);joint=call(A,'p')
def marks(u):
    hit=u=='event';q=u!='cannot'
    return [(hit[e].sum(),sum(e)),(hit[big].sum(),sum(big)),(hit[~e].sum(),sum(~e&q)),(hit[~e].sum(),sum(~e)),(sum(e&~q),sum(e)),(sum(~e&~q),sum(~e)),(hit[e].sum(),sum(e&q))]
rows=[]
for t in [joint,A.verdict1,A.verdict2]:rows.extend(marks(t))
gap=(pd.to_datetime(A['last'])-pd.to_datetime(A['first'])).dt.days
for b in [A.area_km2<.25,A.area_km2.between(.25,.5,inclusive='left'),big,gap<=60,gap>60]:
    rows.append((sum(e&b&joint.eq('event')),sum(e&b)))
rows.append((sum(A.verdict1==A.verdict2),len(A)));compare('partA',rows)
sc=get('key/partA_scenes').set_index('code').loc[A.index]
def when(c):return pd.to_datetime(sc[c].str.extract('_(\\d{8})_',expand=False))
actual=(when('A1')-when('B1')).dt.days
a.check('A gaps >60 from actual B1/A1 vs listed brackets',sum(e&(gap>60)),sum(e&(actual>60)))
for side in [actual<=60,actual>60]:
    a.choice('A actual image gaps '+('<=60' if side.equals(actual<=60) else '>60'),rate(sum(e&side&joint.eq('event')),sum(e&side)))
a.choice('A distance km among found, mean available reader distance per event',fmt(A.loc[e&joint.eq('event'),['dist_km1','dist_km2']].mean(1).quantile([0,.5,1])))
for b in [30,40,50,50.01,60,70,80]:
    vals=[k/n for k,n in marks(call(A,'p',b))[:3]]
    p,l,f=vals;v='pass' if p>=.6 and l>=.7 and f<=.1 else 'fail' if p<.45 or f>.2 else 'exploratory'
    a.choice('A joint cutoff '+str(b),'overall large false '+fmt(vals),('no, ' if v=='pass' else 'yes, ')+v+' (A only)')
for k,label in [('T','historytest'),('K','himalayatest')]:
    z=load(k);c=z.kind.eq('event') if k=='T' else z.role.eq('case');q=call(z);hit=q=='event'
    ev=pd.concat([get(f'readings/{k}_events_r{i}') for i in [1,2]]).join(z[['event_year','start']],on='code')
    n=ev.event_year-ev.start.str[:4].astype(int)+1
    b=(ev.p>=50)&(ev.last_without.str[1:].astype(int)<=n)
    diff=ev.first_with.str[1:].astype(int)-n
    yes=hit&c&z.index.isin(ev.code[b&(diff>=0)&((diff<=1)|(k=='T'))])
    exact=hit&c&z.index.isin(ev.code[b&(diff==0)])
    rows=[(sum(hit&c),sum(c)),(sum(yes),sum(c))]
    if k=='T':
        a.check('T right bracket regardless of joint call',10,sum(c&z.index.isin(ev.code[b&(diff>=0)])))
    if k=='K':
        for m in (large,cs.nepal):
            sel=c&z.set.map(m);rows.append((sum(yes&sel),sum(sel)))
        a.check('literal first_with in the right year (at least one reader p>=50)',15,sum(exact))
        a.check('event outside stated columns 2 to 5',0,sum(c&~(z.event_year-z.start.str[:4].astype(int)+1).between(2,5)))
        z[c].assign(seen=hit[c])[['set','seen']].to_csv('sight.tmp')
    rows.extend([(sum(hit&~c),sum(~c&(q!='cannot'))),(sum(z.verdict1==z.verdict2),len(z)) if k=='T' else (sum(c&(q=='cannot')),sum(c))])
    compare(label,rows)
B=load('B').join(get('key/partB_debris').set_index('code'));bcase=B.role=='case'
B['joint']=call(B);B['near']=call(B,'p500m')
tab=get('partB_slopes').set_index('code').loc[B.index]
a.check('B joint differences 2km 500m',[0,0],[sum(B.joint!=tab.j2),sum(B.near!=tab.j5)])
for col in ['date','cut']:cs[col]=pd.to_datetime(cs[col])
a.check('B date cut != 365 days',0,sum((cs.date-cs.cut).dt.days!=365))
scene=get('key/partB_scenes')
a.check('B chosen single image dates beyond cut',0,sum((pd.to_datetime(scene['date_'+str(i)])>pd.to_datetime(scene.code.map(B.cut))).sum() for i in range(4)))
a.check('B readable years by single clear picture vs program (allows composites)',int(scene.readable.sum()),sum(scene.clear>=.6))
for role,b in B.groupby('role'):
    s=scene[scene.code.isin(b.index)]
    a.choice(role+' coverage','years, program, single, reader1/2 bad '+fmt([len(s),s.readable.sum(),(s.clear>=.6).sum(),*[b['bad_years'+i].fillna('').str.split().str.len().sum() for i in '12']]))
def result(q,keep=None):
    v=B[['set','role']].assign(h=q).dropna().query("h!='cannot'")
    if keep is not None:v=v.loc[v.index.intersection(B.index[keep])]
    g=v.assign(pos=v.h.eq('event').astype(int)).groupby('set').pos.agg(['sum','size'])
    h=v[v.role=='case'].set_index('set').h.eq('event').astype(int)
    g=g[(g['size']>=2)&g.index.isin(h.index)];h=h.loc[g.index]
    n=len(g);m=g['size'].sum()-n;k=h.sum();f=g['sum'].sum()-k
    info=sum((g['sum']>0)&(g['sum']<g['size']))
    return [n,k,n,f,m,k/n if n else np.nan,f/m if m else np.nan,*(odds(list(zip(h,g['sum'],g['size']))) if info else [np.nan]*3),info]
def run(label,q,keep=None):
    x=result(q,keep);o,l,u=x[7:10]
    v='helps' if o>=2 and l>1 else 'does not help' if o<1.3 and u<2.5 else 'undecided'
    a.choice(label,f'{x[1]}/{x[2]} vs {x[3]}/{x[4]}, OR 95% {fmt(x[7:10])}, {x[10]} informative',('no, ' if v=='undecided' else 'yes, ')+v)
    return x
noice=~B.set.isin(B.loc[bcase&(B.debris_share>.1),'set'])
for r,(q,b) in zip(get('partB_result').itertuples(index=False),[(B.joint,None),(B.near,None),(B.joint,B.set.map(large)),(B.joint,noice),(B.joint,B.set.map(cs.nepal)),(B.verdict1,None),(B.verdict2,None),(B.joint.replace('cannot','event'),None),(B.joint.replace('cannot','none'),None)]):
    x=run(r[0],q,b);ref=list(r[1:])
    a.check(r[0]+' sets k n controls+ controls rates OR profile95 informative',ref,x,np.allclose(ref,x,atol=.006,rtol=.0051,equal_nan=True))
for bar in [25,30,40,45,50.01,55,60,65,70,75]:
    run(f'joint cutoff {bar}',call(B,bar=bar))
for t in [50,60,80,90]:run('single cutoff '+str(t),call(B,single=t))
for op in ['min','max']:
    p=B[['p2km1','p2km2']].agg(op,axis=1)
    run(op+' reader p>=50',pd.Series(np.where(p>=50,'event','none'),index=B.index).mask(p.isna(),'cannot'))
for lo,hi in [(5,15),(5,20),(5,30),(10,40),(15,40),(20,40)]:run(f'control km {lo} to {hi}',B.joint,bcase|B.km_from_case.between(lo,hi))
for k in [1,2]:run(f'{k} closest matches on mismatch score',B.joint,bcase|(B[~bcase].groupby('set').mismatch.rank(method='first').reindex(B.index)<=k))
for col,lim in [('rock',0),('slope',4),('elev',250),('ice',.1),('scenes',50)]:
    base=B.set.map(B[bcase].set_index('set')[col])
    good=(B[col]==base) if col=='rock' else abs(B[col]-base)<=lim
    run(f'{col} difference <= {lim} ({sum(good&~bcase)}/99)',B.joint,bcase|good)
for label,mask in [('pre-2026',cs.date.dt.year<2026),('exclude two off-source points',~cs.index.isin([29,30])),('source >=.1 km2 known',cs.source_area_km2>=.1),('at least 20 calendar years',cs.cut.dt.year>=2007),('remove recent decade of failures',cs.date.dt.year<2017),('exclude Nepal',~cs.nepal),('low end volume for large',(cs.source_area_km2>=.25)|(cs.volume_1e6m3.str.split('~').str[0].astype(float)>=10))]:
    run(label,B.joint,B.set.isin(cs.index[mask]))
run('complete sets only',B.joint,~B.set.isin(B[B.joint=='cannot'].set))
xyz=np.radians(B[['lat','lon']].values);lt,ln=xyz.T
dist=squareform(pdist(np.c_[np.cos(lt)*np.cos(ln),np.cos(lt)*np.sin(ln),np.sin(lt)]))*6371
i,j=np.where(np.triu(dist<4,1));overlap=np.unique(np.r_[i,j])
a.check('overlaps <4km pairs and positive slopes',[4,0],[len(i),sum(B.iloc[overlap].joint=='event')])
run('remove overlapping sets',B.joint,~B.set.isin(B.iloc[overlap].set))
# Geographic groupings inferred, no explicit key in supplied table
for region,ids in {'Himalaya':[0,1,2,3,4,27,29,30,31,32],'Hengduan':[5,7,8,9,10,11,22],'Karakoram':range(13,18),'SE Tibet':[6,23,24,25,26],'Pamir':range(18,22),'inner Tibet':[12],'Tien Shan':[28]}.items():
    run('approximate '+region+' alone',B.joint,B.set.isin(ids));run('omit approximate '+region,B.joint,~B.set.isin(ids))
a.unknown('named region assignments','10/7/5/5/4/1/1','no region key, plausible grouping in choices only')
# Alternative event list proxy: max qualifying p per reader over a restricted span
for rad,yrs in [(1,50),(1.5,50),(2,10),(2,15),(2,20),(2,50)]:
    z=B.copy()
    for i in '12':
        ev=get('readings/B_events_r'+i);yr=ev.first_with.str[1:].astype(int)+1987
        ok=(ev.dist_km<=rad)&(ev.code.map(pd.to_datetime(B.cut).dt.year)-yr<yrs)
        z['p2km'+i]=ev[ok].groupby('code').p.max().reindex(B.index).fillna(0)
    run(f'listed-event max p proxy {rad} km last {yrs} years',call(z))
B[bcase][['set','joint']].to_csv('history_calls.tmp')
C=load('C');sc=get('key/partC_scenes')
for r in C.itertuples():
    missing=set((str(r.bad_years1)+' '+str(r.bad_years2)).split());yrs=sc.loc[(sc.code==r.Index)&sc.label.isin(missing),'year'].tolist()
    if r.role=='case':a.check('C '+r.name+' missing',[1991,1995,1999,2002] if r.Index=='C353' else [1989,1991,1995],yrs)
    else:a.check('C '+r.Index+' missing years','3 to 6',yrs,3<=len(yrs)<=6)
a.check('C codes years event calls 2km 500m and listings >=50',[8,304,0,0,0],[len(C),len(sc),sum(call(C)=='event'),sum(call(C,'p500m')=='event'),sum(sum(get('readings/C_events_r'+i).p>=50) for i in '12')])
a.unknown('blindness, missed historical events, matching pool and footprint sizes','as described','no access logs, images or original inventories')
a.save()
