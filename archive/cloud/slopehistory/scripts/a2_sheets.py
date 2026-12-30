"""Part A picture sheets. Layout and picture choice are the same for events and empty intervals.
Reads the key for place and interval only; writes sheets named by code, with no place, date or answer on them."""
import sys, os, json, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib as L
from concurrent.futures import ThreadPoolExecutor
MINCLEAR = .6

def doy(d): return L.days(d) - L.days(d[:4] + '-01-01')
def sdist(a, b): x = abs(a - b) % 365; return min(x, 365 - x)

def choose(sc, first, last):
    """sc: scenes with clear share c. Returns B1..B4, A1..A4 (None where there is none)"""
    f, l = L.days(first), L.days(last)
    B = [s for s in sc if s['date'] <= first]; A = [s for s in sc if s['date'] >= last]
    used = set()
    def take(c, key):
        for lim in (MINCLEAR, .35):
            k = [s for s in c if s['c'] >= lim and s['id'] not in used]
            if k: s = min(k, key=key); used.add(s['id']); return s
    near = lambda s: (abs(L.days(s['date']) - (f if s['date'] <= first else l)), -s['c'])
    B1, A1 = take(B, near), take(A, near)
    B2 = take([s for s in B if B1 and L.days(B1['date']) - L.days(s['date']) >= 7], near)
    A2 = take([s for s in A if A1 and L.days(s['date']) - L.days(A1['date']) >= 7], near)
    ref = doy(A1['date']) if A1 else doy(last); B3 = take([s for s in B if f - L.days(s['date']) > 200], lambda s: (sdist(doy(s['date']), ref) - 20 * s['c'], -L.days(s['date'])))
    ref = doy(B1['date']) if B1 else doy(first); A3 = take([s for s in A if L.days(s['date']) - l > 200], lambda s: (sdist(doy(s['date']), ref) - 20 * s['c'], L.days(s['date'])))
    late = lambda s: (sdist(doy(s['date']), 240) - 20 * s['c'], near(s))
    B4, A4 = take(B, late), take([s for s in A if L.days(s['date']) - l <= 500], late)
    return [B1, B2, B3, B4], [A1, A2, A3, A4]

def s2_panels(lon, lat, first, last):
    if last < '2016-06-01': return None
    d0, d1 = f'{int(first[:4]) - 1}{first[4:]}', f'{int(last[:4]) + 1}{last[4:]}'
    sc = L.search_s2(lon, lat, d0, d1)
    with ThreadPoolExecutor(16) as ex: c = list(ex.map(lambda s: L.clear_s2(s, lon, lat), sc))
    b = [s for s, q in zip(sc, c) if q >= MINCLEAR and s['date'] <= first]; a = [s for s, q in zip(sc, c) if q >= MINCLEAR and s['date'] >= last]
    if not b or not a: return None
    g = L.grid(lon, lat, 150, 10.); o = []
    for s in (b[-1], a[0]):
        k = np.stack([L.read(s['href'][x], 'sentinel-2-l2a', g).astype('f4') for x in L.BANDS]); k[k <= 0] = np.nan; o.append((k - s['off']) / 1e4)
    f = lambda im, t: L.panel(im, t, crop=300 - 1, res=10.)
    return [f(L.comp(o[0]), 'before'), f(L.comp(o[1]), 'after'), f(L.diff_dark(*o), 'brightness change'), f(L.diff_snow(*o), 'snow/ice change')], (b[-1]['id'], a[0]['id'])

def make(u, out):
    lon, lat, first, last = u.lon, u.lat, u['first'], u['last']
    d0 = f'{int(first[:4]) - 3}{first[4:]}'.replace('02-29', '02-28'); d1 = f'{int(last[:4]) + 2}{last[4:]}'.replace('02-29', '02-28')
    sc = [s for s in L.search(lon, lat, d0, d1, 70) if s['date'] <= first or s['date'] >= last]
    with ThreadPoolExecutor(16) as ex:
        for s, q in zip(sc, ex.map(lambda s: L.clear_frac(s, lon, lat), sc)): s['c'] = q
        B, A = choose(sc, first, last)
        im = dict(zip([s['id'] for s in B + A if s], ex.map(lambda s: L.scene(s, lon, lat), [s for s in B + A if s])))
    g = lambda s: im[s['id']] if s else np.full((4, 200, 200), np.nan, 'f4')
    lab = lambda t, s: t if s else t + ' none'
    order = [('B4 late summer', B[3]), ('B3 season like A1', B[2]), ('B2', B[1]), ('B1 last before', B[0]), ('A1 first after', A[0]), ('A2', A[1]), ('A3 season like B1', A[2]), ('A4 late summer', A[3])]
    L.sheet([L.panel(L.comp(g(s)), lab(t, s)) for t, s in order], 4, f'{out}/{u.code}_1.png')
    L.sheet([L.panel(L.comp(g(s)), lab(t, s), crop=100) for t, s in order], 4, f'{out}/{u.code}_2.png')
    pr = [('B1 to A1', B[0], A[0]), ('B3 to A1', B[2], A[0]), ('B4 to A4', B[3], A[3])]
    e, tr, n = L.grid(lon, lat); z = L.dem(e, tr, n, n)
    p = [L.panel(L.diff_dark(g(b), g(a)), 'brightness ' + t) for t, b, a in pr] + [L.panel(L.hill(z), 'hill shading')]
    p += [L.panel(L.diff_snow(g(b), g(a)), 'snow/ice ' + t) for t, b, a in pr] + [L.panel(L.height_map(z), 'height')]
    L.sheet(p, 4, f'{out}/{u.code}_3.png')
    s2 = s2_panels(lon, lat, first, last)
    if s2: L.sheet(s2[0], 4, f'{out}/{u.code}_4.png')
    return dict(code=u.code, **{f'B{i+1}': s and s['id'] for i, s in enumerate(B)}, **{f'A{i+1}': s and s['id'] for i, s in enumerate(A)}, s2=json.dumps(s2[1]) if s2 else '',
                cB1=B[0] and round(B[0]['c'], 2), cA1=A[0] and round(A[0]['c'], 2), wait_days=A[0] and L.days(A[0]['date']) - L.days(last))

if __name__ == '__main__':
    root = sys.argv[1]; todo = pd.read_csv(sys.argv[2]); out = sys.argv[3]; os.makedirs(out, exist_ok=True)
    with ThreadPoolExecutor(4) as ex: r = list(ex.map(lambda k: make(todo.loc[k], out), todo.index))
    pd.DataFrame(r).to_csv(sys.argv[4], index=False); print('sheets for', len(r), 'codes')
