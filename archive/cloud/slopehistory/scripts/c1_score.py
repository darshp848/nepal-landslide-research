"""Part C by scoring_B.md point 7: events near the two 2026 slopes and their six like slopes, 1988-2025, with brackets and years not judged. c1_score.py ROOT"""
import sys, numpy as np, pandas as pd
R = sys.argv[1]; k = pd.read_csv(R + '/key/partC_key.csv').set_index('code'); s = pd.read_csv(R + '/key/partC_scenes.csv')
c = pd.read_csv(R + '/tables/partB_cases.csv').set_index('set'); r = [pd.read_csv(f'{R}/readings/C_r{i}.csv').set_index('code') for i in (1, 2)]; e = [pd.read_csv(f'{R}/readings/C_events_r{i}.csv') for i in (1, 2)]
yr = lambda l: 1987 + int(l[1:]); B = dict(N=0, NNE=22.5, NE=45, ENE=67.5, E=90, ESE=112.5, SE=135, SSE=157.5, S=180, SSW=202.5, SW=225, WSW=247.5, W=270, WNW=292.5, NW=315, NNW=337.5)
def xy(v): a = np.radians(B.get(v.dir, 0)); return v.dist_km * np.sin(a), v.dist_km * np.cos(a)
def lab(code): u = k.loc[code]; n = c.name[u.set]; return n if u.role == 'case' else f'like slope {code} of {n}'
ev, sl, yy = [], [], []
for code in k.index:
    a, b = (x[x.code == code] for x in e); used = set(); n = dict(confirmed=[], possible=[])
    for i, v in a.iterrows():
        m = [j for j, w in b.iterrows() if j not in used and np.hypot(*np.subtract(xy(v), xy(w))) <= 1 and yr(w.last_without) <= yr(v.first_with) + 1 and yr(v.last_without) <= yr(w.first_with) + 1]
        if m and (v.p + b.loc[m[0]].p) / 2 >= 50: used.add(m[0]); w = b.loc[m[0]]; ev.append(dict(code=code, slope=lab(code), status='confirmed', after=max(yr(v.last_without), yr(w.last_without)), first_seen=min(yr(v.first_with), yr(w.first_with)), dist_km=(v.dist_km + w.dist_km) / 2, dir=v.dir, size_km2=(v.size_km2 + w.size_km2) / 2, p1=v.p, p2=w.p, what=v.what))
        else: ev.append(dict(code=code, slope=lab(code), status='possible' if v.p >= 50 else 'faint, not counted', after=yr(v.last_without), first_seen=yr(v.first_with), dist_km=v.dist_km, dir=v.dir, size_km2=v.size_km2, p1=v.p, what=v.what))
    for j, w in b.iterrows():
        if j not in used: ev.append(dict(code=code, slope=lab(code), status='possible' if w.p >= 50 else 'faint, not counted', after=yr(w.last_without), first_seen=yr(w.first_with), dist_km=w.dist_km, dir=w.dir, size_km2=w.size_km2, p2=w.p, what=w.what))
    bad = [set(map(yr, str(x.bad_years[code]).split())) if pd.notna(x.bad_years[code]) else set() for x in r]; p = s[s.code == code].set_index('year')
    for y in p.index: yy.append(dict(code=code, slope=lab(code), year=y, reader1_judged=y not in bad[0], reader2_judged=y not in bad[1], judged=y not in bad[0] | bad[1], pictures_in_barest_look=p.n_in_barest[y], cover_of_barest_look=round(p.barest_cover[y], 2)))
    E = [q for q in ev if q['code'] == code]; cnt = lambda st, d: sum(q['status'] == st and q['dist_km'] <= d for q in E)
    sl.append(dict(code=code, slope=lab(code), role=k.role[code], confirmed_500m=cnt('confirmed', .5), confirmed_2km=cnt('confirmed', 2), possible_500m=cnt('possible', .5), possible_2km=cnt('possible', 2), years=len(p), years_not_judged=len(bad[0] | bad[1]), which=' '.join(map(str, sorted(bad[0] | bad[1]))), v1=r[0].verdict[code], p1=r[0].p2km[code], v2=r[1].verdict[code], p2=r[1].p2km[code], why1=r[0].why[code], why2=r[1].why[code]))
pd.DataFrame(ev, columns=['code', 'slope', 'status', 'after', 'first_seen', 'dist_km', 'dir', 'size_km2', 'p1', 'p2', 'what']).to_csv(R + '/tables/partC_events.csv', index=False); pd.DataFrame(yy).to_csv(R + '/tables/partC_years.csv', index=False); sl = pd.DataFrame(sl).sort_values(['role', 'slope']); sl.to_csv(R + '/tables/partC_slopes.csv', index=False)
print(sl.to_string()); print(pd.DataFrame(ev).to_string())
