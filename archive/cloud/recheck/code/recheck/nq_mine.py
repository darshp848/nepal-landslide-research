"""recheck, item 3: the one- and two-station rules, written again from their descriptions, on freshly downloaded records of ALL 49 tested collapses (32 in the marked group).
usage: python nq_mine.py OUTDIR"""
import sys
from va_glue import *
from scipy.signal import butter, sosfilt
from scipy.ndimage import maximum_filter1d
from va_cases import listing, centres
A, B = 4500, 1800
def grid(st, g, a):
    """one array on the sample grid, NaN in gaps, m/s"""
    fs = round(st[0].stats.sampling_rate); x = np.full(int((A + B) * fs), np.nan)
    for tr in st:
        if round(tr.stats.sampling_rate) != fs: continue
        i = int(round((tr.stats.starttime.timestamp - a) * fs)); d = np.ma.filled(tr.data.astype(float), np.nan); j = max(0, -i); i = max(i, 0); m = min(len(d) - j, len(x) - i)
        if m > 0: x[i:i + m] = d[j:j + m]
    return fs, x / g
def persec(y, fs, how): return how(y[:len(y) // fs * fs].reshape(-1, fs), 1)
def past(v, n, f): r = pd.Series(v).rolling(n, min_periods=1); return getattr(r, f)().values
def slowfast(x, fs):
    good = persec(np.isfinite(x), fs, np.all); med = np.nanmedian(x); z = np.where(np.isfinite(x), x - med, 0.)
    lp = sosfilt(butter(3, [.02, .05], "bandpass", fs=5, output="sos"), sosfilt(butter(4, 1., "lowpass", fs=fs, output="sos"), z)[::fs // 5])
    hp = sosfilt(butter(4, [1, 5], "bandpass", fs=fs, output="sos"), z); return good, z, np.abs(lp), persec(hp ** 2, fs, np.mean)
def two_station(near, sec):
    """L = largest slow swing of the past 60 s, H = largest 5-s RMS of the past 120 s, noise = their median 300 to 3,900 s ago, refreshed every 30 s"""
    q = []
    for fs, x in (near,) + ((sec,) if sec else ()):
        good, _, lp, h2 = slowfast(x, fs); n = len(good); L = past(persec(lp, 5, np.max)[:n], 60, "max"); H = past(np.sqrt(past(h2, 5, "mean")), 120, "max"); ok = past(good.astype(float), 300, "min") > 0; ok[:299] = False
        nz = []
        for v in (L, H):
            w = np.where(ok, v, np.nan); o = np.full(n, np.nan)
            for i in range(3900, n, 30):
                s = w[i - 3900:i - 300]
                if np.isfinite(s).sum() >= 1800: o[i:i + 30] = np.nanmedian(s)
            nz.append(o)
        q.append((L, H, *nz, ok & (np.nan_to_num(nz[0]) > 1e-9)))
    n = min(len(r[0]) for r in q); L, H, nL, nH, ok = [v[:n] for v in q[0]]
    with np.errstate(all="ignore"): s2 = q[1][0][:n] / q[1][2][:n] if sec else np.full(n, np.inf); ok = ok & (q[1][4][:n] if sec else True); R = np.log10(L / H); return L / nL, s2, H / nH, R, ok
def on(q, a, b, c):
    s1, s2, f, R, ok = q
    with np.errstate(all="ignore"): return (s1 >= a) & (s2 >= a) & (f >= b) & (R >= c) & ok
def rule_c(near):
    """onset: 1-5 Hz 10-s RMS first reaches 3 x background after 300 quiet s; within 120 s slow 30-s RMS >= 20 x and log ratio >= -0.25; then 5-10 Hz must have risen 10 x"""
    fs, x = near; good = persec(np.isfinite(x), fs, np.all); z = np.where(np.isfinite(x), x - np.nanmedian(x), 0.); f2 = lambda a, b, n=2: sosfilt(butter(n, [a, b], "bandpass", fs=fs, output="sos"), z)
    lp = np.sqrt(past(persec(f2(.02, .05) ** 2, fs, np.mean), 30, "mean")); sp = np.sqrt(past(persec(f2(1, 5) ** 2, fs, np.mean), 10, "mean")); bad = past((~good).astype(float), 300, "max") > 0
    bg = lambda v: pd.Series(np.where(bad, np.nan, v)).shift(60).rolling(1800, min_periods=400).median().values; bl, bs = bg(lp), bg(sp); out = []; last = -10**9
    with np.errstate(all="ignore"): up = (sp >= 3 * bs) & ~bad; busy = up | (lp >= 10 * bl); hot = (lp >= 20 * bl) & ~bad
    for i in np.flatnonzero(up & ~np.r_[False, up[:-1]]):
        if i - last < 1800 or i < 300 or busy[i - 300:i].any(): continue
        ml = ms = 0
        for j in range(i, min(i + 121, len(lp))):
            ml, ms = max(ml, lp[j]), max(ms, sp[j])
            if hot[j] and np.log10(ml / ms) >= -.25:
                last = j; rise = np.nan
                if 10 < fs / 2:
                    c = np.sqrt(past(f2(5, 10, 4) ** 2, 10 * fs, "mean"))[::fs]; e = max(j, i + 40); rise = c[i + 2:e + 1].max() / np.median(c[i - 300:i - 9])
                out.append((j, i, rise)); break
    return out
def one(r):
    t = U(r.time_utc).timestamp; o = dict(case=r.case, place=r.place, volume_Mm3=r.volume_Mm3, near=r.near, near_km=r.near_km, second=r.second); L = []
    try:
        for dc in centres(r.lat, r.lon): L += listing(dc, r.lat, r.lon, t)[1]
        def rec(name):
            for s in sorted([s for s in L if f"{s['net']}.{s['sta']}" == name], key=lambda s: (s["cha"][0] != "B", s["loc"], list(DC).index(s["dc"]))):
                g = gain(s, t)
                if not g or not g[0]: continue
                st = fetch([s], t - A, t + B)[code(s)]
                if st is not None and len(st):
                    fs, x = grid(st, g[1], t - A)
                    if np.isfinite(x[(A - 300) * fs:(A + 180) * fs]).all(): return s, (fs, x)
            return None, None
        s, n = rec(r.near); s2, m = rec(r.second) if isinstance(r.second, str) else (None, None); o.update(near_channel=s and code(s), second_channel=s2 and code(s2))
        if n is None: o["note"] = "no usable record found"; return o
        q = two_station(n, m); lo = A - int(max(60, r.time_error_s))
        for k, (a, b, c) in dict(second_rule=(10, 10, .025), low_limit_variant=(10, 10, -.2), rival=(10, 0, -99)).items():
            f = on(q, a, b, c); i = np.flatnonzero(f[lo:A + 601]); o[k] = int(i[0] + lo - A) if len(i) else None
            o[k + "_already_on"] = bool(f[lo - 1]) ; g = f.copy(); g[:3900] = False; al = []         # the same rule run from the start of the record with its own 30-minute dead time
            for j in np.flatnonzero(g):
                if not al or j - al[-1] >= 1800: al.append(j)
            w = [j - A for j in al if lo <= j <= A + 180]; o[k + "_in_service"] = int(w[0]) if w else None
        c = rule_c(n); w = [x for x in c if lo <= x[0] <= A + 600]; o["rulec_noveto"] = w[0][0] - A if w else None; k = [x for x in w if not x[2] < 10]; o["rulec"] = max(k[0][0], k[0][1] + 40) - A if k else None
    except Exception as e: o["note"] = repr(e)[:200]
    return o
if __name__ == "__main__":
    M = pd.read_csv(PKT + "/notquake/cases_scored.csv"); M = M[M.usable == True]
    with cf.ThreadPoolExecutor(4) as ex: R = pd.DataFrame(list(ex.map(one, M.itertuples())))
    R.to_csv(sys.argv[1] + "/notquake_rerun.csv", index=False); print(R.drop(columns=["place"]).to_string())
