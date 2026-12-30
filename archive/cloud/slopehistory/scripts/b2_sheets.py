"""History sheets for parts B and C. Same program for cases and like slopes; codes and relative years only.
Usage: b2_sheets.py MODE KEY.csv OUTDIR LOG.csv   MODE = B (barest look of the year, its change, four pictures) or C (the same plus Sentinel-2)"""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib as L
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation
from concurrent.futures import ThreadPoolExecutor
S, CROP, G = 308, 160, 6
SB = 258                                   # panel size of the yearly sheets, six years by six rows
QA = ThreadPoolExecutor(40); SR = ThreadPoolExecutor(20); BARE = ThreadPoolExecutor(24)

def pan(rgb, label, crop=CROP, size=S, res=30.):
    n = rgb.shape[0]; k = (n - crop) // 2; im = Image.fromarray(rgb[k:k + crop, k:k + crop]).resize((size, size), Image.BICUBIC)
    d = ImageDraw.Draw(im); c = size / 2; m = size / crop / res
    for km in (2., .5):
        r = km * 1000 * m
        if r < c * 1.3:
            for t in range(0, 360, 8 if km == 2 else 30): d.arc([c - r, c - r, c + r, c + r], t, t + (2.5 if km == 2 else 10), fill=(255, 255, 0))
    for q in ((c, 0, c, 7), (c, size - 7, c, size), (0, c, 7, c), (size - 7, c, size, c)): d.line(q, fill=(255, 0, 255), width=3)
    l = 1000 * m; d.line((size - 8 - l, size - 9, size - 8, size - 9), fill=(0, 0, 0), width=5); d.line((size - 7 - l, size - 9, size - 9, size - 9), fill=(255, 255, 255), width=2)
    f = L.ImageFont.truetype(L.FONT.path, 13); w = d.textlength(label, font=f); d.rectangle((0, 0, w + 6, 17), fill=(0, 0, 0)); d.text((3, 1), label, font=f, fill=(255, 255, 255)); return im

def put(rows, fn, size=S):
    w = max(len(r) for r in rows); im = Image.new('RGB', (w * size + (w - 1) * G, len(rows) * size + (len(rows) - 1) * G), (255, 255, 255))
    for i, r in enumerate(rows):
        for j, p in enumerate(r):
            if p is not None: im.paste(p, (j * (size + G), i * (size + G)))
    im.save(fn)

NONE = np.full((4, 200, 200), np.nan, 'f4')
def doy(d): return L.days(d) - L.days(d[:4] + '-01-01') + 1
def best(sc, target, weight=.002):
    """Sentinel-2: clearest picture near a target day; at least 60 % clear, else at least 35 % (marked 'part')"""
    for lim in (.6, .35):
        k = [s for s in sc if s['c'] >= lim]
        if k: return max(k, key=lambda s: (s['c'] - weight * abs(doy(s['date']) - target), s['id']))

DISC = L.disc(200, 2.5)
def haze(a):
    """share of the ground that looks like cloud or haze (bright in red, near and short-wave infrared, not snow), or has no data"""
    with np.errstate(invalid='ignore'):
        nd = (a[3] - a[0]) / np.maximum(a[3] + a[0], .03); c = (a[2] > .3) & (a[1] > .35) & (a[0] > .2) & (nd < .5)
    return c[DISC].mean(), (~np.isfinite(a[:3]).all(0))[DISC].mean()
def pickl(sc, target, lon, lat, weight=.002):
    """Landsat: try up to three pictures in order of flagged clearness and nearness to the target day; take the first with under 10 % haze,
    else the clearest of the three. Its clearness is the lower of the flag's and the picture's own; under 60 % it is marked 'part', under 35 % left out"""
    k = sorted([s for s in sc if s['c'] >= .35], key=lambda s: (-(s['c'] - weight * abs(doy(s['date']) - target)), s['id']))[:3]; o = []
    for s in k:
        try: a = L.scene(s, lon, lat)
        except Exception: continue                    # unreadable file at the archive: go to the next picture
        h, m = haze(a); s = dict(s, c=float(min(s['c'], 1 - h - m))); o.append((s, a))
        if h < .1 and s['c'] >= .6: return s, a
    o = [q for q in o if q[0]['c'] >= .35]
    return max(o, key=lambda q: q[0]['c']) if o else (None, None)

