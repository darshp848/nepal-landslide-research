"""B veto: measures for each KKN alarm (and for catalogued local earthquakes as stand-ins for nearby sources): when station SHL first sees it, and KKN frequency content.
Usage: b2_veto_measures.py Y0 Y1 out.csv [--local]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b1_run_collapse import *
from b1_run_collapse import _M
from s4_features import load, features, sens, filt
import concurrent.futures as cf
S_SHL = None
def day_seg(t0, t1):
    """KKN samples between two times from the cached day files"""
    P = []
    for d in {T(t0).strftime("%Y%m%d"), T(t1).strftime("%Y%m%d")}:
        f = f"{CACHE}/NK.KKN/NK.KKN.--.BHZ.{d}T000000.86400.mseed"
        if os.path.exists(f) and os.path.getsize(f): P += list(read(f, starttime=T(t0), endtime=T(t1)))
    return Stream([p for p in P if p.stats.npts > 1])
def kkn(on):
    st = day_seg(on - 700, on + 200)
    if not st: return {}
    st.sort(); st.merge(fill_value="interpolate"); tr = st[0]; sr = tr.stats.sampling_rate; x = tr.data.astype("f8"); x -= np.median(x); i0 = (on - tr.stats.starttime.timestamp); r = {}
    B = {n: filt(x, sr, a, b, 4) ** 2 for n, a, b in (("b1", 1, 2), ("b2", 2, 5), ("b5", 5, 10), ("b10", 10, 20))}
    for w in (20, 40, 60, 100):
        for n, v in B.items():
            s = v[int((i0 - 3) * sr): int((i0 + w) * sr)]; z = v[int((i0 - 310) * sr): int((i0 - 10) * sr)]
            if len(s) and len(z): r[f"{n}_{w}"] = np.sqrt(max(s.mean() - z.mean(), 0) / 1); r[f"snr_{n}_{w}"] = np.sqrt(s.mean() / (z.mean() + 1e-30))
        r[f"hf_{w}"] = np.log10((r.get(f"b5_{w}", 0) + 1e-9) / (np.hypot(r.get(f"b1_{w}", 0), r.get(f"b2_{w}", 0)) + 1e-9))
    return r
def shl(on):
    b, m = raw("IN", "SHL", "", "HHZ", T(int(on)) - 2700, T(int(on)) + 300)
    if not b: return dict(shl=m)
    st = Stream([t for t in read(io.BytesIO(b)) if t.stats.npts > 200])
    if not st: return dict(shl="nodata")
    st.merge(fill_value="interpolate"); tr = st[0]; sr = tr.stats.sampling_rate; t0 = tr.stats.starttime.timestamp; F = features(tr.data.astype("f8"), sr, 1.); n = len(F["sp"]); bad = np.zeros(n, bool); bad[:120] = True
    i = int(round(on - t0)); r = dict(shl="ok" if n > i + 240 and i > 1500 else "short")
    for nm in ("sp", "lp1"):
        z = F[nm][max(i - 1700, 150): max(i - 130, 160)]; v = F[nm] / (np.median(z) if len(z) else np.nan)
        for th in (3, 5, 10):
            h = np.flatnonzero(v[max(i - 120, 0): i + 270] >= th); r[f"shl_{nm}_{th}_s"] = h[0] - 120 if len(h) else np.nan
        for a, c in ((-60, 60), (-60, 80)): r[f"shl_{nm}_max_{a}_{c}"] = v[max(i + a, 0): i + c].max() if len(v[max(i + a, 0): i + c]) else np.nan
    return r
if __name__ == "__main__":
    y0, y1, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    if "--local" in sys.argv:
        q = CAT[(CAT.deg <= 2.5) & (CAT.mag >= 3.5) & (CAT.time >= f"{y0}") & (CAT.time < f"{y1+1}") & (CAT.type == "earthquake")]; J = [dict(event=e.id, mag=e.mag, deg=round(e.deg, 2), onset_utc=str(T(e.ts + _M.get_travel_times(min(max(e.depth, 1), 60), max(e.deg, .05))[0].time))[:19]) for _, e in q.iterrows()]
    else:
        A = pd.read_csv("b1_alarms.csv"); A = A[(A.year >= y0) & (A.year <= y1) & A.unseen]; J = A.to_dict("records")
    ons = sorted({j["onset_utc"] for j in J})
    with cf.ThreadPoolExecutor(3) as ex: H = dict(zip(ons, ex.map(lambda o: shl(T(o).timestamp), ons)))
    K = {o: kkn(T(o).timestamp) for o in ons}
    D = pd.DataFrame([dict(j, **H[j["onset_utc"]], **K[j["onset_utc"]]) for j in J]); D.to_csv(out, index=False); print(len(D), D.shl.value_counts().to_dict()); print("DONE")
