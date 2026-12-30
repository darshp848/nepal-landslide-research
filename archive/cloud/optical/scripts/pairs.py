"""Track a list of same-orbit pairs: every zone and control, corrected on stable ground. Returns one row per pair and patch."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ol, track, controls_s2
P = controls_s2.centres()
NAMES = [n for n in P if n != "stable"]
JS = np.concatenate([P[n][:, 0] for n in P]); IS = np.concatenate([P[n][:, 1] for n in P]); LAB = np.concatenate([[n] * len(P[n]) for n in P])
E = (IS - IS.mean()) / 800.; N = (JS - JS.mean()) / 650.
CMIN = 0.6
_c = {}


def hp(f):
    if f not in _c:
        if len(_c) > 24: _c.pop(next(iter(_c)))
        nir, scl, t, i = track.load(f); a = track.hp(nir); _c[f] = (a, nir == 0, t)
    return _c[f]


def run(fa, fb, full=False):
    A, na, ta = hp(fa); B, nb, tb = hp(fb)
    e, n, c = track.shift(A, B, JS, IS); bad = na[JS, IS] | nb[JS, IS]; c = np.where(bad, 0, c)
    ok = (c >= CMIN) & (np.hypot(e, n) < 80); st = (LAB == "stable") & ok & (np.hypot(e, n) < 40)
    out = dict(a=ta[:10], b=tb[:10], fa=os.path.basename(fa), fb=os.path.basename(fb), nstable=int(st.sum()))
    if st.sum() < 100: return (out, None) if full else out
    pe, se = track.plane(E[st], N[st], e[st]); pn, sn = track.plane(E[st], N[st], n[st]); G = np.c_[np.ones(len(E)), E, N]
    e2, n2 = e - G @ pe, n - G @ pn; out.update(win_mad_e=round(se, 3), win_mad_n=round(sn, 3), shift_e=round(pe[0], 2), shift_n=round(pn[0], 2)); z = {}
    for k in NAMES:
        m = LAB == k; q = m & ok; fr = q.sum() / m.sum()
        z[k] = (round(float(np.median(e2[q])), 3), round(float(np.median(n2[q])), 3), round(float(fr), 2), round(float(np.median(c[m])), 2)) if fr >= .5 else (None, None, round(float(fr), 2), round(float(np.median(c[m])), 2))
    out["z"] = z
    return (out, (e2, n2, c)) if full else out


def rank_test(row, target, prefix, direction=281.):
    """Length of the target's motion against the controls whose ids start with prefix."""
    z = row.get("z") or {}; t = z.get(target)
    ctl = np.array([(v[0], v[1]) for k, v in z.items() if k[0] == prefix and k[1:].isdigit() and v[0] is not None], "f8").reshape(-1, 2)
    r = dict(a=row["a"], b=row["b"], n_ctl=len(ctl))
    if len(ctl): d = np.hypot(*ctl.T); r.update(ctl_med=np.median(d), ctl_p95=np.percentile(d, 95), ctl_max=d.max(), sd_e=1.4826 * np.median(abs(ctl[:, 0] - np.median(ctl[:, 0]))), sd_n=1.4826 * np.median(abs(ctl[:, 1] - np.median(ctl[:, 1]))))
    if t and t[0] is not None:
        L = np.hypot(t[0], t[1]); az = np.degrees(np.arctan2(t[0], t[1])) % 360; r.update(e=t[0], n=t[1], length=L, az=az, off_downslope=abs((az - direction + 180) % 360 - 180), valid=t[2])
        if len(ctl): r["rank"] = int((d > L).sum()) + 1
    return r