SEAS = [('Mar-May', 3, 5, 120), ('Jun-Aug', 6, 8, 215), ('Sep-Oct', 9, 10, 275), ('Nov-Dec', 11, 12, 315)]

def qa_ok(s, lon, lat):
    """pixels imaged and not flagged cloud or cloud shadow"""
    key = f"{L.WORK}/qm/{s['id']}_{lon:.4f}_{lat:.4f}.npy"; os.makedirs(L.WORK + '/qm', exist_ok=True)
    if os.path.exists(key): return np.load(key)
    q = L.read(s['href']['qa_pixel'], 'landsat-c2-l2', L.grid(lon, lat), True).astype(int)
    m = ~((q == 0) | (q & 1 > 0) | (q & 8 > 0) | (q & 16 > 0)); np.save(key, m); return m
def bare(sc, lon, lat):
    """barest clear look of the year, pixel by pixel: of all pictures at least 35 % clear (the two clearest of each month) keep the pixel with the
    highest (short-wave infrared - green) / (sum), so that rubble that lay on snow or ice in even one picture stays visible. Very dark pixels (shadow) lose 0.5; pixels that look like missed cloud, and two pixels round them, are left out."""
    use = []
    for m in range(1, 13): use += sorted([s for s in sc if s['c'] >= .35 and int(s['date'][5:7]) == m], key=lambda s: (-s['c'], s['id']))[:2]
    if not use: return None, None, 0
    best_i = np.full((200, 200), -9., 'f4'); out = np.full((4, 200, 200), np.nan, 'f4')
    for s in use:
        try: a, ok = L.scene(s, lon, lat), qa_ok(s, lon, lat)
        except Exception: continue
        with np.errstate(invalid='ignore'): cl = (a[3] > .28) & ((a[3] - a[0]) / np.maximum(a[3] + a[0], .03) < .6)      # bright and not snow: cloud that the flags missed
        ok = ok & np.isfinite(a).all(0) & ~binary_dilation(cl, iterations=2); i = (a[0] - a[3]) / np.maximum(a[0] + a[3] + .02, .04) - .5 * ((a[3] < .10) & (a[1] < .12))
        t = ok & (i > best_i); best_i[t] = i[t]; out[:, t] = a[:, t]
    i = np.where(best_i > -8, np.clip(best_i, -1, 1), np.nan); return out, i, len(use)

