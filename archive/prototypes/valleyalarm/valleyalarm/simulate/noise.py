"""Background noise. SIMULATED.

Spectrum between the low and high noise models of Peterson 1993 (USGS Open-File Report 93-322, public domain),
placed so that the level in our two bands matches a target. On top: slow changes in level (weather, day and
night), single-station long-period glitches, and short traffic bursts. Rates and sizes are ASSUMED unless noted.
"""
import numpy as np
from scipy.signal import butter, sosfreqz

# period (s), A, B: PSD in dB re 1 (m/s2)2/Hz = A + B log10(period), each row up to the next period
NLNM = np.array([[.1, -162.36, 5.64], [.17, -166.7, 0], [.4, -170., -8.3], [.8, -166.4, 28.9], [1.24, -168.6, 52.48], [2.4, -159.98, 29.81],
                 [4.3, -141.1, 0], [5., -71.36, -99.77], [6., -97.26, -66.49], [10., -132.18, -31.57], [12., -205.27, 36.16],
                 [15.6, -37.65, -104.33], [21.9, -114.37, -47.1], [31.6, -160.58, -16.28], [45., -187.5, 0], [70., -216.47, 15.7],
                 [101., -185., 0], [154., -168.34, -7.61], [328., -217.43, 11.9], [600., -258.28, 26.6], [1e4, -346.88, 48.75]])
NHNM = np.array([[.1, -108.73, -17.23], [.22, -150.34, -80.5], [.32, -122.31, -23.87], [.8, -116.85, 32.51], [3.8, -108.48, 18.08],
                 [4.6, -74.66, -32.95], [6.3, .66, -127.18], [7.9, -93.37, -22.42], [15.4, 73.54, -162.98], [20., -151.52, 10.01], [354.8, -206.66, 31.63]])
BLOCK_S = 21600


def model_db(table, period):
    i = np.clip(np.searchsorted(table[:, 0], period, "right") - 1, 0, len(table) - 1)
    return table[i, 1] + table[i, 2] * np.log10(period)


def _velocity_psd(f, u_lp, u_hf):
    p = 1 / np.clip(f, 1e-4, None)
    u = np.interp(np.log10(np.clip(f, 1e-4, None)), np.log10([0.08, 0.8]), [u_lp, u_hf])
    db = (1 - u) * model_db(NLNM, p) + u * model_db(NHNM, p)
    out = 10 ** (db / 10) / (2 * np.pi * np.clip(f, 1e-4, None)) ** 2
    return np.where(f < 0.002, 0.0, out)


def _solve(lp_nms, hf_nms, fs, lp_band=(0.015, 0.06), hf_band=(3.0, 8.0)):
    """Mixing numbers u that give the wanted RMS (nm/s) in each band."""
    f = np.fft.rfftfreq(int(2000 * fs), 1 / fs)
    df = f[1]
    out = []
    for band, target, which in ((lp_band, lp_nms, 0), (hf_band, hf_nms, 1)):
        sos = butter(3, (band[0], min(band[1], .45 * fs)), btype="band", fs=fs, output="sos")
        h2 = np.abs(sosfreqz(sos, f, fs=fs)[1]) ** 2 if band[0] < 0.45 * fs and band[1] > band[0] and band[0] < min(band[1], .45 * fs) else 0
        lo, hi = -1.0, 2.0
        for _ in range(40):
            m = (lo + hi) / 2
            u = (m, 0.5) if which == 0 else (0.5, m)
            r = np.sqrt((h2 * _velocity_psd(f, *u)).sum() * df) * 1e9
            lo, hi = (m, hi) if r < target else (lo, m)
        out.append((lo + hi) / 2)
    return tuple(out)


def _gauss(n, fs, u, rng):
    f = np.fft.rfftfreq(n, 1 / fs)
    a = np.sqrt(_velocity_psd(f, *u) * fs * n / 2)
    z = (rng.standard_normal(f.size) + 1j * rng.standard_normal(f.size)) / np.sqrt(2) * a
    return np.fft.irfft(z, n)


def station_noise(n_s, fs, lp_nms, hf_nms, rng, glitches_per_day=3.0, bursts_per_day=20.0, weather=0.25):
    """Vertical ground velocity in m/s, n_s seconds long."""
    n, nb, half = int(n_s * fs), int(BLOCK_S * fs), int(BLOCK_S * fs) // 2
    u = _solve(lp_nms, hf_nms, fs) if fs > 2.3 else (0.5, 0.5)
    out = np.zeros(n + nb + half)
    w = np.sin(np.pi * (np.arange(nb) + 0.5) / nb)          # equal-power overlap of independent blocks
    for i in range(0, n + half, half):
        k = i + nb
        if k > out.size:
            break
        out[i:k] += w * _gauss(nb, fs, u, rng)
    out = out[half:half + n]
    # slow change of level: a random walk that forgets in about 12 h
    m = int(n_s // 600) + 2
    a = np.exp(-600 / 43200)
    g = np.empty(m)
    g[0] = rng.normal()
    e = rng.normal(size=m) * np.sqrt(1 - a * a)
    for k in range(1, m):
        g[k] = a * g[k - 1] + e[k]
    out *= np.exp(weather * np.interp(np.arange(n) / fs, np.arange(m) * 600.0, g))
    days = n_s / 86400
    for _ in range(rng.poisson(glitches_per_day * days)):   # tilt or mass glitch seen by one instrument only
        i = int(rng.uniform(0, n))
        t = np.arange(min(int(200 * fs), n - i)) / fs
        tau = rng.uniform(8, 30)
        amp = lp_nms * 1e-9 * np.exp(rng.normal(np.log(10), 0.8)) * rng.choice([-1, 1])
        out[i:i + t.size] += amp * (1 - np.exp(-t / 2)) * np.exp(-t / tau) * np.cos(t / tau)
    for _ in range(rng.poisson(bursts_per_day * days)):     # vehicle, person, blast: short periods only, one station
        i, dur = int(rng.uniform(0, n)), rng.uniform(5, 60)
        t = np.arange(min(int(dur * fs), n - i)) / fs
        x = rng.standard_normal(t.size)
        x = np.diff(np.r_[0, x]) * np.sin(np.pi * t / dur) ** 2
        out[i:i + t.size] += x * hf_nms * 1e-9 * np.exp(rng.normal(np.log(8), 0.7))
    return out
