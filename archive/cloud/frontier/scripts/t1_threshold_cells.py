# Notebook cells as run, in order: thresholds of T1, then of T1b, then the exploratory T1c

# ---- next cell ----
import sys,os,csv,json,numpy as np
sys.path.insert(0,'frontier/scripts')
import importlib,t1_detector; importlib.reload(t1_detector); from t1_detector import *
C=os.environ['CS_WORKDIR']+'/.cache/fr'; F=C+'/f'
S,E=4500,5400
reg=[];nn=0
for r in csv.DictReader(open(C+'/regional.csv')):
    if r['time']>='2024': continue
    q=load(F,'R_'+r['id'])
    if q is None or q['ok'][S:E].mean()<.9: nn+=1; continue
    m=q['sHK'][S:E]>=3
    if m.any(): reg.append((np.nanmax(q['R'][S:E][m]),float(r['mag']),r['id']))
far=[];nf=0
import glob
for f in glob.glob(F+'/F_*_KKN.npz'):
    q=load(F,os.path.basename(f)[:-8])
    if q is None or q['ok'][S:].mean()<.9: nf+=1; continue
    i=S+int(np.nanargmax(q['LK'][S:])); far.append((q['R'][i],q['sLK'][i]))
Rr=np.array([x[0] for x in reg]); Rf=np.array([x[0] for x in far])
c,d=float(np.percentile(Rr,99)),float(np.percentile(Rf,1))
print('regional 2016-23 used',len(Rr),'no data/not usable',nn,'R percentiles 1,50,99,100',np.percentile(Rr,[1,50,99,100]).round(2))
print('distant used',len(Rf),'unusable',nf,'R percentiles 0,1,50,99',np.percentile(Rf,[0,1,50,99]).round(2),' SNR>10 only: 1st pct',np.percentile([x[0] for x in far if x[1]>10],1).round(2))
print('c',round(c,3),'d',round(d,3),'possible' if c<d else 'RULE FAILS c>=d')
print('largest regional',sorted(reg)[-5:])
U=sorted(f[:-8] for f in os.listdir(F) if f.startswith('U_') and f.endswith('_KKN.npz')); Q=[load(F,k) for k in U]; Q=[q for q in Q if q is not None]
live=sum(q['ok'][S:].sum() for q in Q)/86400; print('tuning days',len(Q),'live',round(live,1))
if c<d:
    for a in (3,4,5,6,8,10,15,20,30): print(a,sum(len(alarms(q,a,3,c,d)) for q in Q))

# ---- next cell ----
import datetime
now=datetime.datetime.now(datetime.UTC).strftime('%Y-%m-%d %H:%M UTC')
open('frontier/protocols.txt','a').write(f'''
T1 amendment, {now}, before any target or any test-period alarm was looked at. Reason: IO.EVN has many short gaps and NK.KKN has no open data in the early years.
1. c and d depend on Kakani alone, so they are set from every quake Kakani recorded, whether or not Everest did.
2. A second counts as live when the past 5 min (was 15) hold no gap and at least half (was 90 %) of the past 65 min is good; noise is the median of good seconds only.
3. Two modes are reported: both stations (the PASS mark applies to this) and Kakani alone with the same thresholds. The share of time each mode is live is reported.
''')
s=open('frontier/scripts/t1_detector.py').read()
a0=s.index('def noise'); a1=s.index('def alarms')
new='''def noise(q,good,step=30,a=3900,b=300):
    q=np.where(good,q,np.nan); out=np.full(len(q),np.nan)
    for i in range(a,len(q),step):
        w=q[i-a:i-b]; w=w[~np.isnan(w)]
        if len(w)>=(a-b)/2: out[i:i+step]=np.median(w)
    return out
def features(lp,hf,good,t0=0.):
    lp,hf=np.asarray(lp,float),np.asarray(hf,float); good=np.asarray(good,bool)
    L=cmax(lp,60); H=cmax(np.sqrt(np.maximum(np.nan_to_num(csum(hf,5)),0)/5),120)
    ok=csum(good.astype(float),300)>=299.5             # no gap in the past 5 min
    g=ok; nL,nH=noise(L,g),noise(H,g)
    return dict(t0=float(t0),L=L,H=H,nL=nL,nH=nH,ok=ok&np.isfinite(nL))
def quantities(fn):
    if not os.path.exists(fn): return None
    try: z=np.load(fn)
    except Exception: return None
    if 'none' in z.files: return None
    return features(z['lp'],z['hf'],z['good'],z['t0'])
def combine(k,e):
    """e None: Kakani alone"""
    n=len(k['L']) if e is None else min(len(k['L']),len(e['L'])); q={'t0':k['t0'],'LK':k['L'][:n],'HK':k['H'][:n]}
    with np.errstate(all='ignore'):
        q['sLK']=q['LK']/k['nL'][:n]; q['sHK']=q['HK']/k['nH'][:n]; q['R']=np.log10(q['LK']/q['HK'])
        q['sLE']=np.full(n,np.inf) if e is None else e['L'][:n]/e['nL'][:n]
    q['okK']=k['ok'][:n]; q['ok']=q['okK'] if e is None else q['okK']&e['ok'][:n]; return q
def load(F,key,both=True):
    k=quantities(f'{F}/{key}_KKN.npz'); e=quantities(f'{F}/{key}_EVN.npz') if both else None
    if k is None or (both and e is None): return None
    return combine(k,e)
'''
open('frontier/scripts/t1_detector.py','w').write(s[:a0]+new+s[a1:])
importlib.reload(t1_detector); from t1_detector import *
reg=[];nn=0
for r in csv.DictReader(open(C+'/regional.csv')):
    if r['time']>='2024': continue
    q=load(F,'R_'+r['id'],False)
    if q is None or q['ok'][S:E].mean()<.9: nn+=1; continue
    m=q['sHK'][S:E]>=3
    if m.any(): reg.append((np.nanmax(q['R'][S:E][m]),float(r['mag']),r['id'],r['time'][:10]))
