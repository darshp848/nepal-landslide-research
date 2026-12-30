"""Runs the frozen model after checking its hashes; prints the numbers used in lastmile.md. python3 run_analysis.py"""
import hashlib, pathlib, sys, numpy as np, pandas as pd
from scipy.stats import spearmanr
H=pathlib.Path(__file__).resolve().parent
for l in (H/"FROZEN_SHA256.txt").read_text().splitlines()[1:]:
    h,f=l.split(); assert hashlib.sha256((H/f).read_bytes()).hexdigest()==h,f
sys.path.insert(0,str(H)); import lastmile_model as M
def summ(S,names):
    o=S[:,:6]; s=np.sort(o,1); best=o.argmax(1); clear=(s[:,-1]-s[:,-2])>0.001
    return pd.DataFrame([dict(option=n,median=np.median(S[:,i])*100,lo=np.percentile(S[:,i],5)*100,hi=np.percentile(S[:,i],95)*100,first=(((best==i)&clear).mean()*100 if i<6 else np.nan)) for i,n in enumerate(names)]).round(1)
if __name__=="__main__":
    R=M.run(); U=M.run(n=1500,override={"T4":[110,130],"T5":[115,150],"T6":[150,250]})
    summ(R["S"],R["names"]).to_csv(H/"lastmile_results.csv",index=False); summ(U["S"],U["names"]).to_csv(H/"lastmile_results_unu_timing.csv",index=False)
    print(summ(R["S"],R["names"]).to_string()); print("UNU timing"); print(summ(U["S"],U["names"]).to_string())
    for n,q in (("main",R),("UNU",U)):
        s=q["steps"]; print(n,"steps a-e %",(np.percentile(s,[5,50,95],axis=0)*100).round(1).tolist(),"a+b",(np.percentile(s[:,0]+s[:,1],[5,50,95])*100).round(1))
    S=R["S"][:,:6]; d=S[:,0]-S[:,1:].max(1); s=np.sort(S,1); clear=(s[:,-1]-s[:,-2])>.001; first=(S.argmax(1)==0)&clear
    print("alarm first without tie rule %",round((S.argmax(1)==0).mean()*100,1))
    for k,r in sorted([(k,spearmanr(R["X"][:,i],d)[0]) for i,k in enumerate(R["keys"])],key=lambda t:-abs(t[1]))[:10]:
        v=R["X"][:,R["keys"].index(k)]; a,b=np.quantile(v,[1/3,2/3]); print(f"{k:18s} {r:+.2f} alarm first, low/high third: {first[v<=a].mean()*100:.0f}/{first[v>=b].mean()*100:.0f} %")
    placed=(1538-63)+466; print("placed with a source:",placed,"of 4027 =",round(100*placed/4027,1),"%")
    for nuw in (813,657):
        o=(3915-623)-(1538-17)-nuw; print("other districts:",o,"; placed if shared out by the September list:",round(100*(placed+o*1836/(1836+1051))/4027,1),"%")
