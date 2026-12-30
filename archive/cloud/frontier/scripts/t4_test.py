# T4 test. Usage: python t4_test.py REP_CACHE OUT_DIR
import sys,os,csv,glob,json,numpy as np,obspy
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from t4_repeaters import *
C,OUT=sys.argv[1:3]
def night(k):
    f=f'{C}/{k}.ms'
    if not os.path.exists(f) or os.path.getsize(f)<5e5: return None
    st=obspy.read(f); live=sum(t.stats.npts*t.stats.delta for t in st)/32400
    return (prep(f,BAND),live) if live>0.9 else None
def rule2(t,n,end=32400): return n>=20 and np.mean(t>=end-10800)>=0.5
tgt=blind(night('TARGET')[0]); s0=tgt['stack']; rows=[]
def row(k,x):
    b=blind(x)
    if b is None: b=dict(n=0,rev=0,t=np.array([]),npick=0,seed=0)
    N=b['n']-b['rev']; m0=count(match(x,s0),H)
    return dict(window=k,matches=b['n'],chance=b['rev'],N=N,last3h_share=round(float(np.mean(b['t']>=21600)),2) if b['n'] else 0,bursts=b['npick'],rule2=rule2(b['t'],N),target_stack_matches=len(m0),noise_nm_s=round(float(np.median(np.abs(x)))*1.4826,2)),b
X={}
for l in csv.reader(open(C+'/jobs.csv')):
    z=night(l[0])
    if z is None: continue
    r,b=row(l[0],z[0]); rows.append(r)
    if l[0][0]=='N': X[l[0]]=z[0].astype('f4') if len(X)<60 else None
w=csv.DictWriter(open(OUT+'/t4_nights.csv','w',newline=''),rows[0].keys()); w.writeheader(); w.writerows(rows)
T0=[r for r in rows if r['window']=='TARGET'][0]; CH=[r for r in rows if r['window']=='CHAMAR']; N=[r for r in rows if r['window'][0]=='N']
v=np.array([r['N'] for r in N]); k=int((v>=T0['N']).sum()); n=len(v)
from scipy.stats import beta
hi=beta.ppf(.975,k+1,n-k) if k<n else 1
print('target',T0); print('Chamar',CH)
print('control nights used',n,'N percentiles 50,90,95,99,max',np.percentile(v,[50,90,95,99,100]).round(1))
print('nights with family >= target:',k,f'{k/n:.3f} (95% upper {hi:.3f})','PASS' if k/n<=.01 else 'FAIL')
k2=sum(r['rule2'] for r in N); print('nights meeting second rule:',k2,f'{k2/n:.3f}', 'nights with N>=20:',int((v>=20).sum()))
m=np.array([r['target_stack_matches'] for r in N]); print('target stack on control nights: median',np.median(m),'max',m.max(),'nights >=10',int((m>=10).sum()),'>=20',int((m>=20).sum()))
print('largest controls',sorted(N,key=lambda r:-r['N'])[:12])
# planted copies: real median amplitude of target matches
x0=night('TARGET')[0]; tt=(tgt['t']*FS).astype(int); amp=np.median([np.linalg.norm(x0[i:i+len(s0)]-x0[i:i+len(s0)].mean()) for i in tt]); u=(s0-s0.mean())/np.linalg.norm(s0-s0.mean()); rng=np.random.default_rng(3); pl=[]
noise=[np.median([np.linalg.norm(x0[i:i+len(s0)]) for i in rng.integers(0,len(x0)-600,500)])][0]; sig=np.sqrt(max(amp**2-noise**2,0)); print('window norm at matches',round(amp,1),'ordinary',round(noise,1),'signal',round(sig,1))
for f in (.5,1,2):
    c=0;tot=0;big=0;nn=0
    for k_,x in list(X.items())[:60]:
        if x is None: continue
        y=x.astype(float).copy(); p=np.sort(rng.choice(len(y)//600-2,30,replace=False)*600+300)
        for i in p: y[i:i+len(u)]+=f*sig*u
        b=blind(y); q=(b['t']*FS).astype(int) if b else np.array([]); c+=sum(np.any(np.abs(q-i)<50) for i in p); tot+=30; big+=(b is not None and b['n']-b['rev']>=20); nn+=1
    pl.append(dict(size=f,nights=nn,planted=tot,caught=c,share=round(c/tot,3),nights_with_family_of_20=big)); print(pl[-1])
w=csv.DictWriter(open(OUT+'/t4_planted.csv','w',newline=''),pl[0].keys()); w.writeheader(); w.writerows(pl)
# sliding 9 h window, past data only
from obspy import UTCDateTime as T
sl=[]
for ev,days in (('main',['2026-08-22','2026-08-23','2026-08-24','2026-08-25','2026-08-26']),('10 Oct',['2026-10-09','2026-10-10'])):
    st=obspy.Stream()
    for d in days: st+=obspy.read(f'{C}/D_{d}.ms')
    st.merge(fill_value=0); a,b=st[0].stats.starttime,st[0].stats.endtime
    end=T('2026-08-26T02:47:10') if ev=='main' else T('2026-10-10T22:32:40')
    ends=[]; e=end
    while e-32400>=a: ends.append(e); e-=1800
    for e in ends[::-1]:
        f=C+'/tmp_slide.ms'; st.slice(e-32400,e).write(f,format='MSEED'); x=prep(f,BAND); r,_=row(str(e)[:16],x); r['event']=ev; r['hours_before']=round((end+300-e)/3600,2); sl.append(r)
w=csv.DictWriter(open(OUT+'/t4_sliding.csv','w',newline=''),sl[0].keys()); w.writeheader(); w.writerows(sl)
for ev in ('main','10 Oct'):
    F_=[(r['hours_before'],r['N']) for r in sl if r['event']==ev and r['rule2']]; print(ev,'windows',sum(r['event']==ev for r in sl),'second rule true at hours before:',F_)
    print('   N by window',[(r['hours_before'],r['N'],r['last3h_share'],r['target_stack_matches']) for r in sl if r['event']==ev][-24:])
json.dump(dict(target_N=int(T0['N']),controls=n,exceed=k,upper=float(hi),rule2_nights=int(k2),ge20=int((v>=20).sum()),median=float(np.median(v)),maxv=int(v.max())),open(OUT+'/t4_summary.json','w'),indent=1)
