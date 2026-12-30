"""Landform measures on frozen cases, like slopes and decoys. Run only after the freeze."""
import sys; sys.path.insert(0,'./work/results/landform/code')
from l2_freeze import *
T10=math.tan(math.radians(10)); DY3,DX3=disk(270); K3=(DY3!=0)|(DX3!=0); DY3=DY3[K3].astype('i4'); DX3=DX3[K3].astype('i4'); DS3=np.hypot(DY3,DX3)*RES
@njit
def walk(Z,i,j,sign,dy,dx,ds,t10,far):
    """steepest way down (sign=-1) or up (+1); returns distances, heights, end cell"""
    D=[0.0]; H=[float(Z[i,j])]; ny,nx=Z.shape
    while D[-1]<far:
        b=t10; bi=-1
        for k in range(len(dy)):
            r=i+dy[k]; c=j+dx[k]
            if r<0 or c<0 or r>=ny or c>=nx: continue
            v=Z[r,c]
            if not (v==v): continue
            q=sign*(v-Z[i,j])/ds[k]
            if q>b: b=q; bi=k
        if bi<0: break
        i+=dy[bi]; j+=dx[bi]; D.append(D[-1]+ds[bi]); H.append(float(Z[i,j]))
    return D,H,i,j
def cut_of(D,H):
    """D from top, H heights downwards. Share of the slope's height by which the lower third drops below the upper two thirds carried on."""
    D=np.asarray(D,float); H=np.asarray(H,float); h=H[0]-H[-1]
    if h<200: return np.nan
    z1=H[-1]+h/3; k=int(np.argmax(H<=z1)); 
    if k==0: return np.nan
    x1=D[k-1]+(H[k-1]-z1)/(H[k-1]-H[k])*(D[k]-D[k-1]); return float((h/3-(2*h/3)/x1*(D[-1]-x1))/h)
def fall(Z,r,c):
    d,h,i,j=walk(Z,r,c,-1,DY3,DX3,DS3,T10,5000.); u,g,_,_=walk(Z,r,c,1,DY3,DX3,DS3,T10,5000.)
    top=u[-1]; return cut_of([top-x for x in u[::-1]]+[top+x for x in d[1:]],g[::-1]+h[1:]),(i,j)
HUG=None
def rates():
    global HUG
    if HUG is None:
        h=pd.read_csv(D/'ice/hugonnet.csv'); h=h[h.period=='2000-01-01_2010-01-01']; HUG=dict(zip(h.rgiid,h.dhdt))
    return HUG
class Ctx:
    def __init__(s,reg,poolf=None,angles=(40,)):
        s.g,s.q=load(reg); s.Zr=(s.q['Z']-s.q['th']).astype('f4'); s.E={a:excess(s.Zr,a) for a in angles}; s.ids=s.q['ids']; s.dist,s.ix=ndi.distance_transform_edt(s.q['gid']<0,return_indices=True)
        s.cut={}; s.foot={}; s.pool=poolf
    def fl(s,cen):
        if cen not in s.cut: s.cut[cen],s.foot[cen]=fall(s.q['Z'],*divmod(int(cen),s.g.nx))
        return s.cut[cen]
    def lowering(s,cen):
        s.fl(cen); i,j=s.foot[cen]
        if s.dist[i,j]*RES>500: return np.nan
        return -rates().get(str(s.ids[s.q['gid'][s.ix[0][i,j],s.ix[1][i,j]]]),np.nan)
    def rel(s,cen,X,Y):
        d=np.hypot(s.pool.X.values-X,s.pool.Y.values-Y); m=np.flatnonzero((d>=1000)&(d<=5000)); m=m[np.argsort(d[m],kind='stable')][:20]
        v=np.array([s.fl(k) for k in s.pool.cen.values[m]]); v=v[np.isfinite(v)]; return s.fl(cen)-np.median(v) if len(v)>=5 else np.nan
def run(ctx,own,like,angles=(40,)):
    """own: rows id,cen,area,first,X,Y; like: rows owner,set,cen,X,Y. Adds the scores to both."""
    A=dict(zip(own.id,own.area)); O=[]
    for t,key in ((own,'id'),(like,'owner')):
        t=t.copy(); rc=[divmod(int(k),ctx.g.nx) for k in t.cen]; 
        for a in angles: t[f'E{a}']=[primary(ctx.E[a],x,A[k]) for x,k in zip(rc,t[key])]
        t['cut']=[ctx.rel(k,x,y) for k,x,y in zip(t.cen,t.X,t.Y)]; t['low']=[ctx.lowering(k) for k in t.cen]; O.append(t)
    return O
def test_a_table(own,like,cols):
    R_=[]
    for e in own.itertuples():
        for z in sorted(like.set.unique()):
            l=like[(like.owner==e.id)&(like.set==z)]; d=dict(id=e.id,set=z)
            for k in cols:
                x=getattr(e,k); v=l[k].dropna().values; ok=np.isfinite(x) and len(v)>=20
                d[k+'_below']=(v<x).mean() if ok else np.nan; d[k+'_rank']=((v<x).mean()+(v==x).mean()/2) if ok else np.nan
            R_.append(d)
    return pd.DataFrame(R_)
if __name__=='__main__':
    OUT=W/'out'; OUT.mkdir(exist_ok=True); ANG=(30,35,40,45); C=pd.read_csv(F/'cases_frozen.csv',parse_dates=['first']); L=pd.read_parquet(F/'like_slopes.parquet'); DC=pd.read_csv(F/'decoys.csv',parse_dates=['first']); DL=pd.read_parquet(F/'decoy_like_slopes.parquet')
    C=C[C.reason.isin(['used','earthquake, reported apart'])].rename(columns={'m_X':'X','m_Y':'Y'}).drop(columns=['area_km2']); o=[];l=[];do=[];dl=[]
    for reg in ['STE','GLBA','CHU']:
        x=Ctx(reg,pd.read_parquet(W/f'pool_{reg}.parquet'),ANG); np.savez(W/f'E_{reg}.npz',**{f'E{a}':v for a,v in x.E.items()})
        c=C[C.region==reg].drop(columns=['x','y'],errors='ignore'); a,b=run(x,c[['region','id','block','cen','area','first','m_dE','m_s','X','Y']],L[(L.region==reg)&L.owner.isin(c.id)],ANG); o.append(a); l.append(b)
        c=DC[DC.region==reg]; a,b=run(x,c[['region','id','parent','cen','area','first','dE','X','Y']],DL[(DL.region==reg)&DL.owner.isin(c.id)],ANG); do.append(a); dl.append(b); print(reg,'done',flush=True)
    for n,t in dict(cases=o,likes=l,decoys=do,decoy_likes=dl).items(): pd.concat(t,ignore_index=True).to_parquet(OUT/f'{n}.parquet')
