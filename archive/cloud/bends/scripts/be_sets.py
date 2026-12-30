"""The 600 made-up slides of the main test (same seed, so the same noise) judged with exactly the channels used for each real slide."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from be_paper import *
g=Grid(FN); Q=Quake(); Z=pickle.load(open(C+"/lib.pkl","rb")); X=pickle.load(open(C+"/events.pkl","rb")); P=pickle.load(open(C+"/paper.pkl","rb")); Ns=Noise(); v2=Z["valley"][Z["valley"]<2]; S2=Z["S"][:v2.size*len(VERS)]; rng=np.random.default_rng(77); E=Z["E"]["main"]
G,_=make(g,E,Q,NAMES); d,sg=noisy(G,Ns,rng,NAMES); o={}; print("same slides and noise as the main test:",np.allclose(sg,P["sg"]))
for n,x in X.items(): M,_=judge(d,sg,E["off"],S2,x["comp"],v2.size); o[tuple(x["comp"])]=M; ok=v2[M.argmin(1)]==P["true"][:,None]; print(n,x["comp"],"right valley",ok.mean(0).round(3),flush=True)
print("check against the main test's KKN+SHL run",np.abs(o[(0,1,6,7,8)]-P["R"]["KKN up+north, SHL (no EVN)"][0]).max()); pickle.dump(o,open(C+"/sets.pkl","wb")); print("DONE")
