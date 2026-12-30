"""Final comparison on development plantings; writes frozen.json (chosen detector, thresholds) and table2."""
import sys,glob,os,pickle,json,numpy as np,pandas as pd; sys.path.insert(0,'./work/work/scripts'); import fm_lib as fm
C='./work/work/cache/sim2'; W=dict(L121=('devL','121D_06267_131313','20231115',(28.288,85.527,5)),S135=('devS','135D_05819_131313','20221031',None),L019=('devL','019D_06217_131313','20231115',(28.288,85.527,5)),L085=('devL','085A_06253_131313','20231115',(28.288,85.527,5)),M095=('devM','095D_04389_131313','20211010',None))
DET=['D1','D2','D3','D4','D5s','D5','D5n','D6','D6b','F_D2','F_D6','F_D6b','Br','Bt','eBr','eBt']
NAME=dict(D1='phase-gradient stack',D2='local fringe rate',D3='loop-closure misfit',D4='coherence lost only in long pairs',D5s='coherence hole (one season)',D5='coherence hole, new this year',D5n='same, scaled by control noise',D6='block phase offset, steady speed',D6b='block phase offset, any speed',F_D2='fringe rate + new hole',F_D6='block offset + new hole',F_D6b='any offset + new hole',Br='standard, published unwrapping (rate)',Bt='standard, published unwrapping (rate/error)',eBr='standard, our unwrapping (rate)',eBt='standard, our unwrapping (rate/error)')
tags=[t for t in W if os.path.exists(f'{C}/{t}_b.pkl')]
def load(tags):
    peaks={d:{} for d in DET}; area={}; R=[]; wins={}
    for t in tags:
        j=W[t]; w=fm.Win(j[0],j[1],j[2],blank=j[3],prev=False); wins[t]=w; area[t]=w.el.sum()*w.area
        for sfx in ('','_b'):
            if not os.path.exists(f'{C}/{t}{sfx}.pkl'): continue
            b=pickle.load(open(f'{C}/{t}{sfx}.pkl.base','rb'))['base']; r=pd.DataFrame(pickle.load(open(f'{C}/{t}{sfx}.pkl','rb'))); r['tag']=t; r['newlib']=sfx=='_b'; R.append(r)
            for d in DET:
                if d in b and t not in peaks[d]: s=b[d]; peaks[d][t]=np.array([s[i,j] for i,j in fm.finds(w,s,-50)])
    return peaks,area,pd.concat(R,ignore_index=True),wins
def thr(peaks,area,d,rate=1.):
    v=np.sort(np.concatenate(list(peaks[d].values())))[::-1]; A=sum(area[t] for t in peaks[d]); return float(v[int(rate*A/100)])+1e-6
if __name__=='__main__':
    peaks,area,R,wins=load(tags); TH={d:thr(peaks,area,d) for d in DET}; print({t:round(a) for t,a in area.items()},'total',round(sum(area.values())))
    for d in DET:
        for k in (d,d+'_0'):
            if k not in R: R[k]=np.nan
        R['h_'+d]=np.where(R[d].isna(),np.nan,R[d]>=TH[d]); R['n_'+d]=np.where(R[d].isna(),np.nan,R[d+'_0']>=TH[d])
    M=R[(R.A>=.25)&(R.v>=.5)]; T=pd.DataFrame(dict(name=NAME,threshold=TH,plants=M[DET].notna().sum(),recall=M.groupby(['A','v'])[['h_'+d for d in DET]].mean().mean().rename(lambda x:x[2:]),recall_same_place_unplanted=M[['n_'+d for d in DET]].mean().rename(lambda x:x[2:]),recall_newly_fast=M[~M.prev][['h_'+d for d in DET]].mean().rename(lambda x:x[2:]),recall_fast_both_years=M[M.prev][['h_'+d for d in DET]].mean().rename(lambda x:x[2:]))).loc[DET]
    for t in area: T['finds100_'+t]=[ (peaks[d][t]>=TH[d]).sum()/area[t]*100 if t in peaks[d] else np.nan for d in DET]
    print('plants',len(R),'in choice',len(M)); print(T.drop(columns='name').round(3).to_string()); T.round(3).to_csv('./work/work/table2_dev.csv')
    for a in (.1,.25,.5,1,2): print('A',a); print(R[R.A==a].groupby('v')[['h_'+d for d in ('D1','D2','D5','D5n','D6','D6b','F_D2','F_D6','F_D6b','eBr','eBt')]].mean().round(2).to_string())
    print('by profile'); print(M.groupby('prof')[['h_'+d for d in DET]].mean().round(2).to_string())
    R.to_pickle(C+'/dev_rows.pkl'); json.dump(TH,open(C+'/dev_thr.json','w'))
