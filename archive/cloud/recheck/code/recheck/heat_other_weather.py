"""recheck, item 2: the same rule on two other weather records: ERA5 (open-meteo archive, 0.25 deg) and NCEP/NCAR (2.5 deg, near-surface), and the control case Langtang.
usage: python heat_other_weather.py OUTDIR"""
import sys, os, time, json, requests, numpy as np, pandas as pd, concurrent.futures as cf, h5py
from heat_mine import rank, test, series
RC = os.environ.get("RC", "./work/cache"); OUT = sys.argv[1]; X = pd.read_csv(OUT + "/heat_mine_cases.csv"); X["d"] = pd.to_datetime(X.day); C = X[X.cold].copy().reset_index(drop=True)
L = dict(name="Langtang 2026 (control, not in the test)", day="2026-08-26", d=pd.Timestamp("2026-08-26"), lat=28.288, lon=85.527, place=-1, cold=True); C = pd.concat([C, pd.DataFrame([L])], ignore_index=True)
os.makedirs(RC + "/era5", exist_ok=True)
def era(r):
    fn = f"{RC}/era5/{r.day}_{r.lat:.3f}.json"; S = json.load(open(fn)) if os.path.exists(fn) else {}
    for y in range(max(r.d.year - 10, 1950), min(r.d.year + 10, 2026) + 1):
        if str(y) in S: continue
        b = pd.Timestamp(y, r.d.month, min(r.d.day, 28) if r.d.month == 2 else r.d.day); a, e = b - pd.Timedelta(days=15), min(b + pd.Timedelta(days=7), pd.Timestamp("2026-12-15"))
        if e < a: continue
        for i in range(6):
            try: q = requests.get("https://archive-api.open-meteo.com/v1/archive", params=dict(latitude=r.lat, longitude=r.lon, start_date=str(a)[:10], end_date=str(e)[:10], daily="temperature_2m_mean", models="era5"), timeout=60)
            except requests.RequestException: time.sleep(4 * 2 ** i); continue
            if q.status_code == 200: j = q.json()["daily"]; S[str(y)] = dict(zip(j["time"], j["temperature_2m_mean"])); break
            time.sleep(20 if q.status_code == 429 else 3)
        time.sleep(.1)
    json.dump(S, open(fn, "w")); s = pd.Series({k: v for d in S.values() for k, v in d.items()}, dtype=float); s.index = pd.to_datetime(s.index); return s.sort_index().asfreq("D")
def ncep():
    A, T = [], []
    for y in range(1981, 2027):
        with h5py.File(f"{RC}/ncep/{y}.nc", "r") as f: v = f["air"]; a = v[:].astype("f4"); m = v.attrs.get("missing_value"); a[np.abs(a) > 1e4] = np.nan; a = a * float(np.ravel(v.attrs.get("scale_factor", 1))[0]) + float(np.ravel(v.attrs.get("add_offset", 0))[0]); la, lo = f["lat"][:], f["lon"][:]
        A.append(a); T.append(pd.date_range(f"{y}-01-01", periods=len(a)))
    return np.concatenate(A), T[0].append(T[1:]), la, lo
if __name__ == "__main__":
    with cf.ThreadPoolExecutor(3) as ex: E = list(ex.map(era, C.itertuples()))
    A, T, la, lo = ncep(); N = [pd.Series(A[:, np.abs(la - r.lat).argmin(), np.abs(((lo - r.lon + 180) % 360) - 180).argmin()], index=T) for r in C.itertuples()]; P = [series(r.lat, r.lon).T2M for r in C.itertuples()]; R = []
    for nm, S in (("ERA5", E), ("NCEP", N), ("NASA POWER", P)):
        C["u_" + nm] = [rank(s, d, 7)[0] for s, d in zip(S, C.d)]; C["raw_" + nm] = [rank(s, d, 7, detrend=False)[0] for s, d in zip(S, C.d)]; t = C[C.place >= 0]
        for c, l in (("u_", "HEAT01 rule"), ("raw_", "no trend removed")): R.append(dict(weather=nm, version=l, unit="every case", **test(t[c + nm]))); R.append(dict(weather=nm, version=l, unit="each place once (mean of its cases)", **test(t.groupby("place")[c + nm].mean())))
    R = pd.DataFrame(R); R.to_csv(OUT + "/heat_other_weather.csv", index=False); C.drop(columns=["d"])[["name", "day", "lat", "lon", "place"] + [c for c in C if c[:2] in ("u_", "ra")]].to_csv(OUT + "/heat_other_weather_cases.csv", index=False)
    print(R.to_string()); print(C[C.place < 0].T.to_string()); print("rank correlation between weather records:", C[["u_ERA5", "u_NCEP", "u_NASA POWER"]].corr("spearman").round(2).to_string()); print("hot in ERA5 (>= 0.9) but not in POWER:", C[(C.u_ERA5 >= .9) & (C["u_NASA POWER"] < .9)][["name", "day", "u_ERA5", "u_NASA POWER"]].to_string())
