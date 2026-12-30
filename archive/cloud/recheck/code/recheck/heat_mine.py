"""recheck, item 2: HEAT01 written from heat01/HEAT01.md alone (the original script was not opened first). NASA POWER daily, public, no login.
usage: python heat_mine.py OUTDIR"""
import sys, os, threading, json, math, time, requests, numpy as np, pandas as pd, concurrent.futures as cf
PKT = os.environ.get("PKT", "./work/pkt"); RC = os.environ.get("RC", "./work/cache") + "/power"; os.makedirs(RC, exist_ok=True); OUT = sys.argv[1]
VAR = ["T2M", "PRECTOTCORR"]; rng = np.random.default_rng(20261225)
def km(a, b, c, d):
    a, b, c, d = map(math.radians, (a, b, c, d)); return 12742 * math.asin(math.sqrt(math.sin((c-a)/2)**2 + math.cos(a)*math.cos(c)*math.sin((d-b)/2)**2))
def cases():
    C = pd.read_csv(PKT + "/heat01/catalogue.csv"); C = C[C.outcome == "catastrophic_failure"]
    a = pd.DataFrame(dict(name=C.name, day=C.failure_date.astype(str).str[:10], lat=C.lat, lon=C.lon, type=C.process_type.fillna(""), cryo=C.cryosphere.fillna("none"), src="catalogue"))
    a["name"] = C["name"].values
    N = pd.read_csv(PKT + "/notquake/cases.csv")
    b = pd.DataFrame(dict(name=N.place, day=N.time_utc.astype(str).str[:10], lat=N.lat, lon=N.lon, type=N.type.fillna(""), cryo="none", src="notquake"))
    X = pd.concat([a, b], ignore_index=True); log = []
    def drop(m, why):
        nonlocal X; m = np.asarray(m, bool)
        log.extend((why, r["name"], r["day"]) for _, r in X[m].iterrows()); X = X[~m].reset_index(drop=True)
    drop(~X.day.str.fullmatch(r"\d{4}-\d\d-\d\d"), "no exact day"); X["d"] = pd.to_datetime(X.day)
    drop(X.lat.isna() | X.lon.isna(), "no coordinates"); drop((X.d.dt.year < 1983) | (X.d.dt.year > 2026), "outside 1983-2026"); drop(X.lat.abs() < 20, "|lat| < 20")
    drop([km(r.lat, r.lon, 28.288, 85.527) < 20 and str(r.d)[:7] == "2026-08" for r in X.itertuples()], "Langtang 2026")
    drop(X["name"].str.contains("Krakatau"), "volcano flank in eruption"); drop(X["name"].str.contains("Bingham|coal pit|open-pit|open pit", regex=True) | X.type.str.contains("open-pit"), "open-pit mine")
    T = X.type.str.lower(); X["cold"] = T.str.contains(r"\bice\b|glacier|rock-ice|ice-rock") | (X.cryo != "none") | (X.lat.abs() >= 55)
    X = X.sort_values("d", kind="stable").reset_index(drop=True); K = []
    for r in X.to_dict("records"):                       # same event in both lists
        q = next((k for k in K if km(k["lat"], k["lon"], r["lat"], r["lon"]) <= 50 and abs((k["d"] - r["d"]).days) <= 3), None)
        if q: q["cold"] |= r["cold"]; q["src"] += "+" + r["src"]; log.append(("same event", r["name"], r["day"])); continue
        K.append(dict(r))
    L = []
    for r in K:                                          # several collapses at one place within 60 days
        q = next((k for k in L if km(k["lat"], k["lon"], r["lat"], r["lon"]) <= 20 and (r["d"] - k["d"]).days <= 60), None)
        if q: q["cold"] |= r["cold"]; log.append(("same place within 60 days", r["name"], r["day"])); continue
        L.append(r)
    pd.DataFrame(log, columns=["why", "name", "day"]).to_csv(OUT + "/heat_left_out.csv", index=False); return pd.DataFrame(L)
def series(lat, lon):
    fn = f"{RC}/{lat:.3f}_{lon:.3f}.json"
    if not os.path.exists(fn):
        for i in range(6):
            r = requests.get("https://power.larc.nasa.gov/api/temporal/daily/point", params=dict(parameters=",".join(VAR), community="AG", latitude=lat, longitude=lon, start="19810101", end="20261220", format="JSON"), timeout=180)
            if r.status_code == 200:
                tmp = f"{fn}.{threading.get_ident()}"; open(tmp, "w").write(r.text); os.replace(tmp, fn); break
            time.sleep(5 * 2 ** i)
    j = json.load(open(fn))["properties"]["parameter"]; s = pd.DataFrame(j); s.index = pd.to_datetime(s.index); return s.where(s > -900)
