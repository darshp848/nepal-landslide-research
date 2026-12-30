# Rule C, unchanged, on the same records. Run from results/.
import sys,ast,tempfile; sys.path.insert(0,'notquake/scripts')
exec(open('notquake/scripts/nq_days.py').read().split("\nif __name__")[0])
sys.path.insert(0,'notquake/rulec')
import s4_features as S4, detector as DET
from obspy import read,Stream
_src=open('notquake/rulec/b3_veto.py').read(); _f=next(n for n in ast.parse(_src).body if isinstance(n,ast.FunctionDef) and n.name=='measure'); _m=ast.get_source_segment(_src,_f)
FILT=S4.FILT0=getattr(S4,'FILT0',S4.filt)      # their own filter, also when this file is run twice in one session
S4.filt=lambda x,sr,a,b,n=2: FILT(x,sr,a,min(b,.499*sr),n)      # only matters at 20 samples a second, for their 2-10 Hz event list, which Rule C does not use; the veto below keeps the original filter
def veto(st,on,al):
    """their measure(), word for word; only day_seg is given the record in hand"""
    ns=dict(np=np,filt=FILT,day_seg=lambda a,b:Stream([p for p in st.slice(U(a),U(b)).copy() if p.stats.npts>1])); exec(_m,ns)
    try: return float(ns['measure'](on,al))
    except ValueError: return float('nan')                                           # 5-10 Hz does not exist at 20 samples a second
def rulec(s,a,b,t):
    a,b=U(a),U(b); k=f"C_{s['net']}_{s['sta']}_{s['loc']}_{s['cha']}_{s['dc']}_{a.strftime('%Y%m%dT%H%M%S')}_{int(b-a)}"; fn=f'{F}/{k}.json'
    if os.path.exists(fn): return json.load(open(fn))
    ok,g,_=response(s,t)
    d=get(s['dc'],'dataselect',dict(network=s['net'],station=s['sta'],location=s['loc'] or '--',channel=s['cha'],starttime=str(a)[:23],endtime=str(b)[:23]),timeout=240)
    if not d or len(d)<512 or not ok: return None
    with tempfile.NamedTemporaryFile(dir='/tmp',suffix='.mseed') as h: h.write(d); h.flush(); t0,sr,x=S4.load(h.name)
    f=S4.features(x,sr,g); bl,bs=DET.background(f['lp1'],f['bad']),DET.background(f['sp'],f['bad']); T0=t0.timestamp
    live=~f['bad']&np.isfinite(bl)&np.isfinite(bs)&(bl>0)&(bs>0); st=read(io.BytesIO(d)); out=[]
    for al,on,r,lr in DET.detect(f['lp1'],f['sp'],f['bad'],bl,bs,20,3,-.25,120,details=True):
        v=veto(st,T0+on,T0+al); out.append(dict(onset=T0+on,alarm=T0+al,ratio=float(r),slow=float(lr),hf_rise=None if v!=v else round(v,2),kept=not v<10,issued=max(T0+al,T0+on+40)))
    n=len(f['lp1'])//3600; hr=[[float(np.median(z[i*3600:(i+1)*3600])) if (~f['bad'][i*3600:(i+1)*3600]).sum()>1800 else None for i in range(n)] for z in (f['lp1'],f['sp'])]
    i0=int(max(0,round(float(t)-T0))); o=dict(t0=T0,sr=float(sr),alarms=out,live_s=int(live[i0:].sum()),hours_lp=hr[0],hours_sp=hr[1]); json.dump(o,open(fn,'w')); return o
def cases_c():
    P=pickle.load(open(C+'/picks.pkl','rb')); rows=[]
    def go(r):
        p=P[r.case]
        if p['near'] is None: return None
        t=U(r.time_utc); o=rulec(p['near'][0],t-4500,t+1800,t.timestamp)
        if o is None: return dict(case=r.case,rulec_note='no record')
        e=max(60,r.time_error_s); w=[x for x in o['alarms'] if -e<=x['alarm']-t.timestamp<=600]; k=[x for x in w if x['kept']]
        z=dict(case=r.case,sr=o['sr'],rulec_noveto=round(w[0]['alarm']-t.timestamp) if w else None,rulec=round(k[0]['issued']-t.timestamp) if k else None,rulec_hf=w[0]['hf_rise'] if w else None,rulec_note='' if k else ('vetoed' if w else 'no alarm'))
        q=quakes(t-5400,t+1200); s=p['near'][0]; j=struck(k[0]['issued'],q,s['lat'],s['lon']) if k else None; z['rulec_struck']=None if j is None else f'M{j.mag} {j.place}'; return z
    with cf.ThreadPoolExecutor(6) as ex: rows=[x for x in ex.map(go,list(X.itertuples())) if x]
    return pd.DataFrame(rows)
if __name__=='__main__':
    Z=cases_c(); Z.to_csv('notquake/rulec_cases.csv',index=False)
