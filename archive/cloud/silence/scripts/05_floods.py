"""Real floods: which gauges fell silent, would each rule have rung, and how long before the water reached the next gauge?
usage: python 05_floods.py madis|iem DATA_DIR storms.csv OUT_DIR   (needs SIL_CACHE for the directories)
madis: true times of receipt, usable from August 2021. iem: Iowa archive, no time of receipt; the arrival is taken as the gauge's
next scheduled satellite slot after the reading plus 3 minutes. The combined table takes madis where a river is in both."""
import sys,os,importlib.util,numpy as np,pandas as pd
HERE=os.path.dirname(os.path.abspath(__file__))
def mod(n,f):
    sp=importlib.util.spec_from_file_location(n,f'{HERE}/{f}'); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
R=mod('rules','03_rules.py'); V=mod('riv','02_rivers.py'); SET=R.SET
STATES={'Irene, Vermont and New York':'VT NY NH MA','Colorado Front Range':'CO','Blanco River, Texas':'TX','West Virginia':'WV VA','Harvey, Texas':'TX','Maria, Puerto Rico':'PR','Florence, Carolinas':'NC SC VA','Llano River, Texas':'TX','Fred, North Carolina':'NC TN SC','Waverly, Tennessee':'TN','Ida, Mid-Atlantic':'PA NY CT MD','Yellowstone, Montana':'MT WY','Eastern Kentucky':'KY VA WV','Fiona, Puerto Rico':'PR','Vermont':'VT NH NY','Debby, Carolinas and New York':'NC SC NY PA GA','Helene, southern Appalachians':'NC TN SC GA VA','Kentucky and West Virginia':'KY WV VA TN','Central Texas':'TX','Washington State':'WA OR'}
ts=lambda m:pd.Timestamp(int(m*6e10)).floor('min')
def read_madis(MD,s):
    h=[t for t in pd.date_range(s.first_day,s.day_after_last,freq='h')[:-1] if os.path.exists(f'{MD}/{t:%Y%m%d_%H}.npz')]; L=[]
    for t in h:
        z=np.load(f'{MD}/{t:%Y%m%d_%H}.npz'); k=np.isfinite(z['stage'])&~z['prov']; L.append(pd.DataFrame(dict(id=np.char.decode(z['id'][k]),rec=z['rec'][k]/60,obs=z['obs'][k]/60,st=z['stage'][k].astype(float),lat=z['lat'][k],lon=z['lon'][k])))
    return len(h),(pd.concat(L) if L else pd.DataFrame())
def read_iem(MD,s):
    L=[]; n=0
    for day in pd.date_range(s.first_day,s.day_after_last)[:-1]:
        for st in STATES[s.storm].split():
            f=f'{MD}/{day:%Y%m%d}_{st}.csv.gz'
            if os.path.exists(f): L.append(pd.read_csv(f)); n+=1
    if not L: return 0,pd.DataFrame()
    X=pd.concat(L); t=pd.to_datetime(X.obs); X['obs']=t.astype('datetime64[ns]').astype('int64')/6e10; X['st']=X.ft*.3048
    q=(X.obs%15==0); X=X[q|(q.groupby(X.id).transform('mean')<.5)]
    d=V.dcp(); d['tx']=pd.to_numeric(d.txmin,errors='coerce'); i=d.init.str.zfill(6); d['off']=pd.to_numeric(i.str[:2],errors='coerce')*60+pd.to_numeric(i.str[2:4],errors='coerce')
    g=pd.read_csv(os.environ['SIL_CACHE']+'/places.csv'); d=d[(d.tx>0)&(d.tx<=60)&d.off.notna()].merge(g,on='lid')[['lid','tx','off','lat','lon']]
    X=X.merge(d,left_on='id',right_on='lid'); X['rec']=X.off%X.tx+np.ceil((X.obs+1-X.off%X.tx)/X.tx)*X.tx+3
    return n,X[['id','rec','obs','st','lat','lon']]
