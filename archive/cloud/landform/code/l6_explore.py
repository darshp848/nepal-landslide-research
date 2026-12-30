"""Exploratory, named in TASK.md or as checks: ice masked instead of subtracted; heights before against after the event (Glacier Bay)."""
import sys; sys.path.insert(0,'./work/results/landform/code')
from l4_tests import *; from l1_prep import region_grid,C0
if __name__=='__main__':
    TB=pathlib.Path('./work/results/landform/tables'); O=W/'out'; c=pd.read_parquet(O/'cases.parquet'); l=pd.read_parquet(O/'likes.parquet'); l=l[l.set==1].reset_index(drop=True); A=dict(zip(c.id,c.area)); c['Em']=np.nan; l['Em']=np.nan
    for reg in REG:
        g,q=load(reg); E=excess(q['Z'],40); E=np.where(q['gid']>=0,np.where(np.isfinite(E),0,np.nan),E)
        for t,k in ((c,'id'),(l,'owner')):
            m=t.region==reg; t.loc[m,'Em']=[primary(E,divmod(int(x),g.nx),A[y]) for x,y in zip(t.cen[m],t[k][m])]
    t=test_a_table(c,l,['Em']).merge(c[['id','region','block']],on='id'); s=share(t.Em_below.values,t.block.values,t.region.values); s.update(what='ice masked instead of subtracted',median_rank=t.Em_rank.median()); print(s); pd.DataFrame([s]).to_csv(TB/'explore_ice_masked.csv',index=False)
    C=pd.read_csv(F/'cases_frozen.csv',parse_dates=['first','last']); g,q=load('GLBA'); Z2=cop(g,[1,2]); u=C[(C.region=='GLBA')&(C.reason=='used')&(C['last']<'2010-12-12')]; both=np.isfinite(Z2)&np.isfinite(q['Z']); z1=np.where(both,q['Z'],np.nan)-q['th']; z2=np.where(both,Z2,np.nan)-q['th']; E1=excess(z1.astype('f4'),40); E2=excess(z2.astype('f4'),40); mis=~both; R_=[]
    for e in u.itertuples():
        d_=disk(math.sqrt(e.area*1e6/math.pi)); kn=lambda k: known({'mis':mis},*divmod(int(k),g.nx),d_,g.shape); f=lambda k:(primary(E1,divmod(int(k),g.nx),e.area),primary(E2,divmod(int(k),g.nx),e.area))
        if kn(e.cen)<.5: R_.append(dict(id=e.id,known=kn(e.cen))); continue
        a,b=f(e.cen); w=[f(k) for k in l[l.owner==e.id].cen if kn(k)>=.5]; R_.append(dict(id=e.id,known=kn(e.cen),before=a,after=b,change=b-a,like_change=np.median([y-x for x,y in w]) if w else np.nan,n_like=len(w)))
    r=pd.DataFrame(R_); print(r.round(2).to_string()); r.to_csv(TB/'explore_before_after.csv',index=False)
