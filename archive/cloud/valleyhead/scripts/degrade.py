"""valleyhead: what would a cheap 4.5 Hz geophone beside a river catch? Uses tuning-part collapses only.
Real collapse records are shrunk or enlarged, moved to 5, 10, 20 km, passed through a geophone, and added to a real riverside record.
Assumed (guesses, not measured): loudness ~ volume^0.5 (also 0.33 and 1), electronic noise 3.5e-8 m/s rms.
Measured on the tuning part: loudness ~ distance^-1.05 (within one event), duration ~ volume^0.107 (weak; used)."""
import numpy as np, pandas as pd, json, os, vh, rules
from scipy.signal import resample_poly
P = json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/params.json')); SR = 50; BETA = 1.05
TPL = [('SED', 'CH', 'LAUCH', '2025-05-28', 9.57e6, 5.8), ('SED', 'CH', 'LKBD2', '2025-05-28', 9.57e6, 15.4), ('IRISDMC', 'UW', 'JCW', '2014-03-22', 8.3e6, 11.5), ('IRISDMC', 'UW', 'ASR', '2008-08-01', 1.7e6, 9.5)]
RIVER = ('IRISDMC', 'CC', 'KAUT', '2023-06-29')      # Kautz Creek, Mount Rainier: glacier stream in the melt season
def raw(dc, n, s, d):
    c, sr, x, ok = vh.load(vh.fetch(dc, n, s, d), d); sc, acc = vh.scale(n, s, c, d); assert not acc and ok.mean() > .95
    x = x / sc; g = np.gcd(SR, sr); return resample_poly(x, SR // g, sr // g).astype(np.float64)
def geophone(x, correct, elec, rng):
    n = len(x); m = int(2 ** np.ceil(np.log2(n))); f = np.fft.rfftfreq(m, 1 / SR); H = lambda f0, z: -(f ** 2) / (f0 ** 2 - f ** 2 + 2j * z * f0 * f + 1e-12)
    Y = np.fft.rfft(x, m) * H(4.5, .7) + np.fft.rfft(rng.normal(0, elec, n), m)
    if correct: Y = Y * H(1., .7) / np.where(np.abs(H(4.5, .7)) < 1e-4, 1e-4, H(4.5, .7))
    return np.fft.irfft(Y, m)[:n]
def run(sec_of, volumes, dists, alpha, river_gain, correct, sensor='geophone', starts=12, seed=1):
    rng = np.random.default_rng(seed); bg0 = raw(*RIVER) * river_gain; elec = 3.5e-8 if sensor == 'geophone' else 0.
    F = lambda x: geophone(x, correct, elec, rng) if sensor == 'geophone' else x
    y = F(bg0); A, C, S = vh.features('', SR, y, np.ones(len(y), bool), 1., False); N = float(np.nanmedian(A)); bgA = len(rules.rule_a(*rules.prepare(A, C, N), S, P['a'])), len(rules.rule_b(*rules.prepare(A, C, N), S, P['b']))
    out = []; t0s = rng.integers(3000, 86400 - 1000, starts)
    for dc, n, s, d, V0, R0 in TPL:
        w = raw(dc, n, s, d); on = sec_of[f'{n}.{s}']; w = w[(on - 20) * SR:(on + 280) * SR]; w = w * np.minimum(1, np.arange(len(w)) / (10 * SR)) * np.minimum(1, np.arange(len(w))[::-1] / (30 * SR))
        e = np.sqrt(np.convolve(w ** 2, np.ones(5 * SR) / (5 * SR), 'same')) + 1e-30; tt = np.arange(len(w)) / SR
        for V in volumes:
            c = (V / V0) ** .107; sh = np.interp((tt - 20) / c + 20, tt, e, right=0) / e; ww = w * np.minimum(sh, 50) * (V / V0) ** alpha       # shorter for small ones
            for R in dists:
                q = ww * (R0 / R) ** BETA; hit = [0, 0]
                for t in t0s:
                    x = bg0[(t - 2100) * SR:(t + 400) * SR].copy(); x[2080 * SR:2080 * SR + len(q)] += q[:len(x) - 2080 * SR]
                    a, c_, s_ = vh.features('', SR, F(x), np.ones(len(x), bool), 1., False); r, rc = rules.prepare(a, c_, N)
                    for i, al in enumerate((rules.rule_a(r, rc, s_, P['a']), rules.rule_b(r, rc, s_, P['b']))): hit[i] += any(2095 <= v <= 2190 for v in al)
                out.append(dict(template=f'{n}.{s}', V=V, R=R, alpha=alpha, river=river_gain, sensor=sensor + (' corrected' if correct else ''), a=hit[0] / starts, b=hit[1] / starts, noise_log10=N, river_alone_a=bgA[0], river_alone_b=bgA[1]))
    return pd.DataFrame(out)
