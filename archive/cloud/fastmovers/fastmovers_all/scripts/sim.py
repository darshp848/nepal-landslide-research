
"""Plant known motion in real pairs of one window and score every detector. Usage: sim.py name frame T blank(0/1) nreal nunw seed outfile"""
import sys,os,time,pickle,numpy as np; sys.path.insert(0,'./work/work/scripts'); import fm_lib as fm
from contextlib import redirect_stdout
name,f,T,bl,nreal,nunw,seed,out=sys.argv[1:9]; nreal,nunw,seed=int(nreal),int(nunw),int(seed); sr=float(sys.argv[9]) if len(sys.argv)>9 else .1
import json; blank=tuple(json.loads(bl)) if bl!='0' else None
w=fm.Win(name,f,T,blank=blank); A_=[.1,.25,.5,1,2]; V=[.1,.25,.5,1,2,5,10]; ND=['D1','D2','D3','D4','D5','D5s','D5n','D6','D6b','F_D2','F_D6','F_D6b']
def unw(S,idx=None): return np.stack([fm.unwrap(S['z'][i],S['rho'][i]) for i in range(len(w.dt))])
rng=np.random.default_rng(seed); base=fm.scores(w); b0=fm.prep(w); rows=[]; un0=None
if nunw: b0['un']=un0=unw(b0); e=fm.scores(w,b0,which=['B']); base['eBr'],base['eBt']=e['Br'],e['Bt']; base['auxe']=e['aux']
pickle.dump(dict(base=base,el=w.el,un0=un0),open(out+'.base','wb'))
ce=np.argwhere(w.el); combos=[(a,v,p) for a in A_ for v in V for p in ('block','bowl')]; rng.shuffle(combos); k=0; t0=time.time()
for r in range(nreal):
    items=[]; tries=0
    while len(items)<16 and tries<4000:
        tries+=1; cy,cx=ce[rng.integers(len(ce))]
        if cy<22 or cx<22 or cy>w.H-23 or cx>w.W-23 or any(np.hypot((cy-i[0])*w.py,(cx-i[1])*w.px)<3500 for i in items): continue
        a,v,p=combos[k%len(combos)]
        ys,xs,s,_,_=fm.shape_patch(w,cy,cx,float(a),p,osf=1)
        if (w.el[ys,xs]&(s>.25)).sum()<.5*(s>.25).sum(): continue     # at least half of the slope must be usable ground
        items.append((int(cy),int(cx),float(a),float(v),str(p))); k+=1
    pv=bool(r%2); S,foot=fm.plant(w,items,rng,sr=sr,prev_too=pv); sc=fm.scores(w,S,which=ND); H={d:(fm.hit(w,sc[d],foot),fm.hit(w,base[d],foot)) for d in ND if d in sc}
    if r<nunw:
        S['un']=unw(S); e=fm.scores(w,S,which=['B']); 
        for d in ('Br','Bt'): H['e'+d]=(fm.hit(w,e[d],foot),fm.hit(w,base['e'+d],foot))
    for i,it in enumerate(items): rows.append(dict(win=w.id,cy=it[0],cx=it[1],A=it[2],v=it[3],prof=it[4],prev=pv,sr=sr,**{d:H[d][0][i] for d in H},**{d+'_0':H[d][1][i] for d in H}))
    pickle.dump(rows,open(out,'wb')); print(w.id,r,len(rows),round(time.time()-t0),flush=True)
