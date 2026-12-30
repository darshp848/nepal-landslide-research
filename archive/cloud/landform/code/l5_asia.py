"""Asia apart, then Langtang Lirung and Chamar last. Same score, same like-slope rule."""
import sys; sys.path.insert(0,'./work/results/landform/code')
from l3_measure import *
if __name__=='__main__':
    A=pd.read_csv(F/'asia_frozen.csv'); L=pd.read_parquet(F/'asia_like_slopes.parquet'); o=[]
    for e in A[A.reason.isin(['used (Asia, apart)','earthquake, reported apart','held out, reported last'])].itertuples():
        x=Ctx(e.id); l=L[L.owner==e.id].copy(); l['E40']=[primary(x.E[40],divmod(int(k),x.g.nx),e.area) for k in l.cen]; v=primary(x.E[40],divmod(int(e.cen),x.g.nx),e.area); d=dict(id=e.id,year=e.year,group=e.reason,score_m=v,ice_at_centre_m=float(x.q['th'].ravel()[int(e.cen)]),slope=e.m_s,height=e.m_z)
        for z in (1,2): w=l[l.set==z].E40; d[f'below_{z}']=(w<v).mean(); d[f'rank_{z}']=((w<v)+.5*(w==v)).mean(); d[f'n_{z}']=len(w); d[f'median_like_{z}']=w.median()
        l1=l[l.set==1]; d['low']=x.lowering(int(e.cen)) if e.year>=2010 else np.nan; w=np.array([x.lowering(int(k)) for k in l1.cen]) if e.year>=2010 else np.array([]); w=w[np.isfinite(w)]; d['low_below']=(w<d['low']).mean() if len(w)>=20 and np.isfinite(d['low']) else np.nan
        o.append(d); print(d,flush=True)
    pd.DataFrame(o).to_csv(pathlib.Path('./work/results/landform/tables')/'asia.csv',index=False)
