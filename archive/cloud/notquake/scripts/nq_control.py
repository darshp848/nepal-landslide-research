# Control: training collapses through the new fetching code (expected from track frontier: main collapse alarm at 35 s; October only with the lower limit, Kakani alone)
import sys; sys.path.insert(0,'notquake/scripts')
exec(open('notquake/scripts/nq_score.py').read().split("\nif __name__")[0])
for t,la,lo in (('2026-08-26T02:52:10',28.26,85.52),('2026-08-26T06:00:35',28.26,85.52),('2026-10-10T22:37:40',28.4,84.9)):
    st,_=near(la,lo,str(U(t)-7200)[:19],str(U(t)+3600)[:19],['GEOFON','EARTHSCOPE','RESIF']); f={}
    for g in order(st):
        for s in g:
            if s['sta'] in ('KKN','EVN') and s['sta'] not in f:
                x=features(s,U(t)-4500,U(t)+1800,U(t))
                if x is not None and gaps_ok(x,4500): f[s['sta']]=x
    k=tofeat(f['KKN']) if 'KKN' in f else None; e=tofeat(f['EVN']) if 'EVN' in f else None
    for lab,ee in (('two stations',e),('Kakani alone',None)):
        if k is None or (lab[0]=='t' and e is None): print(t,lab,'no data'); continue
        q=T.combine(k,ee); print(t,lab,{n:first(q,rule(n),4500,60) for n in RU if n in ('second_rule','low_limit_variant','rival')})