far=[];nf=0
for f in glob.glob(F+'/F_*_KKN.npz'):
    q=load(F,os.path.basename(f)[:-8],False)
    if q is None or q['ok'][S:].mean()<.9: nf+=1; continue
    i=S+int(np.nanargmax(q['LK'][S:])); far.append((q['R'][i],q['sLK'][i]))
Rr=np.array([x[0] for x in reg]); Rf=np.array([x[0] for x in far])
c,d=float(np.percentile(Rr,99)),float(np.percentile(Rf,1))
print('regional used',len(Rr),'unusable',nn,np.percentile(Rr,[1,50,90,99,100]).round(2),'top',[(round(float(x[0]),2),)+x[1:] for x in sorted(reg)[-6:]])
print('distant used',len(Rf),'unusable',nf,np.percentile(Rf,[0,1,10,50,99]).round(2)); print('c',round(c,3),'d',round(d,3))
U=sorted(f[:-8] for f in os.listdir(F) if f.startswith('U_') and f.endswith('_KKN.npz'))
QB=[(k,load(F,k)) for k in U]; QB=[x for x in QB if x[1] is not None]; QK=[(k,load(F,k,False)) for k in U]; QK=[x for x in QK if x[1] is not None]
for nme,Q in (('both',QB),('Kakani alone',QK)):
    print(nme,'days',len(Q),'live days',round(sum(q['ok'][S:].sum() for _,q in Q)/86400,1))
    for a in (3,4,5,6,8,10,15,20,30): print(a,sum(len(alarms(q,a,3,c,d)) for _,q in Q),end=' | ')
    print()
from obspy import UTCDateTime as T
for k,q in QB:
    for i in alarms(q,3,3,c,d): print(T(q['t0']+i).strftime('%F %T'),'sLK',q['sLK'][i].round(1),'sLE',q['sLE'][i].round(1),'sHK',q['sHK'][i].round(1),'R',q['R'][i].round(2),'max sLK next 10min',np.nanmax(q['sLK'][i:i+600]).round(1),'LK nm/s',(q['LK'][i]*1e9).round(1))

# ---- next cell ----
now=datetime.datetime.now(datetime.UTC).strftime('%Y-%m-%d %H:%M UTC')
open('frontier/protocols.txt','a').write(f'''
T1 RESULT {now}: FAIL as written. The main collapse was not flagged: its ratio R reached 0.44 (0.28 at the slow-wave peak), below c = 0.57.
Signals were huge (95 times noise at Kakani, about 1,760 at Everest). c was set too high because it took the largest R of each past quake at any time,
including quakes too weak to make slow waves, where R only measures background swell.
T1b, SECOND RULE, POST HOC (written {now}, after seeing the three targets, so catching the main collapse is NOT evidence for it):
  alarm when LP_K/noise >= 10 AND LP_E/noise >= 10 AND HF_K/noise >= 10 AND R >= c2. The upper limit d is dropped: distant quakes shake little at 1-5 Hz.
  c2 = 99th percentile of the largest R reached by 2020-2023 regional quakes while all three signal limits hold (Kakani alone if Everest is missing).
  Fresh test data not yet opened: the continuous days 2025-01-01 to 2026-11-30, and planted copies of the main collapse at 1, 0.3, 0.1, 0.03, 0.01 of its size.
  Same marks: <= 12 false alarms a year; <= 2 % of 2024-2026 regional quakes flagged (these were already opened for T1, so this part is not blind).
''')
def Rbig(q,lo,hi,a=10,b=10):
    m=(q['sLK'][lo:hi]>=a)&(q['sLE'][lo:hi]>=a)&(q['sHK'][lo:hi]>=b)
    return (float(np.nanmax(q['R'][lo:hi][m])),int(m.sum())) if m.any() else None
