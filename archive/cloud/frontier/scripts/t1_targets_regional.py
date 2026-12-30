# T1 and T1b on the three targets and the 2024-2026 regional quakes. Usage: python t1_targets_regional.py CACHE_DIR OUT_DIR
import sys,json,csv,os,numpy as np
from obspy import UTCDateTime as T
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from t1_detector import *
C,OUT=sys.argv[1:3]; F=C+'/f'; RU={'T1':json.load(open(OUT+'/t1_thresholds.json')),'T1b':json.load(open(OUT+'/t1b_thresholds.json'))}
TG={'T1_main':('26 Aug 2026 main','2026-08-26T02:52:10'),'T2_second':('26 Aug 2026 second','2026-08-26T06:00:35'),'T3_chamar':('10 Oct 2026','2026-10-10T22:37:40')}
rows=[]
for k,(nm,t) in TG.items():
    q=load(F,k); mode='both'
    if q is None: q=load(F,k,False); mode='Kakani alone'
    o=int(T(t).timestamp-q['t0']); i=slice(o,o+600); j=o+int(np.nanargmax(q['LK'][i])); r=dict(target=nm,stations=mode,slow_KKN_snr=round(float(np.nanmax(q['sLK'][i])),1),slow_EVN_snr=round(float(np.nanmax(q['sLE'][i])),1) if mode=='both' else '',fast_KKN_snr=round(float(np.nanmax(q['sHK'][i])),1),R_at_slow_peak=round(float(q['R'][j]),2))
    for n,P in RU.items(): A=[x-o for x in alarms(q,**P,start=o-60)]; r[n+'_alarm_s']=A[0] if A else 'missed'
    rows.append(r); print(r)
w=csv.DictWriter(open(OUT+'/t1_targets.csv','w',newline=''),rows[0].keys()); w.writeheader(); w.writerows(rows)
rr=[]
for r in csv.DictReader(open(C+'/regional.csv')):
    if r['time']<'2024' or r['time'][:16] in ('2026-08-26T02:52',): continue
    q=load(F,'R_'+r['id']); mode='both'
    if q is None or q['ok'][4500:5400].mean()<.9: q=load(F,'R_'+r['id'],False); mode='Kakani alone'
    if q is None or q['ok'][4500:5400].mean()<.9: continue
    x=dict(id=r['id'],time=r['time'][:19],mag=r['mag'],latitude=r['latitude'],longitude=r['longitude'],place=r['place'],stations=mode)
    for n,P in RU.items(): x[n+'_flagged']=len(alarms(q,**P,start=4440))>0
    x['slow_KKN_snr']=round(float(np.nanmax(q['sLK'][4500:5400])),1); rr.append(x)
w=csv.DictWriter(open(OUT+'/t1_regional_quakes.csv','w',newline=''),rr[0].keys()); w.writeheader(); w.writerows(rr)
for m in ('both','Kakani alone'):
    z=[x for x in rr if x['stations']==m]; print(m,len(z),{n:sum(x[n+'_flagged'] for x in z) for n in RU},[(x['time'],x['mag'],x['place'],x['slow_KKN_snr']) for x in z if x['T1b_flagged']])
