# T4b: second rule slid over whole days. Usage: python t4b_days.py REP_CACHE OUT_DIR
import sys,os,csv,json,numpy as np,obspy
from multiprocessing import Pool
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from t4_repeaters import *
C,OUT=sys.argv[1:3]; S0=np.load(C+'/target_stack.npy')
def day(d):
    f=f'{C}/d/{d}.ms'; o=dict(day=d,windows=0,true_windows=0,alarms=0,max_N=0,max_target_matches=0,first_true='',N_at_alarm='',share_at_alarm='')
    if not os.path.exists(f) or os.path.getsize(f)<1e6: return o
    st=obspy.read(f); t0=obspy.UTCDateTime(d)-9*3600; fs=round(st[0].stats.sampling_rate); n=33*3600
    ok=np.zeros(n,bool)
    for t in st: a=int(t.stats.starttime-t0); ok[max(a,0):max(int(t.stats.endtime-t0),0)]=True
    st.merge(fill_value=0); st.trim(t0,t0+n,pad=True,fill_value=0); f2=f'{C}/d/tmp_{d}.ms'; st.write(f2,format='MSEED'); x=prep(f2,BAND); os.remove(f2)
    last=-99
    for k,e in enumerate(range(32400,n+1,1800)):
        if ok[e-32400:e].mean()<0.9: continue
        w=x[(e-32400)*FS:e*FS]
        if len(w)<32000*FS: continue
        o['windows']+=1; b=blind(w)
        if b is None: continue
        N=b['n']-b['rev']; sh=float(np.mean(b['t']>=21600)) if b['n'] else 0; o['max_N']=max(o['max_N'],N); m=len(count(match(w,S0),H)); o['max_target_matches']=max(o['max_target_matches'],m)
        if N>=20 and sh>=0.5:
            o['true_windows']+=1
            if k-last>1: o['alarms']+=1
            if not o['first_true']: o.update(first_true=str(t0+e)[:16],N_at_alarm=N,share_at_alarm=round(sh,2))
            last=k
    return o
if __name__=='__main__':
    D=open(C+'/d/days.txt').read().split()
    with Pool(2) as p: R=p.map(day,D,chunksize=1)
    w=csv.DictWriter(open(OUT+'/t4b_days.csv','w',newline=''),R[0].keys()); w.writeheader(); w.writerows(R)
    from scipy.stats import chi2
    U=[r for r in R if r['windows']]; W=sum(r['windows'] for r in U); y=W*0.5/8766; n=sum(r['alarms'] for r in U)
    lo=chi2.ppf(.025,2*n)/2/y if n else 0; hi=chi2.ppf(.975,2*n+2)/2/y
    print('days usable',len(U),'windows',W,'watch days',round(W/48,1),'alarms',n,'per year',round(n/y,1),'95%',round(lo,1),round(hi,1),'PASS' if n/y<=12 else 'FAIL')
    for r in U:
        if r['alarms']: print(r)
    print('target stack: largest number of matches in any 9 h window',max(r['max_target_matches'] for r in U))
    json.dump(dict(days=len(U),windows=W,watch_days=W/48,alarms=n,per_year=n/y,lo=float(lo),hi=float(hi),max_target=max(r['max_target_matches'] for r in U)),open(OUT+'/t4b_summary.json','w'),indent=1)
