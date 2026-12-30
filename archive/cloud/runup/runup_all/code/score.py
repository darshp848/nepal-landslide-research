"""Replay frozen rules in time order. usage: score.py NAME ... ; reads frozen_rule.json; writes ev/<name>_<block>.npz, res/<name>.pkl"""
import sys, json, os, pickle, numpy as np, pandas as pd
sys.path.insert(0,'./work/runup/code'); import lib as L, tune as T, fetch as F
R=json.load(open('./work/runup/frozen_rule.json')); FS=L.FS; HR=L.HR; D1=24*HR
S,C,H=tuple(R['similar']),tuple(R['counts']),tuple(R['shaking'])
CASES={'KKN':[('Langtang','2026-08-26T02:52:10',45),('Chamar','2026-10-10T22:37:40',44)],'NUUG':[('Nuugaatsiaq','2017-06-17T23:39:00',45)],'R32K':[('Tracy Arm','2025-08-10T13:26:00',45)],
 'S32K':[('Tracy Arm (S32K)','2025-08-10T13:26:00',45)],'LAUCH':[('Blatten','2025-05-28T13:24:00',45)],'VDL':[('Piz Cengalo','2017-08-23T07:30:00',45)]}
def raw(y,bad):
    """all decision times of each rule before the 24 h hold, plus events"""
    es=L.detect(y,bad,S[0]); ec=es if C[0]==S[0] else L.detect(y,bad,C[0]); m=L.shaking(y,bad)
    old=L.dedupe; L.dedupe=lambda t,hold=0:np.asarray(t)      # keep every decision here
    a=(L.rule(es['i']+200,es['nm'][:,S[1]],S[2],S[3],S[4],S[5]),L.rule(ec['i']+200,L.plaincounts(ec),C[1],C[2],C[3],C[4]),L.shkalerts(m,*H)); L.dedupe=old
    return a,es,m
def rising(es,K):
    N=es['nm'][:,S[1]]; ok=N[:,K-1]>=1
    for k in range(K-1): ok&=N[:,k]>N[:,k+1]
    return np.where(ok,N[:,0],0)
if __name__=='__main__':
  os.makedirs('./work/runup/ev',exist_ok=True); os.makedirs('./work/runup/res',exist_ok=True)
  for name in sys.argv[1:]:
    tf0=pd.Timestamp(CASES[name][0][1]).normalize(); origin=tf0-pd.Timedelta(days=365*4); out=dict(origin=origin,ctrl=[[],[],[]],badsec=[],sc_t=[],sc_v=[],med=[])
    for k in (3,2,1):   # oldest first
        a=tf0-pd.Timedelta(days=365*(k+1)); b=tf0-pd.Timedelta(days=365*k); w=10 if k<3 else 0
        x,t0=L.load(name,a-pd.Timedelta(days=w),b); y,bad=L.filt(x); al,es,m=raw(y,bad); o=int((a-origin).total_seconds()*FS); c=w*D1
        for j in range(3): out['ctrl'][j].append(al[j][al[j]>=c]-c+o)
        s=es['i']>=c; rs=rising(es,S[3]); out['sc_t'].append(es['i'][s]+200-c+o); out['sc_v'].append(rs[s]); out['badsec'].append(bad[c::FS].copy()); out['med'].append(m[w*144:])
        np.savez_compressed(f'./work/runup/ev/{name}_y{k}.npz',i=es['i'][s]-c+o,r=es['r'][s],a=es['a'][s],n=es['nm'][s][:,S[1]].astype(np.int16))
        print(name,'year',k,a.date(),b.date(),'data %.3f'%(1-bad[c:].mean()),'events',int(s.sum()),flush=True); del x,y,bad,es
    for q in ('badsec','sc_t','sc_v','med'): out[q]=np.concatenate(out[q])
    out['ctrl']=[L.dedupe(np.concatenate(v)) for v in out['ctrl']]
    out['years']=(~out['badsec']).sum()/86400/365.25; out['case']={}
    for cn,tf,pre in CASES[name]:
        tf=pd.Timestamp(tf); a=tf.normalize()-pd.Timedelta(days=pre); x,t0=L.load(name,a,tf.normalize()+pd.Timedelta(days=1),end=tf); y,bad=L.filt(x); al,es,m=raw(y,bad)
        n=len(y); al=[L.dedupe(v) for v in al]; rs=rising(es,S[3]); w=(es['i']+200>n-24*HR)&(es['i']+200<=n-HR)
        out['case'][cn]=dict(tf=tf,start=a,alerts_h_before=[[round((n-v)/HR,2) for v in z] for z in al],caught=[L.success(z,n) for z in al],score=int(rs[w].max()) if w.any() else 0,
            data24=float(1-bad[-24*HR:].mean()),data45=float(1-bad.mean()),ev_h=(n-es['i'])/HR,ev_a=es['a'],ev_n=es['nm'][:,S[1]],med=m)
        np.savez_compressed(f'./work/runup/ev/{name}_case_{cn.split()[0]}.npz',i=es['i'],r=es['r'],a=es['a'],n=es['nm'][:,S[1]].astype(np.int16),nsamp=n)
        print(cn,out['case'][cn]['alerts_h_before'],out['case'][cn]['caught'],flush=True); del x,y
    pickle.dump(out,open(f'./work/runup/res/{name}.pkl','wb')); print(name,'control yrs %.2f'%out['years'],'alerts sim/count/shake',[len(v) for v in out['ctrl']],flush=True)
