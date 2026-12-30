from common import *
from itertools import combinations
a=Audit('overlap')
P=read(O,'cases').rename(columns={'centre_lat':'lat','centre_lon':'lon','failure_utc':'date','site':'id'}).merge(pd.read_csv('photo_calls.tmp'),left_on='id',right_on='site')
S=read(H,'partB_cases').merge(pd.read_csv('history_calls.tmp')).assign(id=lambda x:x.code,hit=lambda x:x.joint=='event')
LA=read(L,'frozen/cases_frozen').merge(read(L,'testA_cases').query('set==1')[['id','E40_below']]).assign(hit=lambda x:x.E40_below>=.95,date=lambda x:x['last'])
LZ=read(L,'frozen/asia_frozen').merge(read(L,'asia')[['id','below_1']]).query("reason!='earthquake, reported apart'").assign(hit=lambda x:x.below_1>=.95,date=lambda x:x.year.astype(str)+'-01-01')
G=pd.concat([LA,LZ],ignore_index=True)
R=read(F,'cases_frozen').merge(pd.read_csv('flow_calls.tmp')).assign(id=lambda x:x.case_id,hit=lambda x:x.call)
def pairs(u,v,radius=3):
    xy=lambda x:np.radians(x[['lat','lon']].values).T
    y,x=xy(u);Y,X=xy(v)
    km=2*6371*np.arcsin(np.sqrt(np.sin((y[:,None]-Y)/2)**2+np.cos(y[:,None])*np.cos(Y)*np.sin((x[:,None]-X)/2)**2))
    q=[]
    for i,j in zip(*np.where(km<=radius)):
        b=u.iloc[i];c=v.iloc[j]
        if b.date[:4]!=c.date[:4] and not any(pd.notna(z.get('first')) and z['first']<=w.date<=z['last'] for z,w in [(b,c),(c,b)]):continue
        q.append([b.id,c.id,km[i,j],b.date,c.date,int(b.hit),int(c.hit),c.get('outcome',''),b.get('first','')])
    return pd.DataFrame(q,columns='one two km oneDate twoDate h1 h2 outcome start'.split())
groups={'photo':P,'history':S,'land':G,'flow':R}
def select(q,rad,strict=False):
    # Landform Asia has years only. Retain month-dated inventory rows
    # in the same month and allow a one-day boundary difference elsewhere.
    eligible=[]
    for r in q.itertuples():
        dt=abs((pd.Timestamp(r.oneDate)-pd.Timestamp(r.twoDate)).days)
        if r.one.startswith(('STE','GLB','CHU')):ok=r.start<=r.twoDate<=r.oneDate
        elif r.one.startswith('ZH') or r.two.startswith(('ZH','CHAMAR','LANGTANG')):ok=r.oneDate[:4]==r.twoDate[:4]
        elif r.two.startswith(('STE','GLB','CHU')):ok=dt<=1
        elif r.one.startswith('H') or r.two.startswith('H'):ok=r.oneDate[:7]==r.twoDate[:7]
        else:ok=dt<=1
        eligible.append(ok)
    v=q.loc[eligible].query('km<=@rad').sort_values('km')
    v=v.drop_duplicates('one').drop_duplicates('two')
    if strict:v=v[~v.one.str.endswith('_2026')&~v.two.str.endswith('_2026')&~v.one.isin(['H1436','H6390'])]
    return v
def test(label,x,y):
    n=len(x);m=sum(x==0);k=sum(y);h=sum((x==0)&(y==1));both=k-h
    if not n:return a.choice(label,'no common cases','cannot tell')
    chance=st.hypergeom(n,k,m)
    vals=chance.ppf([.025,.975])
    a.choice(label,f'N={n} both={both}, A only={n-m-both}, B only={h}, neither={m-h}. B among A misses (exact95) {rate(h,m)}. Expected {m*k/n:.4f}, null95 count {fmt(vals)}, P(>=) {chance.sf(h-1):.5g}','exploratory, different outcomes' if 'flow' in label else 'exploratory, too few')
for (s,u),(t,v) in combinations(groups.items(),2):
    cand=pairs(u,v,5)
    for rad,strict in [(2,True),(1,True),(3,True),(2,False)]:
        q=select(cand,rad,strict);label=f'{s} to {t} {rad}km '+('exclude 2026' if strict else 'allow 2026')
        if strict and rad==2:
            for row in q.itertuples():
                a.choice(f'{s} {row.one} x {t} {row.two}',f'{row.km:.3f} km, {row.oneDate if not row.one.startswith("ZH") else row.oneDate[:4]} / {row.twoDate if not row.two.startswith("ZH") else row.twoDate[:4]}, flags {row.h1} {row.h2}'+(f', long={row.outcome}' if t=='flow' else ''),'matched event')
        if t=='flow':
            if strict and rad==2:
                test(label+' correct outcome incl shorts',q.h1,(q.h2==q.outcome.eq('yes')).astype(int))
            q=q[q.outcome=='yes']
            label+=' long only'
        test(label,q.h1,q.h2)
        if strict and rad==2:test(label+' reversed',q.h2,q.h1)
    if t!='flow':
        q=select(cand,2,True)
        if t=='land':
            main=q[q.two.str.startswith(('STE','GLB','CHU'))];test(s+' to land Alaska primary only',main.h1,main.h2)
a.save('joins')
