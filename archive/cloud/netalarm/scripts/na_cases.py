# Step 1: every sealed case. Stations by the recipe, then the unchanged software. Run from results/. Prints station counts only while choosing.
exec(open('netalarm/scripts/na_lib.py').read())
import pickle
X=pd.read_csv('notquake/cases_sealed.csv'); X=X[X.status=='count']; L={r['case']:r['stations'] for r in json.load(open(NC+'/case_stations.json'))}
DEV={6,7,12,15,17,18,20,21,26,27}; SEEN={28,29,36,37,45,49,50}      # same events as SLIDES in fetch_events.py, set "dev" / "held"
def choose(r):
    t=U(r.time_utc); a,b=t-3600,t+900; out=[]; F={}; log=[]
    st=[dict(s,km=round(km(r.lat,r.lon,s['lat'],s['lon']),1)) for s in L[r.case]]
    for g in order(st)[:60]:
        if any(km(g[0]['lat'],g[0]['lon'],q['lat'],q['lon'])<8 for q in out): continue
        for s in g:
            f=feats(s,a,b,t.timestamp)
            if f=='fail': log.append(code(s)+':server'); f=None
            if f is not None and ok_at(f,t.timestamp): break
            f=None
        if f is None: log.append(code(g[0])+':no'); continue
        out.append(s); F[code(s)]=f
        if len(out)==8: break
    return r.case,out,F,log
if __name__=='__main__':
    P={}
    with cf.ThreadPoolExecutor(6) as ex:
        for c,s,F,log in ex.map(choose,list(X.itertuples())):
            P[c]=dict(stations=s,F=F,log=log); r=X[X.case==c].iloc[0]
            print(c,r.place[:26],r.volume_Mm3,'dev' if c in DEV else 'seen' if c in SEEN else 'new','| usable',len(s),'| km',[round(q['km']) for q in s],'| server failures',sum('server' in x for x in log),flush=True)
    pickle.dump(P,open(C+'/cases.pkl','wb'))
    n=sum(1 for r in X.itertuples() if r.volume_Mm3>=10 and r.case not in DEV|SEEN and len(P[r.case]['stations'])>=3); print('MAIN cases (new, >= 10 Mm3, >= 3 usable stations):',n)
