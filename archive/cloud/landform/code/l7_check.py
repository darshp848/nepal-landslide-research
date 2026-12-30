"""Checks written after the result: separate code for the score and the count, value ranges, can the test see a signal at all, cases against decoys."""
import numpy as np, pandas as pd, math, sys
sys.path.insert(0,'./work/results/landform/code'); from l4_tests import *
O=W/'out'; c,l,d,dl=[pd.read_parquet(O/f'{n}.parquet') for n in ('cases','likes','decoys','decoy_likes')]; TB=pathlib.Path('./work/results/landform/tables')
# 1. recount without any shared function
n=sum((l[(l.owner==r.id)&(l.set==1)].E40<r.E40).mean()>=.95 for r in c.itertuples()); print('recount above 95 %:',n,'of',len(c))
# 2. the score by brute force: every cell against every other cell within 9 km, plain numpy, flood fill by hand
rng=np.random.default_rng(3); worst=0
for reg in REG:
    q=np.load(W/f'{reg}.npz'); Z=q['Z'].astype(float)-q['th']; ny,nx=Z.shape
    for e in c[c.region==reg].sample(6,random_state=1).itertuples():
        i,j=divmod(int(e.cen),nx); rad=math.sqrt(e.area*1e6/math.pi); k=int(rad/90)+1; cells=[(a,b) for a in range(i-k,i+k+1) for b in range(j-k,j+k+1) if math.hypot(a-i,b-j)*90<=rad+1e-6]; h=100; ex={}
        for a,b in cells:
            if not np.isfinite(Z[a,b]): continue
            y0,x0=max(0,a-h),max(0,b-h); S=Z[y0:a+h+1,x0:b+h+1]; yy,xx=np.indices(S.shape); ex[a,b]=Z[a,b]-np.nanmin(S+math.tan(math.radians(40))*90*np.hypot(yy+y0-a,xx+x0-b))
        left={p for p,v in ex.items() if v>1e-3}; best=0
        while left:
            st=[left.pop()]; v=0
            while st:
                a,b=st.pop(); v+=ex[a,b]
                for p in [(a+m,b+o) for m in (-1,0,1) for o in (-1,0,1)]:
                    if p in left: left.remove(p); st.append(p)
            best=max(best,v)
        worst=max(worst,abs(best/len(ex)-e.E40))
print('largest difference, separate code against the score, 18 cases (m):',round(worst,3))
# 3. values
print('score m: cases',c.E40.describe().round(1).to_dict(),'\nlike',l[l.set==1].E40.describe().round(1).to_dict(),'zero share',(c.E40==0).mean().round(3),(l[l.set==1].E40==0).mean().round(3))
# 4. can this test see anything? slope itself, against like slopes matched on rock and ice only; and a planted signal
c['slope']=c.m_s; l['slope']=l.s; t=test_a_table(c,l,['slope']); t=t.merge(c[['id','region','block']],on='id'); q=t[t.set==2]; print('slope, rock+ice matched:',share(q.slope_below.values,q.block.values,q.region.values),'median rank',q.slope_rank.median().round(2)); q=t[t.set==1]; print('slope, fully matched: median rank',q.slope_rank.median().round(2),'share above',(q.slope_below>=.95).mean().round(3))
for f_ in (1.5,2,3):
    x=c.copy(); x['E40']*=f_; q=test_a_table(x,l,['E40']); q=q[q.set==1]; print(f'planted: collapse score multiplied by {f_}: share standing out',(q.E40_below>=.95).mean().round(2))
# 5. ranks of cases against ranks of decoys
a=pd.read_csv(TB/'testA_cases.csv'); a=a[a.set==1]; b=pd.read_csv(TB/'testA_decoys.csv'); from scipy.stats import mannwhitneyu; print('median rank cases',a.E40_rank.median().round(3),'decoys',b.E40_rank.median().round(3),'Mann-Whitney p',mannwhitneyu(a.E40_rank,b.E40_rank).pvalue.round(4)); DC=pd.read_csv(F/'decoys.csv'); dd=d.merge(DC[['id','s']],on='id').merge(dl.groupby('owner').s.mean().rename('ls'),left_on='id',right_index=True); print('decoy slope minus like slope',(dd.s-dd.ls).mean().round(2)); cc=c.merge(l[l.set==1].groupby('owner').s.mean().rename('ls'),left_on='id',right_index=True); print('case slope minus like slope',(cc.m_s-cc.ls).mean().round(2))
# 6. ties in the ice-lowering score
g=[l[(l.owner==i)&(l.set==1)].low.dropna().nunique() for i in c.id]; print('different glaciers per like set, median',np.median(g))
# 7. TanDEM-X cells only
C=pd.read_csv(F/'cases_frozen.csv')
for reg in ('STE','CHU'):
    g_,q=load(reg); m={'mis':np.isnan(cop(g_,[1,2]))}; u=C[(C.region==reg)&(C.reason=='used')]; k=np.array([known(m,*divmod(int(x),g_.nx),disk(math.sqrt(ar*1e6/math.pi)),g_.shape) for x,ar in zip(u.cen,u.area)]); print(reg,'used cases whose patch is at least 80 % TanDEM-X itself:',(k>=.8).sum(),'of',len(k),'ids',u.id[k>=.8].tolist())
