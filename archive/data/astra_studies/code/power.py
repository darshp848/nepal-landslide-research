from common import *
from scipy.special import expit
a=Audit(O)
def add(title,p,other=''):
    a.choice('plausible truth | '+title,f'P(miss useful) {1-p:.5f}, P(useful) {p:.5f} '+other,'power scenario')
rng=np.random.default_rng(937)
for n in [39,35]:
    k=min(i for i in range(n+1) if i/n>=.4 and cp(i,n)[0]>.15)
    for p in [.4,.5]:
        add(f'n={n} p={p} need {k}',st.binom.sf(k-1,n,p),f'P(drop)={st.binom.cdf(np.ceil(.2*n)-1,n,p):.5g}')
a.s=H
# Conditional scores from independent Bernoulli case and control histories.
# c is total positives in set. The score equations use c/(n-c) offsets.
def helps(p,ratio,ms,N,seed=None):
    g=rng if seed is None else seed
    if seed is None:
        v=g.random((N,len(ms)))<p*ratio/(1+p*(ratio-1));c=v+g.binomial(ms,p,size=v.shape)
    else:
        vv=[];cc=[]
        for j in range(N):
            w=g.random(len(ms))<p*ratio/(1+p*(ratio-1));vv.append(w);cc.append(w+g.binomial(3,p,len(ms)))
        v=np.stack(vv);c=np.stack(cc)
    y=v.sum(1);m=ms+1
    # For each pattern, maximize the concave log likelihood on the positive half-line.
    pat=np.array([(m0,k) for m0 in np.unique(m) for k in range(1,m0)])
    counts=np.stack([((m==s)&(c==k)).sum(1) for s,k in pat],1)
    K=y-(c==m).sum(1)
    frac=pat[:,1]/pat[:,0]
    def mu(b):return (counts*expit(b[:,None]+np.log(frac/(1-frac)))).sum(1)
    lo=np.zeros(N);hi=np.full(N,25.)
    for _ in range(24):
        b=(lo+hi)/2;q=mu(b)<K;lo[q]=b[q];hi[~q]=b[~q]
    gain=b*K-(counts*np.log1p(np.expm1(b[:,None])*frac)).sum(1)
    return 2*gain>3.8414,K>=counts@(2*frac/(1+frac))-1e-9
g=np.random.default_rng(1)
for n,p,r,ref in read(H,'partB_power').itertuples(index=False):
    sig,_=helps(p,r,np.full(n,3),300,g)
    a.check(f'planned P(lower>1) {n} sets p0={p} OR={r} (300 draws)',ref,round(sig.mean(),2))
b=read(H,'key/partB_key');b=b[b.role=='like'].merge(read(H,'readings/B_r1'))
ms=b[b.verdict!='cannot'].groupby('set').size().reindex(range(33),fill_value=0).values
assert sum(ms)==96 and min(ms)>=1
for p in [4/96,.1,.2,.3,.5]:
    for r in [2,3,4,5,6]:
        sig,point=helps(p,r,ms,30000);add(f'33 sets actual sizes p0={p:.5g} OR={r}',np.mean(sig&point),f'P(lower>1) {sig.mean():.4f}')
pa=0
for k in range(6):
    if k>=4:pa+=st.binom.pmf(k,5,.7)*st.binom.sf(23-k,35,(24-5*.7)/35)
pa*=st.binom.cdf(3,36,.1)
a.choice('A at boundary 60% overall, large 70%, false 10%, 36 judged negatives',f'P(fail to pass A) {1-pa:.5f}','power scenario')
a.s=L
# Simulate independent outcomes at the observed blocks, reusing equal-size draws of block IDs.
z=read(L,'testA_cases').query('set==1');N=10000
W=[]
for _,b in z.groupby('region'):
    u,ix=np.unique(b.block,return_inverse=True)
    W.append(rng.multinomial(len(u),np.full(len(u),1/len(u)),size=1500)[:,ix])
W=np.hstack(W).astype(float);den=W.sum(1)
for p in [.25,.35]:
    outcomes=rng.binomial(1,p,size=(N,len(z)))
    low=np.concatenate([np.quantile(y@W.T/den,.025,axis=1) for y in np.array_split(outcomes,40)])
    success=((outcomes.mean(1)>=.25)&(low>.1)).mean()
    for f in [3/51,.08]:
        add(f'n=83 p={p}, decoys p={f:.5g}',success*st.binom.cdf(16,200,f),f'A alone {success:.4f}, decoy pass {st.binom.cdf(16,200,f):.4f}')
    a.choice(f'independent exact-binomial alternative p={p}',f'P(miss 21 hits)={st.binom.cdf(20,83,p):.5f}, P(drop by exact CI)={st.binom.cdf(max(i for i in range(84) if cp(i,83)[1]<.25),83,p):.6f}','power scenario')
a.choice('B three regions at exactly 30% each',f'P(miss at least one floor)={1-np.prod([st.binom.sf(int(np.ceil(.3*n))-1,n,.3) for n in [31,22,30]]):.5f}, excludes gain test','lower bound on missing usefulness under independence')
a.s=F
for p,f in [(.85,.4),(.9,.3)]:
    add(f'training cutoff only catch {p} false {f}',st.binom.sf(12,15,p)*st.binom.cdf(156,392,f),f'catch alone misses {st.binom.cdf(12,15,p):.5f}, false alone misses {st.binom.sf(156,392,f):.5f}')
# Continuous scores. At population short 60th percentile catches are known.
# Use uniform short scores. Long scores have a power distribution. A paired
# event bootstrap resamples short ranks, with a continuous score and discrete order index.
def flowpower(p,f,base,rho):
    N=3000;B=800;m=392
    # Independent scores for negatives across models: exact distribution of
    # bootstrap cutoff order index via a uniform order statistic, discretized.
    rate=np.array([p,base,.4])
    expo=np.log([1-f,.6,.6])/np.log1p(-rate)
    common=rng.normal(size=(N,15,1));zs=common*np.sqrt(rho)+np.sqrt(1-rho)*rng.normal(size=(N,15,3))
    y=st.norm.cdf(zs)**expo;neg=np.sort(rng.random((N,m,3)),1)
    cutoff=1-f
    valid=((y[:,:,0]>cutoff).sum(1)>=13)&((neg[:,:,0]>cutoff).sum(1)<=156)&((y[:,:,0]>neg[:,235,0,None]).sum(1)>=13)
    passed=0
    for i in np.flatnonzero(valid):
        ix=(rng.beta(236,157,size=(B,3))*m).astype(int)
        thresh=neg[i,ix,np.arange(3)]
        calls=(y[i,rng.integers(15,size=(B,15))]>thresh[:,None,:]).sum(1)
        passed+=int(np.all(ci(calls[:,[0]]-calls[:,1:])[0]>0))
    add(f'full score simulation p={p}, operating FPR={f}, baselines={base}/.40, long latent correlation {rho}',passed/N,f'P(rate gates pass) {valid.mean():.4f}')
for base,rho in [(.73,0),(.73,.6),(.6,.6)]:flowpower(.85,.4,base,rho)
flowpower(.9,.3,.73,.6)
a.save('power')
