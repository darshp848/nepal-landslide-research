"""A1 and A2 tables (added afterwards): offsets of the rock spur towards each late-summer end scene."""
import os,sys,warnings; warnings.filterwarnings('ignore'); sys.path.insert(0,'./work/work/scripts')
import numpy as np, pandas as pd, ol, analyse
from zones import ZONES
from shapely import contains_xy; from shapely.geometry import Polygon
d_=pd.read_csv(ol.DATA+'/displacements.csv'); q=d_[(d_.kind=='long')&d_.a.str[5:7].isin(['08','09'])&d_.b.str[5:7].isin(['08','09'])]; rows=[]
for (b,o),g in q.groupby(['b','orbit']):
    t=g[g.patch=='rock'].dropna(subset=['e'])
    if len(t)<2: continue
    g=g[g.a.isin(set(t.a))].dropna(subset=['e']); m=g.groupby('patch')[['e','n']].median(); k=g.groupby('patch').size(); c=[p for p in m.index if p[0]=='R' and p[1:].isdigit() and k[p]>=max(2,len(t)/2)]
    if len(c)<10: continue
    v=m.loc['rock']; asp=np.radians([analyse.ASP[p] for p in c]); dc=m.e[c].values*np.sin(asp)+m.n[c].values*np.cos(asp); a0=np.radians(281); dt=v.e*np.sin(a0)+v.n*np.cos(a0)
    rows.append(dict(end_scene=b,orbit=o,start_scenes=len(t),shift_e=v.e,shift_n=v.n,downslope_shift=dt,rank_among_controls=int((dc>dt).sum())+1,n_controls=len(c),controls_median=np.median(dc),controls_p95=np.percentile(dc,95)))
A1t=pd.DataFrame(rows); A1t.to_csv('./work/results/optical_scene_offsets_added.csv',index=False,float_format='%.3f'); print(A1t.round(2).to_string())
D_=np.load(ol.DATA+'/dense.npz'); da_,db_=D_['a'],D_['b']; JG_,IG_=D_['J'],D_['I']; E_,N_=D_['e'].reshape(-1,*JG_.shape),D_['n'].reshape(-1,*JG_.shape); x_=ol.WIDE[0]+(IG_+.5)*10; y_=ol.WIDE[3]-(JG_+.5)*10
south=Polygon([(355300,3129560),(355520,3129660),(355760,3129650),(355900,3129700),(356020,3129560),(355980,3129420),(355700,3129400),(355400,3129420)]).difference(ol.zones()['scar'].buffer(40))
M={'spur_interior':contains_xy(ZONES['rock'].buffer(-60),x_,y_),'rock_south_of_scar':contains_xy(south,x_,y_)}
def md(a,m): v=a[:,m]; f=np.isfinite(v).mean(1); return np.where(f>=.4,np.nanmedian(v,1),np.nan)
rows=[]
for s in sorted(set(db_)):
    k=(db_==s)&(da_!='2026-08-12_2c_119.npz')
    if k.sum()<4: continue
    for z,m in M.items(): e,n=md(E_[k],m),md(N_[k],m); rows.append(dict(end_scene=s[:10],orbit=int(s[-7:-4]),zone=z,start_scenes=int(np.isfinite(e).sum()),shift_e=np.nanmedian(e),shift_n=np.nanmedian(n),spread_e=1.4826*np.nanmedian(abs(e-np.nanmedian(e)))))
A2t=pd.DataFrame(rows); A2t.to_csv('./work/results/optical_dense_offsets_added.csv',index=False,float_format='%.3f'); print(A2t.round(2).to_string())
f_=pd.read_csv('./work/results/optical_front_and_rock.csv'); w=f_[f_.ok&f_.front_W_E.notna()&(f_.t>='2020')&(f_.t<'2026-08-26')]; print(w[['sensor','t','core_nd','above_nd','front_W_E']].to_string())
print(pd.read_csv('./work/results/optical_motion_tests.csv').iloc[5:14][['test','target','pairs','length','n_controls','ctl_p95','rank','claimed']].round(2).to_string())