tr=[];te=[]
for r in csv.DictReader(open(C+'/regional.csv')):
    q=load(F,'R_'+r['id']); 
    if q is None or q['ok'][S:E].mean()<.9: q=load(F,'R_'+r['id'],False)
    if q is None or q['ok'][S:E].mean()<.9: continue
    x=Rbig(q,S,E); 
    (tr if r['time']<'2024' else te).append((x[0] if x else np.nan,float(r['mag']),r['time'][:16],r['place']))
z=np.array([x[0] for x in tr]); ok=~np.isnan(z); print('past quakes',len(z),'with slow waves above limit',ok.sum(),'R pct 50,90,95,99,100',np.percentile(z[ok],[50,90,95,99,100]).round(2)); print(sorted([x for x in tr if x[0]==x[0]])[-8:])
fr=[]
for f in glob.glob(F+'/F_*_KKN.npz'):
    q=load(F,os.path.basename(f)[:-8],False)
    if q is None or q['ok'][S:].mean()<.9: continue
    fr.append(Rbig(q,S,len(q['R'])))
print('distant M6.5+ quakes',len(fr),'reaching all limits',sum(x is not None for x in fr),[round(x[0],2) for x in fr if x])
for k in TG:
    q=load(F,k) or load(F,k,False); print(k,Rbig(q,S,S+600))

# ---- next cell ----
h=[]
for f in glob.glob(F+'/F_*_KKN.npz'):
    q=load(F,os.path.basename(f)[:-8],False)
    if q is None or q['ok'][S:].mean()<.9: continue
    m=(q['sLK'][S:]>=10)&(q['sHK'][S:]>=10)&(q['R'][S:]>=0.02)
    if m.any(): h.append(np.nanmax(q['HK'][S:][m])*1e9)
h=np.array(h); print('distant quakes meeting ratio rule',len(h),'fast shaking nm/s pct 50,90,95,99,100',np.percentile(h,[50,90,95,99,100]).round(0))
for k in TG:
    q=load(F,k) or load(F,k,False); i=slice(S,S+600); print(k,'max fast nm/s',np.nanmax(q['HK'][i]*1e9).round(0),'at slow peak',(q['HK'][S+int(np.nanargmax(q['LK'][i]))]*1e9).round(0))
z=[]
for r in csv.DictReader(open(C+'/regional.csv')):
    q=load(F,'R_'+r['id'],False)
    if q is None or q['ok'][S:E].mean()<.9: continue
    z.append((float(r['mag']),np.nanmax(q['HK'][S:E])*1e9))
z=np.array(z); 
for lo,hi in ((4,4.5),(4.5,5),(5,5.5),(5.5,8)): m=(z[:,0]>=lo)&(z[:,0]<hi); print('regional M',lo,hi,m.sum(),'fast nm/s median',np.median(z[m,1]).round(0) if m.any() else '')
c2=round(float(np.percentile(np.array([x[0] for x in tr if x[0]==x[0]]),99)),3); h2=round(float(np.percentile(h,99)),0); print(c2,h2)

# ---- next cell ----
def trig(q,wait=120,a=10,start=4440,hold=1800,both=True):
    """first second slow waves pass a x noise (both stations), then wait; return (trigger, decision, R at slow peak, slow snr, fast snr, still growing)"""
    with np.errstate(all='ignore'): f=(q['sLK']>=a)&(q['sLE']>=a)&q['ok']
    f[:start]=False; out=[]; last=-10**9
    for i in np.flatnonzero(f):
        if i-last<hold: continue
        last=i; e=min(i+wait,len(q['R'])-1); w=slice(i,e+1); j=i+int(np.nanargmax(q['LK'][w])); lp=q['LK'][w]
        out.append((i,e,float(q['R'][j]),float(q['sLK'][j]),float(np.nanmax(q['sHK'][w])),float(q['LK'][e]/np.nanmax(lp))))
    return out
