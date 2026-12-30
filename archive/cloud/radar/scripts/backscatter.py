"""Section B of preregistered_tests.md. Builds patch series, then S1, S2, S3, placebo years, detection limits and the positive control."""
import glob
import json
import os
import re
import sys

import numpy as np
import pandas as pd

import controls as C

D = C.D
OR = {85: "85A", 19: "19D", 121: "121D"}
FAIL = pd.Timestamp("2026-08-26T02:52:10")
RES = os.environ.get("RADAR_OUT", "../")


def series(srcfile=None, tag=""):
    """Mean gamma0 (dB) per date for the source (column 0) and each control, using only pixels imaged in that orbit."""
    q = np.load(D + "controls.npz")
    sm = q["src"]
    if srcfile is not None:
        sm = np.load(srcfile)
    items = {i["id"]: i for i in json.load(open(D + "rtc_items.json"))}
    disc = q["disc"] > 0
    k = disc.shape[0] // 2
    rc = [(int((C.T40.f - y) / C.RES), int((x - C.T40.c) / C.RES)) for x, y in q["xy"]]
    H, W = C.SH
    out = {}
    idx = {}
    for o, n in OR.items():
        img = np.load(D + f"img40_{n}.npy")
        l = [np.flatnonzero((sm & img).ravel())]
        for r, c in rc:
            m = np.zeros((H, W), bool)
            m[r - k:r + k + 1, c - k:c + k + 1] = disc
            l.append(np.flatnonzero((m & img).ravel()))
        idx[o] = l
    rows = {}
    for f in sorted(glob.glob(D + "rtc40/*.npy")):
        if f.endswith(".tmp.npy"):
            continue
        b = os.path.basename(f)[:-4]
        i, pol = items[b[:-3]], b[-2:]
        a = np.load(f).ravel().astype("float64")
        v = np.array([np.nan if len(j) == 0 or np.isfinite(a[j]).mean() < .99 else np.nanmean(a[j]) for j in idx[i["orbit"]]])
        # two frames of one pass share a date: a patch takes its value from whichever frame holds it whole (their mean if both do)
        rows.setdefault((i["orbit"], pol, i["t"][:10]), []).append((i["t"], v))
    with np.errstate(all="ignore"):
        import warnings
        warnings.simplefilter("ignore", RuntimeWarning)
        rows = {k: (l[0][0], np.nanmean([x[1] for x in l], 0)) for k, l in rows.items()}
    for o, n in OR.items():
        for pol in ("vv", "vh"):
            ks = sorted(k for k in rows if k[0] == o and k[1] == pol)
            t = pd.to_datetime([rows[k][0][:19] for k in ks])
            out[(n, pol)] = pd.DataFrame(10 * np.log10(np.stack([rows[k][1] for k in ks])), index=t)
    frac = {OR[o]: [len(j) for j in idx[o]] for o in OR}
    pd.to_pickle((out, frac), D + f"series{tag}.pkl")
    return out, frac


def residuals(df):
    """Step 1: minus the median of the controls on the same date. Step 2 is done per date on request, so a year can be left out."""
    return df.sub(df[df.columns[1:]].median(axis=1), axis=0)


def normal(r, t, leave=None, half=24):
    """Median over 2016-2025 of passes within +-24 days of the same day of year."""
    ok = (r.index.year >= 2016) & (r.index.year <= 2025)
    if leave is not None:
        ok &= r.index.year != leave
    d = np.abs((r.index.dayofyear.values - t.dayofyear + 182.5) % 365 - 182.5)
    s = r[ok & (d <= half)]
    return s.median(axis=0), len(s)


def anomalies(r, t0, t1, leave=None):
    w = r[(r.index >= t0) & (r.index <= t1)]
    return pd.DataFrame([w.loc[t] - normal(r, t, leave)[0] for t in w.index], index=w.index)


