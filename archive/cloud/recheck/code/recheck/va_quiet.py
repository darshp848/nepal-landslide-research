"""recheck, item 1: a random third of the 550 published quiet days, from freshly downloaded records. Seed fixed in frozen.txt.
usage: python va_quiet.py OUT.jsonl   (can be stopped and started again)"""
import sys, multiprocessing as mp
from va_glue import *
SEED = 20261225
def sample():
    Q = pd.read_csv(PKT + "/netalarm/netalarm_quiet.csv"); i = np.random.default_rng(SEED).permutation(len(Q))[:184]
    return Q.iloc[i]            # 550/3 = 183.3, rounded up
def day(a):
    n, d = a; t = U(d).timestamp; S = n["stations"]; o = dict(case=n["case"], day=d, fail=[], codes=[])
    try:
        G = {code(s): gain(s, t + 10) for s in S}; R = fetch(S, t - 4500, t + 86400); F = {}
        for s in S:
            c = code(s); st = R.get(c); g = G[c]
            if st is None or g is None: o["fail"].append(c); continue
            if not g[0] or not len(st): continue
            f = features(st, g[1]); R[c] = None
            if f is not None: F[c] = f
        use = [s for s in S if code(s) in F]; o["codes"] = [code(s) for s in use]
        o["live_s"] = live_seconds(F, t, t + 86400); o["level1"] = run(n["case"], n["centre"], use, F, t, t + 86400) if len(use) >= 3 else []
    except Exception as e: o["error"] = repr(e)[:300]
    return o
if __name__ == "__main__":
    N = {n["case"]: n for n in json.load(open(PKT + "/netalarm/networks.json"))}; fn = sys.argv[1]
    done = {(x["case"], x["day"]) for x in map(json.loads, open(fn))} if os.path.exists(fn) else set()
    J = [(N[r.case], r.day) for r in sample().itertuples() if (r.case, r.day) not in done]; print(len(J), "days to do", flush=True)
    t0 = time.time()
    with mp.get_context("fork").Pool(4, maxtasksperchild=10) as p, open(fn, "a") as out:
        for i, o in enumerate(p.imap_unordered(day, J)):
            out.write(json.dumps(o) + "\n"); out.flush()
            if i % 10 == 9: print(i + 1, round(time.time() - t0), "s", flush=True)
