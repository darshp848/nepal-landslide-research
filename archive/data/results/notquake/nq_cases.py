# Step 3: every sealed case, near and second station by distance and gaps, frozen rules. Run from results/.
import os,sys,json,pickle,concurrent.futures as cf,numpy as np,pandas as pd
sys.path.insert(0,'notquake/scripts')
from nq_fetch import *; import t1_detector as T
X=pd.read_csv('notquake/cases_sealed.csv'); X=X[X.status=='count']; R={r['case']:r for r in json.load(open(C+'/case_stations.json'))}
RU=json.load(open('notquake/rules_frozen.json'))
def rule(name): r=RU[name]; return r['a'],r['b'],r['c'],r['d']
def tofeat(f): return T.features(f['lp'],f['hf'],f['good'],float(f['t0']))
def do(r):
    st=[dict(s,km=round(km(r.lat,r.lon,s['lat'],s['lon']),1)) for s in R[r.case]['stations']]
    try: n,s,log=pick(st,r.time_utc)
    except Exception as e: return r.case,None,None,['error '+repr(e)[:80]]
    return r.case,n,s,log
if __name__=='__main__':
    P={}
    with cf.ThreadPoolExecutor(8) as ex:
        for c,n,s,log in ex.map(do,list(X.itertuples())):
            P[c]=dict(near=n,sec=s,log=log); r=X[X.case==c].iloc[0]
            print(c,r.place[:28],'| near',n and (n[0]['net']+'.'+n[0]['sta'],n[0]['km'],n[0]['cha']),'| second',s and (s[0]['net']+'.'+s[0]['sta'],s[0]['km']),'| tried',len(log),flush=True)
    pickle.dump(P,open(C+'/picks.pkl','wb'))
