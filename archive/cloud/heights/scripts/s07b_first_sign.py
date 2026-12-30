"""Step 7 as run: the frozen s07_first_sign.py with one change, that a case usable for the slide sign only (glba_61) is included too. For each case that shows a sign, when does it first show? Same first strip, every later strip before the failure that is 350 days or more on
and within 90 days of season, same like slopes, same scoring. Writes tables/first_sign.csv"""
from measure import *
from score import *
from s03_controls import failures_near
from s05_measure import footprints
import pandas as pd
S=parts('sites'); K=parts('controls'); C=json.load(open(WORK+'candidates.json')); U={s['id']:s for c in C for s in c['strips']}
A=pd.read_csv(RES+'tables/cases.csv').query("status=='measured' or shift_state=='seen and moving'"); H=A[(A.height_state=='seen and moving')|(A.shift_state=='seen and moving')]
rows=[]
for id in H.case:
    d=S[id]; p=d['pair']; T=pickle.load(open(WORK+f'terrain/{id}.pkl','rb')); src=wkt.loads(d['src']); F,codes,o=footprints(id,d,K); scar=codes[int(np.flatnonzero(o==0)[0])]
    excl=failures_near(C,src.centroid,T['z'].shape,T)|mask(src.buffer(200),T['tr'],T['z'].shape); first=None
    L=sorted((U[i]['date'],i) for i in d['strips_ok'] if i!=p['id1'] and U[i]['date']<=p['t2'])
    for t,i in L:
        dt=(pd.Timestamp(t)-pd.Timestamp(p['t1'])).days; a=abs(pd.Timestamp(t).dayofyear-pd.Timestamp(p['t1']).dayofyear); a=min(a,365-a)
        if dt<350 or (a>90 and i!=p['id2']): continue
        try:
            q=dict(p,s2=U[i]['url']); pr=Pair(q,T,excl,raw=None if first is None else (first,read_strip(U[i]['url'],b_))); first=pr.raw[0]; b_=pr.b
            if pr.align() is None: raise RuntimeError('alignment failed')
            R=[dict(code=c,h=pr.heights(g),d=pr.slide(g,z)) for c,(g,z) in zip(codes,F)]; J,n=judge(R,'height'); D,m=judge(R,'shift'); r=[x for x in R if x['code']==scar][0]
            rows.append(dict(case=id,first_strip=p['t1'],later_strip=t,years_before_failure=round((pd.Timestamp(d['absent'])-pd.Timestamp(t)).days/365.25,2),upper_change_m=r['h']['up'],lower_change_m=r['h']['low'],height_state=J[scar]['state'] if n-1>=MIN_LIKE else 'not measurable',height_p=J[scar]['p'],downslope_shift_m=r['d'].get('down'),shift_state=D[scar]['state'] if m-1>=MIN_LIKE_SHIFT else 'not measurable',shift_p=D[scar]['p'],like_seen=n-1,used_in_test=i==p['id2']))
        except Exception as e: rows.append(dict(case=id,first_strip=p['t1'],later_strip=t,height_state='failed '+repr(e)[:60]))
        print(id,t,flush=True); pd.DataFrame(rows).round(3).to_csv(RES+'tables/first_sign.csv',index=False)
print('DONE')
