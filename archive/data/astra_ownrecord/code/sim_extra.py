"""Supplement. Use both independent nonfailure samples for a larger empirical .10 calibration, disjoint from simulated collapses. Add zero high-rate weight."""
from sim_run import *
def extra():
    cfg=json.load(open('packet/settings_sim2.json'))
    bank={};res=[]
    for r in RATES:
        c=sm.compile_cfg(cfg,'base',{'episode_rate_per_yr':r})
        for key,n,kind in [('training',TRAIN,0),('validation',TEST,0),('a',FAIL,1),('b',FAIL,2)]:
            z,m=block(n,kind,sm.h64(cfg['seed'],key,r),c['pr'],c['g_sen'][1],c['g_lat'],GRID)
            bank[r,key]=z.mean(axis=0) if kind else z.sum(axis=0)[:,:,0]/m[:,0].sum()
    for r in RATES[:-1]:
        for f in [.2,.05,.5,0.]:
            def get(k):return (1-f)*bank[r,k]+f*bank[3.9,k]
            cal=(get('training')+get('validation'))/2
            target=min(.1,min(cal.max(axis=1)))
            for k in ['a','b']:
                est=get(k)
                for j,rule in enumerate(['C','B','F']):
                    a,b,w=bracket(cal[j],target)
                    value=(1-w)*est[j,a]+w*est[j,b]
                    res.append(dict(rate=r,restless=f,case=k,rule=rule,threshold1=GRID[a],threshold2=GRID[b],weight2=w,
                         calibration=(1-w)*cal[j,a]+w*cal[j,b],p1=value[0],p7=value[1],days=value[2]))
    z=pd.DataFrame(res)
    for col in ['p1','p7','days']:
        z['B_minus_rule_'+col]=z.groupby(['rate','restless','case'])[col].transform(lambda a:a.iloc[1])-z[col]
    z.to_csv('sim_extra.csv',index=False)
if __name__=='__main__':extra()
