# Which of Rule C's conditions fails at each missed collapse. Run from results/. Writes notquake/rulec_misses.csv
import sys; sys.path.insert(0,'notquake/scripts')
exec(open('notquake/scripts/nq_rulec.py').read().split("\nif __name__")[0])
P=pickle.load(open(C+'/picks.pkl','rb')); Z=pd.read_csv('notquake/rulec_cases.csv').set_index('case')
def go(r):
    p=P[r.case]
    if p['near'] is None: return None
    s=p['near'][0]; t=U(r.time_utc); a=t-4500; ok,g,_=response(s,t); d=get(s['dc'],'dataselect',dict(network=s['net'],station=s['sta'],location=s['loc'] or '--',channel=s['cha'],starttime=str(a)[:23],endtime=str(t+1800)[:23]),timeout=240)
    with tempfile.NamedTemporaryFile(dir='/tmp',suffix='.mseed') as h: h.write(d); h.flush(); t0,sr,x=S4.load(h.name)
    f=S4.features(x,sr,g); bl,bs=DET.background(f['lp1'],f['bad']),DET.background(f['sp'],f['bad']); lp,sp=f['lp1'],f['sp']; i0=int(round(t.timestamp-t0.timestamp)); w=slice(i0-int(max(60,r.time_error_s)),i0+181)
    with np.errstate(all='ignore'):
        up=(sp>=3*bs)&~f['bad']; on=np.flatnonzero(up&~np.r_[False,up[:-1]]); on=[i for i in on if w.start-120<=i<w.stop]; busy=np.cumsum(np.r_[0,(up|(lp>=10*bl))]); first=[i for i in on if i>=300 and busy[i]-busy[i-300]==0]
        slow=float(np.nanmax(lp[w]/bl[w])); fast=float(np.nanmax(sp[w]/bs[w])); hot=(lp[w]>=20*bl[w]); rr=np.log10(np.maximum.accumulate(lp[w])/np.maximum.accumulate(sp[w])); best=float(np.nanmax(rr[hot])) if hot.any() else np.nan
    if Z.loc[r.case,'rulec']==Z.loc[r.case,'rulec']: why='caught'
    elif Z.loc[r.case,'rulec_note']=='vetoed': why='veto (fast 5-10 Hz shaking rose less than 10 times)'
    elif slow<20: why='slow waves below 20 times background'
    elif not on: why='no jump in 1-5 Hz shaking'
    elif not first: why='not quiet in the 5 minutes before'
    elif not best>=-.25: why='ratio too low'
    else: why='slow waves came later than 120 s after the start, or before it'
    return dict(case=r.case,place=r.place,volume=r.volume_Mm3,near_km=s['km'],slow_rise=round(slow,1),fast_rise=round(fast,1),starts=len(on),clean_starts=len(first),best_ratio=round(best,2),why=why)
with cf.ThreadPoolExecutor(5) as ex: O=pd.DataFrame([x for x in ex.map(go,list(X.itertuples())) if x])
O.to_csv('notquake/rulec_misses.csv',index=False)
