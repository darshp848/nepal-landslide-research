"""(a) pre-registered: planted run-ups at scored stations, frozen rule; (b) AFTER LOOKING: every grid setting x 3 bands on scored cases and control years"""
import sys, json, pickle, numpy as np, pandas as pd
sys.path.insert(0,'./work/runup/code'); import lib as L, tune as T
import fastlib; fastlib.install()
from scipy.signal import butter
from multiprocessing import Pool
FS=L.FS;HR=L.HR; TF={'KKN':'2026-08-26T02:52:10','NUUG':'2017-06-17T23:39:00','LAUCH':'2025-05-28T13:24:00','R32K':'2025-08-10T13:26:00'}
BANDS={'2-8':(2,8),'1.2-4':(1.2,4),'4-9':(4,9)}; R=json.load(open('./work/runup/frozen_rule.json')); FR=[tuple(R[k]) for k in('similar','counts','shaking')]
def job(a):
    s,band,what=a; L.SOS=butter(4,BANDS[band],'band',fs=FS,output='sos'); L._TM.clear(); tf=pd.Timestamp(TF[s]); d0=tf.normalize(); D=pd.Timedelta
    if what=='case': x,t0=L.load(s,d0-D(days=45),d0+D(days=1),end=tf)
    else: k=int(what[1]); x,t0=L.load(s,d0-D(days=365*(k+1)),d0-D(days=365*k))
    y,bad=L.filt(x); ends=[]
    if what[0]=='p':
        q=float(what[3:]); y,ends=T.plant(y,bad,L.detect(y,bad,10),q,seed=int(q*1000)+sum(map(ord,s)))
    if what=='case': ends=[len(y)]
    E={t:L.detect(y,bad,t) for t in T.TONS}; m=L.shaking(y,bad); yrs=(~bad).sum()/FS/86400/365.25
    g=lambda al:(len(al),sum(L.success(al,t) for t in ends))
    if what[0]=='p': r=[g(T.al_sim(E,FR[0])),g(T.al_cnt(E,FR[1])),g(T.al_shk(m,FR[2]))]
    else: r=([g(T.al_sim(E,p)) for p in T.SIM],[g(T.al_cnt(E,p)) for p in T.CNT],[g(T.al_shk(m,p)) for p in T.SHK])
    print(s,band,what,'yrs %.2f'%yrs,'planted',len(ends),r if what[0]=='p' else '',flush=True); return s,band,what,yrs,len(ends),r
if __name__=='__main__':
    J=[(s,'2-8',f'p2q{q}') for q in(3,5,10,20) for s in TF] if sys.argv[1]=='plant' else [(s,sys.argv[2],w) for s in TF for w in('case','y1','y2','y3')]
    with Pool(int(sys.argv[3]) if len(sys.argv)>3 else 2) as po: out=po.map(job,J,chunksize=1)
    pickle.dump(out,open(f'./work/runup/res/sweep_{"_".join(sys.argv[1:3])}.pkl','wb')); print('DONE')