def p_rank(v):
    """Two-sided: share of controls with |value| at least as large as the source's, counting the source."""
    c = v[1:][np.isfinite(v[1:])]
    if not np.isfinite(v[0]):
        return np.nan, len(c)
    return (1 + (np.abs(c) >= abs(v[0])).sum()) / (1 + len(c)), len(c)


def trend(a):
    x = (a.index - a.index[0]).total_seconds().values / 86400 / 30
    x = x - x.mean()
    return (a.sub(a.mean())).mul(x, axis=0).sum() / (x ** 2).sum()


def main(tag=""):
    out, frac = pd.read_pickle(D + f"series{tag}.pkl")
    bar = 0.05 / 6
    rows, plc, an = [], [], {}
    for (o, pol), df in out.items():
        use = [0] + [j for j in df.columns[1:] if np.isfinite(df[j]).mean() > .9 and frac[o][j] >= .2 * 491]
        r = residuals(df[use])
        a = anomalies(r, pd.Timestamp("2026-07-01"), FAIL)
        assert a.index.max() < FAIL
        an[(o, pol)] = a
        s1 = a.mean().values
        s2 = trend(a).values
        s3 = (a.iloc[-1] - a.iloc[-4:-1].mean()).values
        ac = np.abs(s1[1:])
        row = dict(orbit=o, pol=pol.upper(), n_scenes=len(df), n_scenes_2016_2025=int((df.index.year <= 2025).sum()), n_pass_window=len(a), first=str(a.index[0].date()), last=str(a.index[-1].date()),
                   n_controls=len(use) - 1, src_px=frac[o][0])
        for nm, v in (("S1", s1), ("S2", s2), ("S3", s3)):
            p, _ = p_rank(v)
            row.update({nm: v[0], "p_" + nm: p, "ctl95_" + nm: np.nanpercentile(np.abs(v[1:]), 95), "ctl9917_" + nm: np.nanpercentile(np.abs(v[1:]), 99.17)})
        row["alarm_S1"] = row["p_S1"] < bar
        row["ctl_share_ge_src_S1"] = float(np.mean(ac >= abs(s1[0])))
        # positive control: first pass after the collapse
        post = r[(r.index > FAIL)]
        t = post.index[0]
        v = (post.loc[t] - normal(r, t)[0]).values
        row.update(post_date=str(t.date()), post_dB=v[0], p_post=p_rank(v)[0], ctl9917_post=np.nanpercentile(np.abs(v[1:]), 99.17))
        rows.append(row)
        for y in range(2017, 2026):
            b = anomalies(r, pd.Timestamp(f"{y}-07-01"), pd.Timestamp(f"{y}-08-26T02:52:10"), leave=y)
            if len(b):
                v = b.mean().values
                plc.append(dict(orbit=o, pol=pol.upper(), year=y, n_pass=len(b), S1=v[0], p=p_rank(v)[0], ctl95=np.nanpercentile(np.abs(v[1:]), 95)))
    R, P = pd.DataFrame(rows), pd.DataFrame(plc)
    R.to_csv(RES + f"backscatter_tests{tag}.csv", index=False, float_format="%.4g")
    P.to_csv(RES + f"backscatter_placebo_years{tag}.csv", index=False, float_format="%.4g")
    pd.to_pickle(an, D + f"anom{tag}.pkl")
    pd.set_option("display.width", 250, "display.max_columns", 50)
    print(R.T.to_string())
    print(P.pivot_table(index="year", columns=["orbit", "pol"], values="S1").round(2))
    print(P.pivot_table(index="year", columns=["orbit", "pol"], values="p").round(3))
    print("placebo false alarms", int((P.p < bar).sum()), "of", len(P))
    # false-alarm rate of the fixed bar on the controls themselves: each control tested against the rest
    return R, P


if __name__ == "__main__":
    globals()[sys.argv[1]](*([None, sys.argv[2]] if len(sys.argv) > 2 and sys.argv[1] == "series" else sys.argv[2:]))
