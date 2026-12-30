"""One frame per satellite track (overlapping frames of one track repeat the same acquisitions): the S5-passing frame with most pairs before the cut-off. Writes 'use' into geom/<id>.json; lists S5 results."""
import json,os; from g2_geom import C,F,PR,D,days
import datetime as dt
R=json.load(open(F+'work/cases_s4.json')); tot=0; bad=[]
for r in R:
    if r['failed_step']: continue
    fn=f"{F}geom/{r['id']}.json"
    if not os.path.exists(fn): bad.append(r['id']); continue
    J=json.load(open(fn)); u={}
    for f in sorted(J.get('s5_pass',[]),key=lambda f:-J['frames'][f]['pairs'][0]): u.setdefault(f[:4],f)
    J['use']=list(u.values()); json.dump(J,open(fn,'w'),indent=0); cut=dt.datetime.strptime(J['cut'],'%Y-%m-%d'); n=sum(1 for f in J['use'] for p in PR[f] if D(p[9:])<=cut and (days(p)<=96 or 300<=days(p)<=430)); tot+=n
    print(r['id'],r['material'],J['npx'],'px','FAILS S5' if not J['use'] else 'use '+' '.join(f'{f[:4]}({J["frames"][f]["s5"]})' for f in J['use']),n)
print('pairs to read',tot,'missing geometry',bad)
