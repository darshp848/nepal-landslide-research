"""Run all pairs needed for T2-T5 and store them as JSON lines. Pair choice follows optical_test_plan.md."""
import json, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ol
EV = pd.Timestamp("2026-08-26")


def lists():
    u = pd.read_csv(f"{ol.DATA}/usable.csv"); u["d"] = pd.to_datetime(u.t.str[:10]); R = {r["id"]: r for r in ol.unique_rows()}
    b = u.id.map(lambda i: float(R[i]["baseline"] or 0)); u["gen"] = np.where(b >= 3, "cop", "old")       # elevation model used for orthorectification
    u.loc[b < .1, "gen"] = "old"; g = u[u.usable & (u.d < EV)].sort_values("d"); P = {}
    for o, q in g.groupby("orbit"):
        q = q.reset_index(drop=True); D = q.d.values.astype("datetime64[D]").astype(int); doy = q.d.dt.dayofyear.values
        for i in range(len(q)):
            for j in range(i + 1, len(q)):
                gap = D[j] - D[i]
                if gap <= 35:
                    if q.d[i].month in (6, 7, 8, 9) and q.d[j].month in (6, 7, 8, 9): P[(q.f[i], q.f[j])] = "short"
                elif gap <= 110:                                # longer gaps inside one summer
                    if q.d[i].month in (6, 7, 8, 9) and q.d[j].month in (6, 7, 8, 9): P[(q.f[i], q.f[j])] = "season"
                elif gap >= 300 and min(abs(doy[i] - doy[j]), 365 - abs(doy[i] - doy[j])) <= 20 and q.gen[i] == q.gen[j]:
                    if q.d[j].month in (7, 8, 9, 10, 11): P[(q.f[i], q.f[j])] = "long"
    s = [(a, b, k) for (a, b), k in P.items()]; sh = [x for x in s if x[2] in ("short", "season")]; lo = pd.DataFrame([x for x in s if x[2] == "long"], columns=["a", "b", "k"])
    lo["ya"], lo["yb"], lo["o"] = lo.a.str[:4], lo.b.str[:4], lo.a.str[-7:-4]; dd = lambda c: pd.to_datetime(c.str[:10]).dt.dayofyear
    lo["dd"] = (dd(lo.a) - dd(lo.b)).abs(); lo["late"] = lo.b.str[:7].isin(["2026-07", "2026-08"]); lo = lo.sort_values("dd")
    lo["r"] = lo.groupby(["ya", "yb", "o"]).cumcount(); keep = lo[lo.late | (lo.r < 6)]                    # best sun match first
    return sh, list(keep[["a", "b", "k"]].itertuples(index=False, name=None))


def one(x):
    import pairs
    D = f"{ol.DATA}/wide/"
    try: r = pairs.run(D + x[0], D + x[1])
    except Exception as e: return dict(fa=x[0], fb=x[1], kind=x[2], err=repr(e)[:100])
    r["kind"] = x[2]; return r


if __name__ == "__main__":
    sh, lo = lists(); f = f"{ol.DATA}/pairs.jsonl"; done = set()
    if os.path.exists(f): done = {(j["fa"], j["fb"]) for j in map(json.loads, open(f))}
    todo = sorted(x for x in sh + lo if (x[0], x[1]) not in done); print("short", len(sh), "long", len(lo), "to do", len(todo), flush=True)
    if len(sys.argv) > 1: sys.exit()
    with ProcessPoolExecutor(2) as ex, open(f, "a") as fo:
        for k, r in enumerate(ex.map(one, todo, chunksize=4)):
            fo.write(json.dumps(r, default=float) + "\n"); fo.flush()
            if k % 50 == 0: print(k, flush=True)
    print("DONE", flush=True)