def main(kind,MD,storms,OUT):
    S=pd.read_csv(storms); rows=[]; kept=[]; info=[]; C=os.environ['SIL_CACHE']
    for s in S.itertuples():
        n,X=(read_madis if kind=='madis' else read_iem)(MD,s)
        if not len(X): info.append(dict(storm=s.storm,source=kind,files=n,pairs=0)); print(s.storm,'no data',flush=True); continue
        a0=pd.Timestamp(s.first_day).value/6e10; b0=pd.Timestamp(s.day_after_last).value/6e10; runs=[(a0,b0)]   # a lone missing hour inside a storm is treated as no news
        G,c=V.candidates(set(X.id));
        if not len(c): info.append(dict(storm=s.storm,source=kind,files=n,pairs=0)); continue
        c=c[c.state.isin(STATES[s.storm].split())&~(c.up_name+' '+c.dn_name).str.upper().str.contains(V.RES)]
        gs=X.groupby('id'); pl=gs[['lat','lon']].first(); A={}
        def arr(g):
            if g not in A: d=gs.get_group(g); A[g]=R.arrivals(d.rec.values,d.obs.values,d.st.values)
            return A[g]
        def state(g):
            rec,obs,st=arr(g); sl=[x for x in R.silences(rec,obs,st,runs)] if len(rec)>21 else []
            big=max((R.rise72(obs,st,i,a0) for i in range(len(rec))),default=0)
            sil=[x for x in sl if ((x['run_end'] if np.isnan(x['end']) else x['end'])-x['rec'])>=SET['silenced_min'] and R.rise72(obs,st,x['i'],a0)>=SET['flood_rise']]
            return dict(sl=sl,big=big,sil=sil)
        q={g:state(g) for g in set(c.up)|set(c.dn)}
        info.append(dict(storm=s.storm,source=kind,files=n,pairs=len(c),gauges=len(q),gauges_risen_1m=sum(v['big']>=1 for v in q.values()),gauges_silenced=sum(len(v['sil'])>0 for v in q.values())))
        for (river,huc),g in c.groupby(['river','huc4']):
            both=[p for p in g.to_dict('records') if q[p['up']]['sil'] and q[p['dn']]['sil']]
            n_r=len({x for p in g.to_dict('records') for x in(p['up'],p['dn']) if q[x]['big']>=1}); n_s=len({x for p in g.to_dict('records') for x in(p['up'],p['dn']) if q[x]['sil']})
            if n_r<2: continue
            if not both: kept.append(dict(storm=s.storm,source=kind,river=river,state=g.state.iloc[0],gauges_risen=n_r,gauges_silenced=n_s)); continue
            rec_=dict(storm=s.storm,source=kind,river=river,state=g.state.iloc[0],pairs_silenced=len(both),gauges_risen=n_r,gauges_silenced=n_s)
            best={k:None for k in 'abcd'}; lead={k:np.nan for k in 'abcd'}; det=[]
            def arrive(gid,after):
                """crest or silence at the gauge, whichever came first"""
                rec,obs,st=arr(gid); i=int(np.argmax(st)); t=obs[i]
                f=[x['obs'] for x in q[gid]['sil']]; return min([t]+f)
            for p in both:
                km,off=V.river_km(p['up_site'],p['dn_lat'],p['dn_lon'],C+'/nldi'); src='measured along river'
                if not np.isfinite(km) or off>1.5: km=1.4*p['line_km']; src='1.4 x straight line'
                u,d=q[p['up']],q[p['dn']]; fa=min(u['sil'][0]['alarm'],d['sil'][0]['alarm']); firstup=u['sil'][0]['alarm']<=d['sil'][0]['alarm']
                det.append(f"{p['up']} last {ts(u['sil'][0]['obs']):%d %b %H:%M}, {p['dn']} last {ts(d['sil'][0]['obs']):%d %b %H:%M}, {km:.0f} km ({src})")
                if best['a'] is None or fa<best['a']: best['a']=fa; lead['a']=arrive(p['dn'],fa)-fa if firstup else np.nan
                nxt=[x for x in g.to_dict('records') if x['up']==p['dn']]
                for r in R.pair_rings(u['sil'],d['sil'],km):
                    t=r['alarm']; ks=['b']; la,lo=p['up_lat'],p['up_lon']
                    near=[i for i in pl.index[V.hav(la,lo,pl.lat.values,pl.lon.values)<=SET['radius_km']] if i not in(p['up'],p['dn'])]
                    n=X[X.id.isin(near)&(X.rec>t-SET['others_window'])&(X.rec<=t)].id.nunique()
                    if n>=SET['others_min']:
                        ks.append('c')
                        if R.rising(*arr(p['up']),r['u']['i']): ks.append('d')
                    for k in ks:
                        if best[k] is None or t<best[k]: best[k]=t; lead[k]=arrive(nxt[0]['dn'],t)-t if nxt else np.nan
            for k in 'abcd': rec_['ring_'+k]=best[k] is not None; rec_['alarm_'+k+'_utc']=ts(best[k]) if best[k] else ''; rec_['lead_'+k+'_min']=round(lead[k]) if np.isfinite(lead[k]) else ''
            rec_['detail']='; '.join(det); rows.append(rec_)
        print(s.storm,info[-1],flush=True)
    os.makedirs(OUT,exist_ok=True); pd.DataFrame(rows).to_csv(OUT+'/floods_silenced_'+kind+'.csv',index=False); pd.DataFrame(kept).to_csv(OUT+'/floods_kept_reporting_'+kind+'.csv',index=False); pd.DataFrame(info).to_csv(OUT+'/storm_coverage_'+kind+'.csv',index=False)
if __name__=='__main__': main(*sys.argv[1:5])
