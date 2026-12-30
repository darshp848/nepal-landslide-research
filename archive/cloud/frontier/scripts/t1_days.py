# T1 and T1b on the continuous test days, with planted copies. Usage: python t1_days.py CACHE_DIR OUT_DIR
import sys,json,csv,os,io,math,numpy as np,requests
from obspy import UTCDateTime as T
from scipy.stats import chi2
from multiprocessing import Pool
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from t1_detector import *
C,OUT=sys.argv[1:3]; F=C+'/f'
R1=json.load(open(OUT+'/t1_thresholds.json')); R2=json.load(open(OUT+'/t1b_thresholds.json')); RU={'T1':R1,'T1b':R2}
EV=[T(t).timestamp for t in ('2026-08-26T02:52:10','2026-08-26T06:00:35','2026-10-10T22:37:40')]
k0,e0=[{k:v for k,v in np.load(f'{F}/T1_main_{s}.npz').items()} for s in ('KKN','EVN')]
o=int(EV[0]-float(k0['t0'])); m=620; sg=slice(o-20,o-20+m)
def day(key):
    EF=f'{F}/{key}_EVN.npz'; g=[np.load(f'{F}/{key}_KKN.npz'),np.load(EF) if os.path.exists(EF) else None]; out=dict(key=key,fa=[],live={},inj=[],asked=os.path.exists(EF))
    kn='none' in g[0].files; en=g[1] is None or 'none' in g[1].files
    if kn: return out
    k=features(g[0]['lp'],g[0]['hf'],g[0]['good'],g[0]['t0']); e=None if en else features(g[1]['lp'],g[1]['hf'],g[1]['good'])
    for mode,ee in (('both',e),('Kakani alone',None)):
        if mode=='both' and e is None: continue
        q=combine(k,ee); out['live'][mode]=float(q['ok'][4500:].sum())
        for r,P in RU.items():
            for i in alarms(q,**P):
                t=q['t0']+i
                if min(abs(t-x) for x in EV)<3600: continue
                j=min(i+600,len(q['R'])); out['fa'].append(dict(rule=r,mode=mode,time=str(T(t))[:19],t=t,LP_KKN_snr=round(float(q['sLK'][i]),1),LP_EVN_snr=round(float(q['sLE'][i]),1),HF_KKN_snr=round(float(q['sHK'][i]),1),R=round(float(q['R'][i]),2)))
    if e is None: return out
    q=combine(k,e); rng=np.random.default_rng(int(key[2:].replace('-',''))); n=len(q['ok'])
    good=np.flatnonzero(q['ok'][5000:n-1300])+5000
    if len(good)<100: return out
    for _ in range(3):
        p=int(rng.choice(good)); 
        if not q['ok'][p:p+m].all(): continue
        for s in (1,.3,.1,.03,.01):
            z=[]
            for g0,gg in ((k0,g[0]),(e0,g[1])):
                w=slice(p-4500,p+900); lp=gg['lp'][w].astype(float); hf=gg['hf'][w].astype(float); u=slice(4500,4500+m)
                lp[u]=np.hypot(lp[u],s*g0['lp'][sg]); hf[u]+=s*s*g0['hf'][sg]; z.append(features(lp,hf,gg['good'][w]))
            qq=combine(*z); qq['ok'][:]=True
            for r,P in RU.items(): A=alarms(qq,**P,start=4480); out['inj'].append((r,s,A[0]-4520 if A else None))
    return out
if __name__=='__main__':
    keys=sorted(k[:-8] for k in os.listdir(F) if k.startswith('V_') and k.endswith('_KKN.npz'))
    with Pool(2) as p: D=p.map(day,keys,chunksize=4)
    cat=requests.get('https://earthquake.usgs.gov/fdsnws/event/1/query?format=csv&eventtype=earthquake&minmagnitude=5.5&starttime=2024-12-31&endtime=2026-12-01&orderby=time-asc',timeout=180).text
    Q=[(T(r['time']).timestamp,float(r['latitude']),float(r['longitude']),r['mag'],r['place']) for r in csv.DictReader(io.StringIO(cat))]
    def deg(a,b,c,d): p=math.pi/180; x=math.sin((c-a)*p/2)**2+math.cos(a*p)*math.cos(c*p)*math.sin((d-b)*p/2)**2; return 2*math.degrees(math.asin(math.sqrt(x)))
    Q=[q+(q[0]+60*float(np.interp(deg(27.8,85.28,q[1],q[2]),[0,5,10,20,30,40,50,60,70,80,90,100,120,180],[0,1.3,2.4,4.6,6.2,7.6,8.9,10.1,11.2,12.2,13.0,13.8,18.9,20.2])) ,) for q in Q]
    def why(t):
        z=[q for q in Q if q[5]-90<=t<=q[5]+3600]
        return (lambda q:f'M{q[3]} {q[4]}')(max(z,key=lambda q:float(q[3]))) if z else ''
    S={}; fa=[dict(x,quake=why(x['t'])) for d in D for x in d['fa']]
    iv=sorted((q[5]-90,q[5]+3600) for q in Q); cov=0; last=0
    for a,b in iv: cov+=max(0,b-max(a,last)); last=max(last,b)
    print('days',len(D),'share of time within the strike-out hour',round(cov/(700*86400),3))
    S['strike_out_time_share']=cov/(700*86400); S['days']=len(D)
    for mode in ('both','Kakani alone'):
        live=sum(d['live'].get(mode,0) for d in D)/86400; nd=sum(d['asked'] for d in D) if mode=='both' else len(D)
        for r in RU:
            for what,sel in (('all',lambda x:True),('after strike-out',lambda x:not x['quake'])):
                n=sum(x['rule']==r and x['mode']==mode and sel(x) for x in fa); y=live/365.25
                lo=chi2.ppf(.025,2*n)/2/y if n else 0; hi=chi2.ppf(.975,2*n+2)/2/y
                S[f'{r}|{mode}|{what}']=dict(live_days=round(live,1),days_asked=nd,share_live=round(live/nd,3),n=n,per_year=round(n/y,1),lo=round(lo,1),hi=round(hi,1)); print(r,mode,what,S[f'{r}|{mode}|{what}'])
    for x in fa:
        if x['mode']=='both' and x['rule']=='T1b': print({k:v for k,v in x.items() if k!='t'})
    w=csv.DictWriter(open(OUT+'/t1_false_alarms.csv','w',newline=''),['rule','mode','time','LP_KKN_snr','LP_EVN_snr','HF_KKN_snr','R','quake'],extrasaction='ignore'); w.writeheader(); w.writerows(fa)
    pl=[]
    for r in RU:
        for s in (1,.3,.1,.03,.01):
            z=[x[2] for d in D for x in d['inj'] if x[0]==r and x[1]==s]; c=[v for v in z if v is not None]
            pl.append(dict(rule=r,size=s,planted=len(z),caught=len(c),share=round(len(c)/max(len(z),1),3),median_alarm_s=np.median(c) if c else '')); print(pl[-1])
    w=csv.DictWriter(open(OUT+'/t1_planted.csv','w',newline=''),pl[0].keys()); w.writeheader(); w.writerows(pl)
    json.dump(S,open(OUT+'/t1_summary.json','w'),indent=1)
