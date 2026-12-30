"""recheck, item 1: quiet days nobody has run yet, 6 for each of the 30 networks. Drawn by my seed from each network's 150 random eligible days (networks.json), days already used left out.
usage: python va_quiet_new.py OUT.jsonl"""
import sys, multiprocessing as mp
from va_glue import *
from va_quiet import day
SEED = 20261226
def sample():
    N = json.load(open(PKT + "/netalarm/networks.json")); Q = pd.read_csv(PKT + "/netalarm/netalarm_quiet.csv"); used = set(zip(Q.case, Q.day)); J = []
    for n in N:
        d = [str(U(t))[:10] for t in n["days"]]; d = sorted(x for x in d if (n["case"], x) not in used); J += [(n, x) for x in np.random.default_rng([SEED, n["case"]]).permutation(d)[:6]]
    return J
if __name__ == "__main__":
    fn = sys.argv[1]; done = {(x["case"], x["day"]) for x in map(json.loads, open(fn))} if os.path.exists(fn) else set()
    J = [(n, str(d)) for n, d in sample() if (n["case"], str(d)) not in done]; J = [J[i] for i in np.random.default_rng(SEED).permutation(len(J))]; print(len(J), "new days", flush=True); t0 = time.time()
    with mp.get_context("fork").Pool(4, maxtasksperchild=10) as p, open(fn, "a") as out:
        for i, o in enumerate(p.imap_unordered(day, J)):
            out.write(json.dumps(o) + "\n"); out.flush()
            if i % 10 == 9: print(i + 1, round(time.time() - t0), "s", flush=True)