def make(u, out, mode):
    start = getattr(u, 'start', '1988-01-01'); lon, lat = u.lon, u.lat
    sc = L.search(lon, lat, start, u.cut, 70 if mode == 'B' else 75)
    for s, q in zip(sc, QA.map(lambda s: L.clear_frac(s, lon, lat), sc)): s['c'] = q
    ys = list(range(int(start[:4]), int(u.cut[:4]) + 1)); seas = SEAS; ref = 2
    job = [([s for s in sc if s['date'][:4] == str(y) and m0 <= int(s['date'][5:7]) <= m1], tg) for y in ys for _, m0, m1, tg in seas]
    got = list(SR.map(lambda j: pickl(j[0], j[1], lon, lat), job)); pick = {y: got[4 * i:4 * i + 4] for i, y in enumerate(ys)}
    comps = dict(zip(ys, BARE.map(lambda y: bare([s for s in sc if s['date'][:4] == str(y)], lon, lat), ys)))
    lab = {y: f'Y{i+1:02d}' for i, y in enumerate(ys)}; log = []; aut = None; pb = None; cols = []; autumns = []
    for y in ys:
        p = pick[y]; o, ix, nu = comps[y]
        c = [pan(L.comp(o if nu else NONE), f'{lab[y]} barest look' + ('' if nu else ' none'), size=SB)]
        if nu and pb: d = pb[1] - ix; c.append(pan(L.div(-d, np.isfinite(d), .6), f'{lab[y]} vs {lab[pb[0]]} newly bare', size=SB))
        else: c.append(pan(np.full((200, 200, 3), 128, 'u1'), f'{lab[y]} newly bare none', size=SB))
        if nu: pb = (y, ix if pb is None else np.where(np.isfinite(ix), ix, pb[1]))
        for (nm, *_), (s, k) in zip(seas, p): c.append(pan(L.comp(k if s else NONE), f"{lab[y]} {nm}" + ('' if s and s['c'] >= .6 else ' part' if s else ' none'), size=SB))
        a = p[ref][1]
        if a is not None: aut = (y, a); autumns.append(a)
        cols.append(c); p = [s for s, _ in p]
        log.append(dict(code=u.code, label=lab[y], year=y, n_in_barest=nu, barest_cover=float(np.isfinite(ix)[DISC].mean()) if nu else 0., n_pictures=sum(s is not None for s in p), clear=max([s['c'] for s in p if s], default=0), readable=bool(any(s and s['c'] >= .6 for s in p) or (nu and np.isfinite(ix)[DISC].mean() >= .6)),
                        **{f'id_{i}': s and s['id'] for i, s in enumerate(p)}, **{f'date_{i}': s and s['date'] for i, s in enumerate(p)}))
    for i in range(0, len(cols), 6): put([list(r) for r in zip(*cols[i:i + 6])], f'{out}/{u.code}_{i // 6 + 1:02d}.png', SB)
    if mode == 'C':
        s2 = L.search_s2(lon, lat, '2015-10-01', u.cut)
        for s, q in zip(s2, QA.map(lambda s: L.clear_s2(s, lon, lat), s2)): s['c'] = q
        g = L.grid(lon, lat, 240, 10.); r1, r2, r3, r4, pre = [], [], [], [], None
        for y in [y for y in ys if y >= 2016]:
            v = [s for s in s2 if s['date'][:4] == str(y)]; o = []
            for a, b, t in ((3, 8, 150), (9, 12, 290)):
                s = best([s for s in v if a <= int(s['date'][5:7]) <= b], t); k = np.full((4, 480, 480), np.nan, 'f4')
                if s: k = np.stack(list(SR.map(lambda x: L.read(s['href'][x], 'sentinel-2-l2a', g).astype('f4'), L.BANDS))); k[k <= 0] = np.nan; k = (k - s['off']) / 1e4
                o.append((s, k))
            f = lambda q, t: pan(q, t, crop=440, res=10.)
            for r, (s, k), nm in ((r1, o[0], 'spring'), (r2, o[1], 'autumn')): r.append(f(L.comp(k), f'{lab[y]} sharp {nm}' + ('' if s else ' none')))
            r3.append(f(L.diff_dark(pre, o[1][1]) if pre is not None else np.full((480, 480, 3), 128, 'u1'), f'{lab[y]} sharp autumn change')); r4.append(f(L.diff_snow(pre, o[1][1]) if pre is not None else np.full((480, 480, 3), 128, 'u1'), f'{lab[y]} sharp snow/ice change'))
            if o[1][0]: pre = o[1][1]
            for z in log:
                if z['year'] == y: z['s2_spring'], z['s2_autumn'] = (o[0][0] and o[0][0]['date']), (o[1][0] and o[1][0]['date']); z['readable'] = z['readable'] or any(s and s['c'] >= .6 for s, _ in o)
        for i in range(0, len(r1), 5): put([r1[i:i+5], r2[i:i+5], r3[i:i+5], r4[i:i+5]], f'{out}/{u.code}_S{i // 5 + 1}.png')
    e, tr, n = L.grid(lon, lat); z = L.dem(e, tr, n, n)
    last = autumns[-1] if autumns else NONE
    put([[pan(L.hill(z), 'hill shading, lines every 200 m', size=500), pan(L.height_map(z), 'height, green low, white high', size=500), pan(L.comp(last), 'last autumn picture', size=500)]], f'{out}/{u.code}_00.png', 500)
    # share of the 2 km circle that is glacier without snow or clean ice in a typical autumn picture is worked out later from these
    d = L.disc(200, 2.)
    if autumns:
        nd = np.nanmedian(np.stack([(q[3] - q[0]) / np.maximum(q[3] + q[0], .03) for q in autumns[-7:]]), 0); np.save(f'{L.WORK}/nd_{u.code}.npy', nd)
    print(u.code, len(sc), flush=True); return log

if __name__ == '__main__':
    mode, key, out, logf = sys.argv[1:5]; t = pd.read_csv(key); os.makedirs(out, exist_ok=True)
    with ThreadPoolExecutor(5) as ex: r = list(ex.map(lambda k: make(t.loc[k], out, mode), t.index))
    r = pd.DataFrame(sum(r, [])); r.to_csv(logf, index=False); print('codes', r.code.nunique(), 'readable years', round(r.readable.mean(), 3))
