from common import *
from itertools import combinations
a=Audit(F)
d=read(F,'cases_frozen').merge(read(F,'paths'));d=d[d.reaches_river.eq(True)&d.outcome.isin(['yes','no'])&(d.case_id!='L07')&~d['list'].isin(['GlacierBay','StElias','Chugach'])].copy()
d['long']=d.outcome=='yes'
def counts(t):
    x=t[t.long].width_m;y=t[~t.long].width_m
    return [len(x),len(y),x.median(),y.median(),y.median()-x.median()]
a.check('width outside survey n long/short median long/short gap m',[15,53,660,1140,480],counts(d))
for r,b in d.groupby('region'):
    for label,z in [('within',b),('omit',d[d.region!=r])]:
        a.choice('width '+label+' '+r,'n long/short medians and short minus long (m) '+fmt(counts(z)))
for lab,b in [('drop weak',d[~d.case_id.isin(['L09','L15'])]),('grade A',d[d.grade=='A']),('pre-event heights',d[d.dem_from_before.eq(True)]),('river within 10',d[d.river_at_km<=10]),('no ice at entry',d[d.entry_on_ice.eq(False)]),('one per place',d.sort_values('date').drop_duplicates('place')),('mixed regions',d.groupby('region').filter(lambda g:g.long.nunique()==2))]:
    a.choice('width '+lab,'n long/short medians gap m '+fmt(counts(b)))
# Enumerate all assignments preserving each region's margins, including fixed labels in one-class regions.
d=d.sort_values('region').reset_index(drop=True)
comb=[];obs=0;den=0
for name,b in d.groupby('region'):
    k=int(sum(b.long));n=len(b)-k
    h=np.zeros((int(st.binom.pmf(k,len(b),.5)*2**len(b)+.5),len(b)),bool)
    for i,ind in enumerate(combinations(range(len(b)),k)):h[i,list(ind)]=True
    # U = count of long-short pairs with narrower long, half credit for ties
    rank=st.rankdata(-b.width_m);u=h@rank-k*(k+1)/2
    obs+=b.long.values@rank-k*(k+1)/2;den+=k*n
    comb.append((h,u))
    if k*n:a.choice('width pair check '+name,f'narrower long fraction {(b.long.values@rank-k*(k+1)/2)/(k*n):.5f} over {k*n} pairs')
N=int(np.prod([len(h) for h,_ in comb]));vals=d.width_m.values;gaps=[];uall=[]
for j in range(0,N,10000):
    codes=np.arange(j,min(N,j+10000));u=np.zeros(len(codes));pick=[]
    for h,us in comb:
        codes,ind=np.divmod(codes,len(h));pick.append(h[ind]);u+=us[ind]
    m=np.hstack(pick);x=np.broadcast_to(vals,m.shape)
    gaps.extend(np.median(x[~m].reshape(len(m),-1),1)-np.median(x[m].reshape(len(m),-1),1));uall.extend(u)
for stat,raw,actual in [('pooled short-long median gap m',gaps,480),('within pair narrower long fraction',np.array(uall)/den,obs/den)]:
    raw=np.asarray(raw);p=np.mean(raw>=actual);p2=min(1,2*min(p,np.mean(raw<=actual)))
    a.choice(f'width {stat}, {N} exact within-region labelings',f'observed {actual:.6g} null median {np.median(raw):.6g} null95 {fmt(ci(raw))} one-sided {p:.6g} two-sided doubled smaller tail {p2:.6g}')
rng=np.random.default_rng(721)
def resample(g):return rng.choice(g.width_m.values,(20000,len(g)))
a.choice('width gap bootstrap 95 m','pooled by class '+fmt(ci(np.median(resample(d[~d.long]),1)-np.median(resample(d[d.long]),1)))+' region and class '+fmt(ci(np.median(np.hstack([resample(g) for _,g in d[~d.long].groupby('region')]),1)-np.median(np.hstack([resample(g) for _,g in d[d.long].groupby('region')]),1))))
a.save('width')
