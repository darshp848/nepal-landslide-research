"""Every gauge silenced in a flood (single ones too), and the rules applied to the reported Bhotekoshi times. Written after freeze 2; uses the frozen rules unchanged.
usage: python 08_flood_gauges.py MADIS_DIR IEM_DIR storms.csv OUT_DIR"""
import sys,os,importlib.util,numpy as np,pandas as pd
HERE=os.path.dirname(os.path.abspath(__file__)); sp=importlib.util.spec_from_file_location('f',HERE+'/05_floods.py'); F=importlib.util.module_from_spec(sp); sp.loader.exec_module(F); R,V,SET,ts=F.R,F.V,F.SET,F.ts
def gauges(MD,IE,storms,OUT):
    S=pd.read_csv(storms); out=[]; tot=[]
    for s in S.itertuples():
        for kind,rd,dd in (('madis',F.read_madis,MD),('iem',F.read_iem,IE)):
            n,X=rd(dd,s)
            if not len(X): continue
            G,c=V.candidates(set(X.id)); G=G[G.state.isin(F.STATES[s.storm].split())]
            if len(G)<2: continue
            a0=pd.Timestamp(s.first_day).value/6e10; b0=pd.Timestamp(s.day_after_last).value/6e10; g=X[X.id.isin(G.lid)].groupby('id'); up=dict(zip(c.up,c.dn)); A={k:R.arrivals(d.rec.values,d.obs.values,d.st.values) for k,d in g}; ris=0; ns=0; jump=0
            for k,(rec,obs,st) in A.items():
                if len(rec)<22: continue
                big=max(R.rise72(obs,st,i,a0) for i in range(len(rec)))
                if big>25: jump+=1; continue            # more than 25 m of rise: the gauge changed its zero point, not a flood
                ris+=big>=1
                for x in R.silences(rec,obs,st,[(a0,b0)]):
                    e=x['run_end'] if np.isnan(x['end']) else x['end']
                    if e-x['rec']>=SET['silenced_min'] and R.rise72(obs,st,x['i'],a0)>=SET['flood_rise']:
                        ns+=1; r=G[G.lid==k].iloc[0]; d=up.get(k); lead=''
                        if d in A: i=int(np.argmax(A[d][2])); lead=round(A[d][1][i]-x['alarm'])
                        out.append(dict(storm=s.storm,source=kind,gauge=k,name=r.station_nm,last_reading_utc=ts(x['obs']),rise_m=round(R.rise72(obs,st,x['i'],a0),2),rising=R.rising(rec,obs,st,x['i']),interval_min=x['I'],alarm_a_utc=ts(x['alarm']),silent_hours=round((e-x['rec'])/60,1),still_silent_at_end=bool(np.isnan(x['end'])),next_gauge_down=d or '',min_from_alarm_to_crest_at_next_gauge=lead)); break
            tot.append(dict(storm=s.storm,source=kind,gauges_with_data=len(A),gauges_risen_1m=ris,gauges_silenced=ns,left_out_zero_point_jump=jump))
    pd.DataFrame(out).to_csv(OUT+'/gauges_silenced.csv',index=False); pd.DataFrame(tot).to_csv(OUT+'/storm_gauge_totals.csv',index=False)
def bhotekoshi():
    """reported: transmission stopped 08:40, 08:50, 09:20; Syabrubesi's last reading 08:40; reports every 10 minutes"""
    T=0.; rows=[]
    for lab,l1 in (('last border reading 08:30',510),('last border reading 08:40',520)):
        mk=lambda l:dict(rec=float(l),obs=float(l),I=10.,alarm=l+2*10.+SET['grace'],end=np.nan,run_end=1e9)
        u,m,d=mk(l1),mk(520),mk(550)
        for km in (13,15,17):
            r=R.pair_rings([u],[m],km); hm=lambda x:f'{int(x)//60:02d}:{int(x)%60:02d}'
            rows.append(dict(case=lab,assumed_km=km,alarm_a=hm(u['alarm']),alarm_b=hm(r[0]['alarm']) if r else 'none',alarm_b_no_grace=hm(max(u['alarm'],m['alarm'])-SET['grace']) if r else 'none'))
    return pd.DataFrame(rows)
if __name__=='__main__': gauges(*sys.argv[1:5]); b=bhotekoshi(); b.to_csv(sys.argv[4]+'/bhotekoshi.csv',index=False); print(b)
