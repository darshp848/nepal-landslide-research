"""LAST step, after everything else is written: the slope that failed on 26 August 2026 (scar centre 28.288 N, 85.527 E, from the packet's code; 0.75 km2, 30 x 0.01 km2 measurable of 68). Nothing is tuned here."""
import pandas as pd,numpy as np,sys; sys.path.insert(0,'./work/fc/code'); import fc_core as F
R=pd.read_pickle(F.P+'res/units_full.pkl'); U=pd.read_csv('./work/packet/units.csv',low_memory=False); G,ids=F.grid(); y=(F.N0-28.288)/F.ST; x=(85.527-F.W0)/F.ST
yy,xx=np.mgrid[:F.HH,:F.WW]; d=np.hypot((yy-y)*110.9,(xx-x)*98.); c=np.bincount(G[d<700],minlength=len(ids)+1)[1:]; k=np.argsort(-c)[:12]
T=R.loc[k,['unit_id','area_km2','old_state','search_state','reason','X_all','X_p1','X_p2','flagged_all','flagged_p1','flagged_p2','looks_measuring','glacier_share_2010','ice_share_2021','block_trustworthy','measured_km2']].copy(); T.insert(1,'px_within_700m',c[k]); T['old_reason']=U.status_reason[k].str[:90]; T['end']=U.status_period_end[k]; T['disagree']=U.sources_disagree[k]; T['limit']=U.status_limit[k]; T['aspect']=U.aspect_deg[k]
pd.set_option('display.width',250,'display.max_columns',40,'display.max_colwidth',95); print(T.T.to_string())
