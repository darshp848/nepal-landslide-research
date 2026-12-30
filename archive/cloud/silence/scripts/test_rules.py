"""Made-up data only: does the code ring when it should?"""
import importlib.util,os,numpy as np
s=importlib.util.spec_from_file_location('r',os.path.join(os.path.dirname(os.path.abspath(__file__)),'03_rules.py'));r=importlib.util.module_from_spec(s);s.loader.exec_module(r)
T=28800000.; runs=[(T,T+14*1440)]
def g(off,stop=None,back=None,rise=False):
    o=np.arange(T+off,T+14*1440,60.); rec=o+12; st=np.full(len(o),1.)
    k=np.ones(len(o),bool)
    if stop is not None: k&=~((rec>stop)&(rec<(back or 1e12)))
    if rise: st[(o>stop-400)&(o<=stop)]=1+np.arange(((o>stop-400)&(o<=stop)).sum())*.3
    return r.arrivals(rec[k],o[k],st[k])
X=T+5000
u=g(0,X,X+600); d=g(10,X+60,X+900); base=g(10)
U=r.silences(*u,runs); assert len(U)==1 and U[0]['I']==60 and len(r.silences(*base,runs))==0
assert abs(U[0]['alarm']-(u[0][U[0]['i']]+130))<1e-6
D_=r.silences(*d,runs); assert len(r.pair_rings(U,D_,20))==1                     # one hour for 20 km: 5.6 m/s
far=r.silences(*g(10,X+400,X+2000),runs); assert len(r.pair_rings(U,far,20))==0   # nearly seven hours later: no front
early=r.silences(*g(10,X-300,X+900),runs); assert len(r.pair_rings(U,early,20))==0 # lower one first
one=r.silences(*g(0,X,X+61),runs); assert len(one)==0                             # a single lost packet is no silence
z=g(0,X,X+600,rise=True); s_=r.silences(*z,runs)[0]; assert r.rising(*z,s_['i']) and not r.rising(*u,U[0]['i']); assert r.rise72(z[1],z[2],s_['i'])>1
assert len(r.merge(U+D_))==1; op=r.silences(*g(0,X),runs); assert len(op)==1 and np.isnan(op[0]['end'])
assert abs(r.exposure([base[0]],runs)-14*1440)<=120
print('all tests pass')