def rank(s, d, n, offs=(-7, 0, 7), detrend=True, before=10, after=10, incl=0):
    """share of comparison windows (days -n..-1, other years) below the event window"""
    r = s.rolling(n, min_periods=n).mean(); w = lambda t: r.get(t - pd.Timedelta(days=1 - incl), np.nan)
    ev = w(d); Y, V = [], []
    for y in range(d.year - before, d.year + after + 1):
        if y == d.year: continue
        b = pd.Timestamp(y, d.month, min(d.day, 28) if d.month == 2 else d.day)
        for o in offs:
            v = w(b + pd.Timedelta(days=o))
            if np.isfinite(v): Y.append(y); V.append(v)
    Y, V = np.array(Y, float), np.array(V)
    if not np.isfinite(ev) or len(V) < 10: return np.nan, len(V)
    if detrend: p = np.polyfit(Y - d.year, V, 1); V = V - np.polyval(p, Y - d.year); ev = ev - p[1]
    return float((V < ev - 1e-12).mean() + .5 * (np.abs(V - ev) <= 1e-12).mean()), len(V)
def test(u, n=100000):
    u = np.asarray(u, float); u = u[np.isfinite(u)]; m = u.mean(); s = np.zeros(n)
    for _ in range(len(u)): s += rng.random(n)
    b = rng.choice(u, (20000, len(u))).mean(1)
    return dict(n=len(u), mean_u=round(m, 3), lo=round(np.percentile(b, 2.5), 3), hi=round(np.percentile(b, 97.5), 3), p_one_sided=round(float((s / len(u) >= m).mean()), 4), n_ge_09=int((u >= .9).sum()), share_ge_09=round(100 * (u >= .9).mean(), 1))
if __name__ == "__main__":
    X = cases(); print(len(X), "cases,", int(X.cold.sum()), "cold")
    with cf.ThreadPoolExecutor(5) as ex: S = list(ex.map(lambda r: series(r.lat, r.lon), X.itertuples()))
    for v, n in (("T2M", 7), ("T2M", 30), ("PRECTOTCORR", 7), ("PRECTOTCORR", 30)): X[f"{v}_{n}"] = [rank(s[v], d, n)[0] for s, d in zip(S, X.d)]
    X["n_comparison"] = [rank(s.T2M, d, 7)[1] for s, d in zip(S, X.d)]
    A = dict(raw_no_detrend=dict(detrend=False), same_week_only=dict(offs=(0,)), wider_weeks=dict(offs=(-14, -7, 0, 7, 14)), all_years=dict(before=45, after=45), event_day_included=dict(incl=1))
    for k, a in A.items(): X["T2M_7_" + k] = [rank(s.T2M, d, 7, **a)[0] for s, d in zip(S, X.d)]
    for n in (3, 14, 90): X[f"T2M_{n}"] = [rank(s.T2M, d, n)[0] for s, d in zip(S, X.d)]
    # one place = within 20 km of the first case of a place
    PL = []; P = []
    for r in X.itertuples():
        j = next((p for p, (a, b) in enumerate(PL) if km(a, b, r.lat, r.lon) <= 20), None)
        if j is None: PL.append((r.lat, r.lon)); j = len(PL) - 1
        P.append(j)
    X["place"] = P; X.drop(columns=["d"]).to_csv(OUT + "/heat_mine_cases.csv", index=False); R = []
    for g, D in (("cold", X[X.cold]), ("all", X)):
        for c in [c for c in X if c.startswith(("T2M", "PREC"))]:
            R.append(dict(group=g, measure=c, unit="every case", **test(D[c]))); R.append(dict(group=g, measure=c, unit="each place once (first)", **test(D.drop_duplicates("place")[c]))); R.append(dict(group=g, measure=c, unit="each place once (mean of its cases)", **test(D.groupby("place")[c].mean())))
        W = D[D.d.dt.month.isin([5, 6, 7, 8, 9, 10]) & (D.lat > 0)]; R.append(dict(group=g, measure="T2M_7", unit="May-October, north", **test(W.T2M_7)))
    R = pd.DataFrame(R); R.to_csv(OUT + "/heat_summary.csv", index=False); print(R[(R.measure.str.fullmatch("T2M_7|T2M_30|PRECTOTCORR_7|PRECTOTCORR_30|T2M_7_.*")) & (R.group == "cold")].to_string())
    # what would the test have seen? 53 cases of which a share f sit in the hottest tenth
    n = int(X.cold.sum())
    for f in (.2, .3, .4, .5):
        z = np.where(rng.random((4000, n)) < f, rng.uniform(.9, 1, (4000, n)), rng.random((4000, n))); print("true excess share", f, "passes mark 1 in %.0f %%, mark 2 in %.0f %%" % (100 * (z.mean(1) > .5 + 2.326 / math.sqrt(12 * n)).mean(), 100 * ((z >= .9).mean(1) >= .3).mean()))
