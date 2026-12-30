"""valleyhead: run the station-day jobs for one part (tuning | sealed | image | months) with 4 workers.
Writes features only; prints counts, never signal values. Usage: python -I jobs.py part"""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd, vh
from multiprocessing import Pool
C = os.environ.get('VH_CACHE', '/root/claude-science-work/claude-042486f3/.cache') + '/'
B1, B2 = (4, 12, 20, 28), (34, 42, 50, 58)
D = lambda d, k: str(np.datetime64(d, 'D') + k)
def full(a):
    """one test day with its noise days: a = (dc, net, sta, day, shifted?)"""
    dc, n, s, d, sh = a
    try:
        o = vh.day(dc, n, s, d)
        if o is None: return a, 'none'
        c = str(o['cha'])
        for b in B1 + (B2 if sh else ()): vh.day(dc, n, s, D(d, -b), want=c, full=False)
        return a, 'ok'
    except BaseException as e: return a, 'ERR ' + repr(e)[:80]
def feat(a):
    dc, n, s, d, k = a
    try: return a, 'ok' if vh.day(dc, n, s, d) is not None else 'none'
    except BaseException as e: return a, 'ERR ' + repr(e)[:80]
def quiet_dates(net, sta, first, last, n=20):
    """20 dates, five per season, each opening 3 days in a row: fixed by a hash seed of the station's name"""
    import hashlib
    g = np.random.default_rng(int(hashlib.sha256(f'quiet|{net}.{sta}'.encode()).hexdigest()[:12], 16)); out = []
    for q in range(4):
        pool = [d for d in pd.date_range(first, last) if (d.month % 12) // 3 == q]
        out.append([str(pool[i].date()) for i in g.permutation(len(pool))[:40]])
    return out
def quiet(a):
    """collect 15 usable days per season; missing starts are counted and replaced"""
    dc, n, s, first, last, season = a
    done, miss = [], 0
    try:
        for d in quiet_dates(n, s, first, last)[season]:
            got = [vh.day(dc, n, s, D(d, k)) for k in range(3)]; u = [g is not None and float(g['cover']) > .9 for g in got]
            if sum(u) == 0: miss += 3; continue
            c = str(got[u.index(True)]['cha'])
            for b in B1 + B2: vh.day(dc, n, s, D(d, -b), want=c, full=False)
            if vh.noise(dc, n, s, d, c) is None: miss += 3; continue
            done += [D(d, k) for k in range(3) if u[k]]; miss += 3 - sum(u)
            if len(done) >= 15: break
        json.dump(dict(days=done, missing=miss), open(f'{C}quiet_{n}.{s}_{season}.json', 'w'))
        return a, f'ok {len(done)} days, {miss} missing'
    except BaseException as e: return a, 'ERR ' + repr(e)[:80]
if __name__ == '__main__':
    part = sys.argv[1]; J = json.load(open(C + 'plan.json'))[part]; t = time.time()
    with Pool(int(os.environ.get('NW', 4))) as p:
        for kind, f in (('full', full), ('quiet', quiet), ('feat', feat)):
            L = [tuple(x) for x in J.get(kind, [])]; bad = {}
            for i, (a, r) in enumerate(p.imap_unordered(f, L, chunksize=1)):
                bad[r[:3]] = bad.get(r[:3], 0) + 1
                if r.startswith('ERR') or kind == 'quiet': print(a, r, flush=True)
                if i % 100 == 99: print(part, kind, i + 1, len(L), bad, round(time.time() - t), 's', flush=True)
            print(part, kind, 'DONE', len(L), bad, round(time.time() - t), 's', flush=True)
