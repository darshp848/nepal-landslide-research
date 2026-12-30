"""Two conditional sensitivity experiments. Only generator and evaluator know the clock of failure."""
import sim2 as sm
import json,numpy as np,pandas as pd
from numba import njit,prange
RATES=[.003,.013,.037,.18,3.9]
TRAIN=2500
TEST=2500
FAIL=1400
# inclusive lower bound for C. Also include fixed record factor.
GRID=np.unique(np.r_[0.,np.geomspace(.001,1.e4,200),1.,1.5,2.,3.,np.inf])
@njit(cache=True)
def slower(P,ep,pu,st):
    tf=P[7]
    if not np.any((ep[:,4]>=7)&(ep[:,4]<=tf-90)):return False
    v=sm.disp(P,ep,pu,st,tf-7)-sm.disp(P,ep,pu,st,tf-14)
    for t in range(7,int(tf-90)+1):
        if sm.disp(P,ep,pu,st,t)-sm.disp(P,ep,pu,st,t-7)>v:return True
    return False
@njit(cache=True)
def detector(x,grid):
    # Complete 365-day years, 12 seasonal bins. Save alarm starts only.
    v=np.full(len(x),np.nan);g=v.copy()
    for t in range(7,len(x)):
        v[t]=(x[t]-x[t-7])/7
        largest=max(x[t-6:t+1]-x[t-7:t])
        g[t]=min(v[t],v[t]-largest/7)
    months=(np.arange(len(x))%365)*12//365
    med=np.zeros(12)
    for m in range(12):
        med[m]=(.5*np.median(v[7:365][months[7:365]==m])+.5*np.median(v[365:730][months[365:730]==m]))
    last=np.full((3,len(grid)),-100)
    count=np.zeros_like(last)
    starts=np.zeros((3,len(grid),14),np.int32)
    peak=0.;exposure=0
    for t in range(7,len(x)):
        if t>=97:peak=max(peak,g[t-90])
        if t<730:continue
        u=med[months[t]]
        if u<=0 or peak<=0:continue
        exposure+=1
        r=g[t]/u
        if r<=0:continue
        for j in range(3):
            if j!=0 and r<3:continue
            s=r if j==0 else (g[t]/peak if j==1 else g[t])
            for k in range(len(grid)):
                if s<grid[k] or (j!=0 and s==grid[k]):break
                if t-last[j,k]>30:
                    starts[j,k,count[j,k]]=t
                    count[j,k]+=1
                last[j,k]=t
    return starts,count,exposure
@njit(cache=True,parallel=True)
def block(n,kind,seed,pr,sigma,delay,grid):
    results=np.zeros((n,3,len(grid),3))
    meta=np.zeros((n,4))
    for i in prange(n):
        tries=0
        while True:
            P,ep,pu,st=sm.draw_slope(seed,i+tries*n,kind>0,pr)
            tries+=1
            if kind!=2 or slower(P,ep,pu,st):break
        # Observe only at valid times. The generator, not the monitor, ends the stream.
        stop=int(np.ceil(P[7])) if kind else int(pr[sm.TEND])
        x=np.empty(stop);rng=np.array([sm.key(seed,i,np.uint64(123))])
        for t in range(stop):
            x[t]=sm.disp(P,ep,pu,st,t)+sigma*sm.gau(rng)/np.sqrt(2.)
        starts,count,exp=detector(x,grid)
        meta[i]=np.array([exp/365.,tries,len(ep),(1. if kind==2 else 0.)])
        for j in range(3):
            for k in range(len(grid)):
                if not kind:results[i,j,k,0]=count[j,k]
                else:
                    best=0.
                    for a in range(count[j,k]):
                        lead=P[7]-starts[j,k,a]-delay
                        if 1<=lead<=90:best=max(best,lead)
                    results[i,j,k,0]=(1. if best>=1 else 0.)
                    results[i,j,k,1]=(1. if best>=7 else 0.)
                    results[i,j,k,2]=best
    return results,meta
def bracket(y,target):
    a=np.where(y<=target+1e-12)[0];b=np.where(y>=target-1e-12)[0]
    l=a[np.argmax(y[a])] if len(a) else np.argmin(y)
    h=b[np.argmin(y[b])] if len(b) else np.argmax(y)
    return l,h,np.clip((target-y[l])/(y[h]-y[l]),0,1) if y[h]>y[l] else 0.
def main():
    cfg=json.load(open('packet/settings_sim2.json'))
    bank={};details=[]
    for r in RATES:
        print('simulation rate',r,flush=True)
        c=sm.compile_cfg(cfg,'base',{'episode_rate_per_yr':r})
        for key,n,kind in [('training',TRAIN,0),('validation',TEST,0),('a',FAIL,1),('b',FAIL,2)]:
            z,meta=block(n,kind,sm.h64(cfg['seed'],key,r),c['pr'],c['g_sen'][1],c['g_lat'],GRID)
            details.append(dict(rate=r,population=key,n=n,draws=meta[:,1].sum(),mean_eligible_years=meta[:,0].mean(),mean_episodes_generated=meta[:,2].mean()))
            bank[r,key]=z if kind else z.mean(axis=0)[:,:,0]/meta[:,0].mean()
    out=[];gains=[];curve=[]
    for r in RATES[:-1]:
        for frac in [.2,.05,.5]:
            wt=[1-frac,frac];rates=[r,3.9]
            def combo(key):return sum(w*bank[u,key] for w,u in zip(wt,rates))
            train=combo('training');val=combo('validation')
            common=min(.1,min(train.max(axis=1)))
            opt=[]
            for j,name in enumerate(['C','B','F']):
                a,b,w=bracket(train[j],common)
                opt.append((name,j,a,b,w))
                for k,q in enumerate(GRID):
                    curve.append(dict(rate=r,restless=frac,rule=name,k=q,train=train[j,k],validation=val[j,k]))
            for name,j,q in [('B1.5',1,1.5),('A',0,3.)]:
                k=np.searchsorted(GRID,q);opt.append((name,j,k,k,0.))
            for case in ['a','b']:
                values={}
                for name,j,a,b,w in opt:
                    def blend(y):return (1-w)*y[j,a]+w*y[j,b]
                    est=[(1-w)*bank[u,case][:,j,a]+w*bank[u,case][:,j,b] for u in rates]
                    values[name]=est
                    mean=sum(t*x.mean(axis=0) for t,x in zip(wt,est))
                    out.append(dict(rate=r,restless=frac,case=case,rule=name,common_target=common,
                         k_low_rate=GRID[a],k_high_rate=GRID[b],prob_high=w,train_far=blend(train),validation_far=blend(val),
                         p1=mean[0],p7=mean[1],mean_lead_zero_miss=mean[2]))
                for rival in ['C','F']:
                    dif=[x-y for x,y in zip(values['B'],values[rival])]
                    delta=sum(t*x.mean(axis=0) for t,x in zip(wt,dif))
                    se=np.sqrt(sum(t*t*x.var(axis=0,ddof=1)/FAIL for t,x in zip(wt,dif)))
                    gains.append(dict(rate=r,restless=frac,case=case,contrast='B minus '+rival,target=common,
                                      gain1=delta[0],mcse1=se[0],gain7=delta[1],mcse7=se[1],days=delta[2],mcse_days=se[2]))
    for name,t in [('simulation',out),('sim_counts',details),('sim_gain',gains),('sim_curves',curve)]:pd.DataFrame(t).to_csv(name+'.csv',index=False)
if __name__=='__main__':main()
