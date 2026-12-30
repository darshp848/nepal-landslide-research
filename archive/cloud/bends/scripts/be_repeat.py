"""A second, independent set of 600 slides (new places, motions, noise), and the station set of October 2026. Library unchanged."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from be_paper import *
g=Grid(FN); Q=Quake(); rng=np.random.default_rng(909); Z=pickle.load(open(C+"/lib.pkl","rb")); Ns=Noise(); val=Z["valley"]; two=val<2; S2=Z["S"][np.repeat(two,len(VERS))]; nr=int(two.sum()); A,B,O=start_cells(g)
E=slides(g,np.concatenate([rng.choice(A,NE),rng.choice(B,NE)]),rng); true=np.repeat([0,1],NE); G,info=make(g,E,Q,NAMES); d,sg=noisy(G,Ns,rng,NAMES); R={}
for n,c in {"main: KKN up+north, EVN, SHL":[0,1,3,4,5,6,7,8],"October set: KKN three comp., SHL":[0,1,2,6,7,8],"August set without EVN: KKN up+north, SHL":[0,1,6,7,8]}.items():
    M,a=judge(d,sg,E["off"],S2,c,nr); ok=val[two][M.argmin(1)]==true[:,None]; R[n]=(M,a); print(n,[f"{x:.3f}" for x in ok.mean(0)],"CI180",[round(float(x),3) for x in wilson(ok[:,3].sum(),len(ok))],flush=True)
pickle.dump(dict(R=R,E=E,info=info,true=true),open(C+"/repeat.pkl","wb"),protocol=4); print("DONE")
