"""Set each detector's threshold to 1 find per 100 km2 on unplanted development windows and compare planted recall."""
import sys,glob,pickle,json,numpy as np,pandas as pd; sys.path.insert(0,'./work/work/scripts'); import fm_lib as fm
from sites import SITES
def geomwin(tag):
    j={'L121':('devL','121D_06267_131313','20231115',(28.288,85.527,5)),'S135':('devS','135D_05819_131313','20221031',None),'L019':('devL','019D_06217_131313','20231115',(28.288,85.527,5)),'L085':('devL','085A_06253_131313','20231115',(28.288,85.527,5)),'M095':('devM','095D_04389_131313','20211010',None)}[tag]
    return fm.Win(j[0],j[1],j[2],blank=j[3],prev=False)
tags=[t for t in ('L121','S135','L019','L085','M095') if glob.glob(f'./work/work/cache/sim/{t}.pkl')]
DET=['D1','D2','D3','D4','D5s','D5','D6','D6b','Br','Bt','eBr','eBt']; peaks={d:[] for d in DET}; area=0; per={}
R=pd.concat([pd.DataFrame(pickle.load(open(f'./work/work/cache/sim/{t}.pkl','rb'))) for t in tags])
for d in DET:
    for k in (d,d+'_0'):
        if k not in R: R[k]=np.nan
B={}
for t in tags:
    w=geomwin(t); b=pickle.load(open(f'./work/work/cache/sim/{t}.pkl.base','rb')); a=w.el.sum()*w.area; area+=a; B[t]=(w,b); per[t]={}
    for d in DET:
        if d in b['base']: s=b['base'][d]; v=np.sort([s[i,j] for i,j in fm.finds(w,s,-50)])[::-1]; peaks[d]+=list(v); per[t][d]=(a,v)
def thr(d,rate=1.): v=np.sort(peaks[d])[::-1]; return float(v[int(round(rate*area/100))])
if __name__=='__main__':
    TH={d:thr(d) for d in DET}; print('eligible km2',round(area),{t:round(per[t]['D1'][0]) for t in tags}); print({k:round(v,3) for k,v in TH.items()})
    print('finds per 100 km2 by window'); print(pd.DataFrame({d:{t:(per[t][d][1]>=TH[d]).sum()/per[t][d][0]*100 for t in tags if d in per[t]} for d in DET}).T.round(2).to_string())
    for d in DET: R['h_'+d]=np.where(R[d].isna(),np.nan,R[d]>=TH[d]); R['n_'+d]=np.where(R[d].isna(),np.nan,R[d+'_0']>=TH[d])
    M=R[(R.A>=.25)&(R.v>=.5)]; print('plants',len(R),'for the choice',len(M)); g=M.groupby(['A','v'])
    print(pd.DataFrame({'recall':[g['h_'+d].mean().mean() for d in DET],'chance':[M['n_'+d].mean() for d in DET],'newly fast':[M[~M.prev]['h_'+d].mean() for d in DET],'fast both years':[M[M.prev]['h_'+d].mean() for d in DET]},index=DET).round(3).to_string())
    for a in (.25,1,2): print('A',a); print(R[R.A==a].groupby('v')[['h_'+d for d in DET]].mean().round(2).to_string())
