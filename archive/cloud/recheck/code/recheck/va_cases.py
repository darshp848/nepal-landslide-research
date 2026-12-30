"""recheck, item 1: the 17 new large collapses, stations chosen afresh by the text of recipe.txt with my own code, records downloaded afresh.
usage: python va_cases.py OUTDIR [all]     all = also the development, seen and smaller cases"""
import sys, multiprocessing as mp
from va_glue import *
C = pd.read_csv(PKT + "/netalarm/netalarm_cases.csv").set_index("case")
def centres(lat, lon):
    L = ["EARTHSCOPE", "GEOFON", "RESIF", "IPGP"]
    if 25 < lat < 82 and -30 < lon < 50: L += ["ORFEUS", "ETH", "INGV", "BGR", "LMU", "NOA", "KOERI", "UIB", "ICGC"]
    if lon > 160 and lat < -20: L += ["GEONET"]
    return L
def listing(dc, lat, lon, t):
    b = http(DC[dc] + "/fdsnws/station/1/query", dict(latitude=lat, longitude=lon, maxradius=2.71, channel="BHZ,HHZ", starttime=str(U(t) - 3600)[:19], endtime=str(U(t) + 900)[:19], level="channel", format="text"), timeout=60, tries=3)
    if b is None: return dc, []
    o = []
    for l in b.decode("utf8", "ignore").splitlines():
        v = l.split("|")
        if l.startswith("#") or len(v) < 16: continue
        d = km(lat, lon, float(v[4]), float(v[5]))
        if d <= 300 and float(v[14] or 0) >= 20: o.append(dict(dc=dc, net=v[0], sta=v[1], loc=v[2].strip(), cha=v[3], lat=float(v[4]), lon=float(v[5]), km=round(d, 1)))
    return None, o
def choose(r, t, skip=(), most=8):
    """nearest first, 8 km apart, usable at the published second; copies of a site: BH before HH, location, centre"""
    L, bad = [], []
    with cf.ThreadPoolExecutor(6) as ex:
        for x, o in ex.map(lambda d: listing(d, r.lat, r.lon, t), centres(r.lat, r.lon)): L += o; bad += [x] if x else []
    sites = {}
    for s in L: sites.setdefault((s["sta"], round(s["km"] / 2)), []).append(s)
    out, F, tried = [], {}, []
    for g in sorted(sites.values(), key=lambda g: min(x["km"] for x in g))[:60]:
        if len(out) == most: break
        if any(km(g[0]["lat"], g[0]["lon"], q["lat"], q["lon"]) < 8 for q in out): continue
        for s in sorted(g, key=lambda s: (s["cha"][0] != "B", s["loc"], s["net"], list(DC).index(s["dc"]))):
            q = gain(s, t); st = fetch([s], t - 3600, t + 900)[code(s)] if q and q[0] else None
            f = features(st, q[1]) if st is not None and len(st) else None
            if f is not None and ok_at(f, t): out.append(s); F[code(s)] = f; break
        else: tried.append(code(g[0]))
    return out, F, tried, bad
def caught(L, t):
    return next((l for l in L if -60 <= l["now"] - t <= 300 and abs(l["t0"] - t) <= 120), None)
def case(k):
    r = C.loc[k]; t = U(r.time_utc).timestamp; o = dict(case=k, place=r.place, volume_Mm3=r.volume_Mm3, set=r.set, main=bool(r.main_result), published=r.a_caught)
    try:
        S, F, tried, bad = choose(r, t); o.update(stations=" ".join(f"{s['net']}.{s['sta']}" for s in S), channels=" ".join(code(s) for s in S), same_as_published=" ".join(f"{s['net']}.{s['sta']}" for s in S) == r.stations, centres_down=" ".join(bad), usable=len(S))
        if len(S) < 3: return o
        cen = tuple(map(float, r.centre.split())); go = lambda S, c=cen: run(k, c, S, F, t - 1500, t + 880)
        L = go(S); c = caught(L, t); o.update(caught=c is not None, delay_s=c and round(c["now"] - t), off_km=c and round(km(c["lat"], c["lon"], r.lat, r.lon), 1), index=c and c["index"], withdrawn=c and c["withdrawn"], other_level1="; ".join(f"{l['now']-t:+.0f}s start {l['t0']-t:+.0f}s {km(l['lat'],l['lon'],r.lat,r.lon):.0f}km" for l in L if l is not c))
        rng = np.random.default_rng([20261225, k]); o["new_centres_caught_of_20"] = sum(caught(go(S, (r.lat + rng.uniform(-.4, .4), r.lon + rng.uniform(-.8, .8))), t) is not None for _ in range(20))
        o["exact_centre_caught"] = caught(go(S, (r.lat, r.lon)), t) is not None
        o["one_station_less"] = f"{sum(caught(go([q for q in S if q is not s]), t) is not None for s in S)} of {len(S)}" if len(S) > 3 else ""
    except Exception as e: o["error"] = repr(e)[:300]
    return o
if __name__ == "__main__":
    K = list(C.index[C.main_result]) if len(sys.argv) < 3 else list(C.index[(C.usable >= 3)])
    with mp.get_context("fork").Pool(4, maxtasksperchild=3) as p: R = []; [(R.append(o), print({a: b for a, b in o.items() if a not in ("channels",)}, flush=True)) for o in p.imap_unordered(case, K)]
    pd.DataFrame(R).sort_values("case").to_csv(sys.argv[1] + "/va_cases_rerun.csv", index=False)