rowsc=[]
for r in csv.DictReader(open(C+'/regional.csv')):
    if r['time'][:16]=='2026-08-26T02:52': continue
    rowsc.append(('near',r['time'][:4],'R_'+r['id'],r['mag']))
for f in glob.glob(F+'/F_*_KKN.npz'): rowsc.append(('far','2020-23',os.path.basename(f)[:-8],''))
for wait in (90,120,180):
    res={'near':[],'far':[]}
    for k,y,key,m in rowsc:
        if k=='near' and y>='2024': continue
        q=load(F,key); 
        if q is None or q['ok'][S:S+900].mean()<.5: q=load(F,key,False)
        if q is None: continue
        t=trig(q,wait)
        if t: res[k].append((round(t[0][2],2),round(t[0][4]),round(t[0][5],2),m))
    n=sorted(x[0] for x in res['near']); fz=sorted(x[0] for x in res['far']); print(wait,'near',len(n),'max',n[-4:],'| far',len(fz),'min',fz[:14],'with fast>=10:',sorted(x[0] for x in res['far'] if x[1]>=10)[:12])
    for k in TG:
        q=load(F,k) or load(F,k,False); print('   ',k,[(a-S,b-S,round(c_,2),round(d_),round(e_),round(g_,2)) for a,b,c_,d_,e_,g_ in trig(q,wait)][:2])

# ---- next cell ----
import io,math
cat=requests.get('https://earthquake.usgs.gov/fdsnws/event/1/query?format=csv&eventtype=earthquake&minmagnitude=5.0&starttime=2024-12-31&endtime=2026-12-01&orderby=time-asc',timeout=180).text
def degd(a,b,c_,d_): p=math.pi/180; x=math.sin((c_-a)*p/2)**2+math.cos(a*p)*math.cos(c_*p)*math.sin((d_-b)*p/2)**2; return 2*math.degrees(math.asin(math.sqrt(x)))
CAT=[]
for r in csv.DictReader(io.StringIO(cat)):
    de=degd(27.8,85.28,float(r['latitude']),float(r['longitude'])); CAT.append((T(r['time']).timestamp+60*float(np.interp(de,[0,5,10,20,30,40,50,60,70,80,90,100,120,180],[0,1.3,2.4,4.6,6.2,7.6,8.9,10.1,11.2,12.2,13.0,13.8,18.9,20.2])),float(r['mag']),de,r['place']))
def expl(t,mmin): return any(m>=(mmin if de>12 else 5.0) and p-90<=t<=p+3600 for p,m,de,_ in CAT)
EV=[T(t).timestamp for t in TG.values()]
from scipy.stats import chi2
for both in (True,False):
    n=n1=0; live=0; left=[]
    for f in sorted(os.listdir(F)):
        if not(f.startswith('V_') and f.endswith('_KKN.npz')): continue
        q=load(F,f[:-8],both)
        if q is None: continue
        live+=q['ok'][4500:].sum()/86400
        for a,b,R_,s_,h_,g_ in trig(q,90,start=4500):
            if h_>=10 and R_>=-0.2:
                t=q['t0']+a
                if min(abs(t-e) for e in EV)<3600: continue
                n+=1
                if not expl(t,5.5): n1+=1; left.append((str(T(t))[:19],round(R_,2),round(s_),round(h_)))
    y=live/365.25; ci=lambda n:(round(chi2.ppf(.025,2*n)/2/y,1) if n else 0,round(chi2.ppf(.975,2*n+2)/2/y,1))
    print('both' if both else 'Kakani alone','live days',round(live,1),'all',n,round(n/y,1),ci(n),'| after list check',n1,round(n1/y,1),ci(n1)); print(left[:12])
nr=0;fl=0
for r in csv.DictReader(open(C+'/regional.csv')):
    if r['time']<'2024' or r['time'][:16]=='2026-08-26T02:52': continue
    q=load(F,'R_'+r['id']) 
    if q is None or q['ok'][S:S+900].mean()<.5: q=load(F,'R_'+r['id'],False)
    if q is None or q['ok'][S:S+900].mean()<.5: continue
    nr+=1; fl+=any(h>=10 and R_>=-0.2 for a,b,R_,s_,h,g_ in trig(q,90))
print('nearby quakes 2024-26',nr,'flagged',fl)