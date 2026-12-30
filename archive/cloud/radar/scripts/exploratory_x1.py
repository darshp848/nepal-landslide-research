"""Exploratory test X1 as fixed in exploratory_X1_spec.md. The registered tests are untouched."""
import os

import numpy as np
import pandas as pd

import backscatter as B
import controls as C

D = C.D


def l1ball(V):
    """Project each row of V on the ball sum|w| <= 1."""
    A = np.abs(V)
    out = V.copy()
    big = A.sum(1) > 1
    if big.any():
        U = -np.sort(-A[big], 1)
        cs = np.cumsum(U, 1) - 1
        k = np.arange(1, V.shape[1] + 1)
        rho = (U - cs / k > 0).cumsum(1).argmax(1)
        th = cs[np.arange(len(U)), rho] / (rho + 1)
        out[big] = np.sign(V[big]) * np.maximum(A[big] - th[:, None], 0)
    return out


def fit(Y, X, allow, it=3000):
    """Constrained Lasso for many targets at once: Y (units x T), X (donors x T), allow (units x donors). Returns weights and intercepts."""
    xm, ym = X.mean(1, keepdims=True), Y.mean(1, keepdims=True)
    Xc, Yc = X - xm, Y - ym
    G, H = Xc @ Xc.T, Yc @ Xc.T
    L = np.linalg.eigvalsh(G)[-1]
    W = np.zeros((len(Y), len(X)))
    Z, t = W.copy(), 1.0
    for _ in range(it):
        N = l1ball(np.where(allow, Z - (Z @ G - H) / L, 0))
        t2 = (1 + np.sqrt(1 + 4 * t * t)) / 2
        Z, W, t = N + (t - 1) / t2 * (N - W), N, t2
    return W, (ym - W @ xm)[:, 0]


def d95(s, bar):
    """Smallest added change that puts 95 % of units beyond the bar, whichever sign is harder."""
    g = np.arange(0, 12, .01)
    r = []
    for sg in (1, -1):
        hit = np.array([(np.abs(s + sg * d) > bar).mean() for d in g])
        r.append(g[np.argmax(hit >= .95)])
    return max(r)


q = np.load(D + "controls.npz")
out, frac = pd.read_pickle(D + "series.pkl")
rows = []
for (o, pol), df in out.items():
    js = [j for j in df.columns[1:] if np.isfinite(df[j]).mean() > .9 and frac[o][j] >= .2 * 491]
    x = df[[0] + js]
    md = x.index.month * 100 + x.index.day
    x = x[(md >= 701) & (md <= 825) & (x.index < B.FAIL)]
    x = x[x[0].notna()]
    x = x.dropna(axis=1)
    js = list(x.columns[1:])
    A = x.values.T
    post = (x.index.year == 2026)
    xy = np.vstack([[355364, 3130032], q["xy"][np.array(js) - 1]])
    allow = np.hypot(xy[:, None, 0] - xy[None, 1:, 0], xy[:, None, 1] - xy[None, 1:, 1]) >= 1000
    # statistic A
    W, b = fit(A[:, ~post], A[1:][:, ~post], allow)
    sA = (A[:, post] - W @ A[1:][:, post] - b[:, None]).mean(1)
    pre = A[:, ~post] - W @ A[1:][:, ~post] - b[:, None]
    # statistic B, fitted under the null on every pass
    W, b = fit(A, A[1:], allow)
    u = np.abs(A - W @ A[1:] - b[:, None])
    T, k = u.shape[1], int(post.sum())
    S = np.stack([np.roll(u, r, 1)[:, -k:].mean(1) for r in range(T)], 1)
    pB = (S >= S[:, :1] - 1e-12).mean(1)
    # registered statistic on the same controls
    r = B.residuals(df[[0] + js])
    s1 = B.anomalies(r, pd.Timestamp("2026-07-01"), B.FAIL).mean().values
    barA, bar1 = np.percentile(np.abs(sA[1:]), 99.17), np.percentile(np.abs(s1[1:]), 99.17)
    rows.append(dict(orbit=o, pol=pol.upper(), n_controls=len(js), n_pass_before=int((~post).sum()), n_pass_2026=k, X1_source_dB=sA[0], X1_rank_p=B.p_rank(sA)[0], X1_conformal_p=pB[0], conformal_size_at_005=(pB[1:] <= .05).mean(),
                     X1_bar_dB=barA, S1_bar_dB=bar1, X1_d95_dB=d95(sA[1:], barA), S1_d95_dB=d95(s1[1:], bar1), donors_with_weight=float((np.abs(W[0]) > .01).sum()), fit_sd_dB=pre[0].std()))
R = pd.DataFrame(rows)
R["d95_change_pct"] = 100 * (R.X1_d95_dB / R.S1_d95_dB - 1)
R.to_csv(os.environ.get("RADAR_OUT", "../") + "exploratory_X1_results.csv", index=False, float_format="%.3g")
pd.set_option("display.width", 250, "display.max_columns", 50)
print(R.T.to_string())
d = R[R.orbit != "85A"]
print("useful by the written rule:", bool((d.d95_change_pct <= -20).all() and (d.conformal_size_at_005 <= .10).all()))
