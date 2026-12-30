"""Part A: phasors of the uphill-flagged pixels, every unit and look, sign turned round. pt_run.py's own functions; no plants."""
import sys,pickle; sys.path.insert(0,'./work/fc/pt'); sys.path.insert(0,'./work/fc/code'); import numpy as np,fc_core as F,pt_run as T; from fc_core import m
def main(bn):
    b=[x for x in F.BLOCKS if x[0]==bn][0]; G,ids=F.grid(); y0,y1,x0,x1=F.ext(b); g=G[y0:y1,x0:x1]; W=F.wc(); O=pickle.load(open(f'{F.P}out/{bn}.pkl','rb')); res=[]
    for t,f,mask in F.pieces(b,G):
        L=f'{t}_{f[5:10]}'
        if L not in O['info']: continue
        fl=np.any([O['flag']['all','up',L][me] for me in ('S1','S2')],0)
        if not (fl&(g>0)).any(): print(bn,L,'no uphill pixel',flush=True); continue
        R=F.region(f,b,mask,W); ps,w2,c2=T.extra(f,b,mask); pairs=R.pairs+ps; c=np.concatenate([R.c,c2]); w=np.concatenate([R.w,w2]); us=np.unique(g[fl&(g>0)]); Zs=[[] for _ in us]; Ws=[[] for _ in us]; ys=[np.nonzero(fl&(g==u)) for u in us]
        for i in range(0,len(pairs),60):
            fa,wt,*_=F.reference(R,w[i:i+60],c[i:i+60])
            for j,(yy,xx) in enumerate(ys): a=wt[:,yy,xx]; Zs[j].append((a*np.exp(-1j*fa[:,yy,xx])).sum(1)); Ws[j].append(a.sum(1))          # -1j: sign turned round
        ab=abs(R.sens); out=dict(block=bn,track=t,frame=f,L=L,pairs=pairs,up=[(int(u)-1,np.concatenate(Zs[j]).astype('c8'),np.concatenate(Ws[j]).astype('f4'),len(ys[j][0]),float(ab[ys[j]].mean()),float(R.coh[ys[j]].mean())) for j,u in enumerate(us)]); res.append(out); print(bn,L,'units with uphill pixels',len(us),flush=True); del R,w,c
    pickle.dump(res,open(f'{F.P}tt/up_{bn}.pkl','wb')); print(bn,'DONE',flush=True)
main(sys.argv[1])
