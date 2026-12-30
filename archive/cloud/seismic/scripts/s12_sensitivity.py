"""Item 5: smallest detectable slide. (a) registered scaling; (b) exploratory injection of the scaled 26 Aug KKN signal into real KKN noise."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from s5_run_detector import FEAT, RULES, fl, joined
import pandas as pd, detector, glob
G = {"21.UT60": 837., "21.UT55": 837.}     # gain missing from the open metadata, estimated from a distant earthquake against KKN
def noise(key, a=None, b=None, files=None):
    z = [np.load(f) for f in (files or fl(key, a, b))]; g = G.get(key, 1.)
    return {k: np.percentile(np.concatenate([q[k][~q["bad"]] for q in z]) / g, [50, 95]) for k in ("lp1", "sp")}
N = {"UT60 (25 km), 21 days 2023-26": noise("21.UT60", files=sorted(glob.glob(f"{FEAT}/21.UT60/*.86400.npz"))),
     "UT55 (48 km), 21 days 2023-26": noise("21.UT55", files=sorted(glob.glob(f"{FEAT}/21.UT55/*.86400.npz"))),
     "KKN (59 km), summer 2022": noise("NK.KKN", "2022-06-15", "2022-09-05"), "KKN (59 km), Jul-Aug 2026": noise("NK.KKN", "2026-07-01", "2026-08-25"),
     "EVN (131 km), Jul-Aug 2026": noise("IO.EVN", "2026-07-01", "2026-08-25")}
CAL = {"KKN (off-axis)": (59.3, 1.30e-5, 9.27e-6), "EVN (on-axis)": (131.4, 2.76e-5, 1.85e-5)}
rows = []
for r, nn in ((25, ["UT60 (25 km), 21 days 2023-26"]), (50, ["UT55 (48 km), 21 days 2023-26", "KKN (59 km), summer 2022", "KKN (59 km), Jul-Aug 2026"]), (100, ["KKN (59 km), summer 2022", "KKN (59 km), Jul-Aug 2026", "EVN (131 km), Jul-Aug 2026"])):
    for nm in nn:
        for cn, (r0, lp0, sp0) in CAL.items():
            for ex in (.5, 1.):
                lp, sp = lp0 * (r0 / r) ** ex, sp0 * (r0 / r)
                for A, rn in ((5, "sensitive"), (20, "primary")):
                    for i, pc in ((0, "median"), (1, "95th pct")):
                        v1, v2 = 100 * A * N[nm]["lp1"][i] / lp, 100 * 3 * N[nm]["sp"][i] / sp; v = max(v1, v2)
                        rows.append(dict(distance_km=r, noise_from=nm, calibrated_on=cn, decay=f"r^-{ex}", rule=rn, noise=pc, lp_noise_nm_s=round(N[nm]["lp1"][i] * 1e9, 1), sp_noise_nm_s=round(N[nm]["sp"][i] * 1e9, 1), min_volume_Mm3=round(v, 3), limited_by="LP" if v1 >= v2 else "SP", Ms_equiv=round(5.2 + np.log10(v / 100), 1)))
S_ = pd.DataFrame(rows); S_.to_csv("minimum_detectable_volume.csv", index=False)
print(S_[S_.noise == "median"].groupby(["distance_km", "noise_from", "rule"]).min_volume_Mm3.agg(["min", "median", "max"]).round(2)); print(S_[S_.noise == "95th pct"].groupby(["distance_km", "noise_from", "rule"]).min_volume_Mm3.agg(["min", "median", "max"]).round(2))
w = np.load(f"{FEAT}/NK.KKN/NK.KKN.--.BHZ.20260826T000000.86400.npz"); i0 = int(OT.timestamp - float(w["t0"])); L = 900; el = w["lp1"][i0:i0 + L].astype("f8"); es = w["sp"][i0:i0 + L].astype("f8")
rng = np.random.default_rng(3); out = []; RL = dict(RULES); RL["primary, 120 s window (exploratory)"] = dict(A=20, B=3, R=-0.25, W=120)
for nm, (a, b) in {"KKN noise summer 2022": ("2022-06-15", "2022-09-05"), "KKN noise Jul-Aug 2026": ("2026-07-01", "2026-08-25")}.items():
    t0, o = joined(fl("NK.KKN", a, b)); b1 = detector.background(o["lp1"], o["bad"]); b2 = detector.background(o["sp"], o["bad"]); n = len(o["sp"]); T0 = []
    while len(T0) < 400:
        k = int(rng.integers(4000, n - 2000))
        if not o["bad"][k - 700:k + L].any() and np.isfinite(b1[k]): T0.append(k)
    for V in (.3, 1, 2, 3, 5, 10, 20, 30, 50, 100, 200):
        for rn, R in RL.items():
            d = []
            for k in T0:
                s = slice(k - 700, k + L); lp, sp = o["lp1"][s].copy(), o["sp"][s].copy(); lp[700:] = np.hypot(lp[700:], el * V / 100); sp[700:] = np.hypot(sp[700:], es * V / 100)
                h = [x - 700 for x in detector.detect(lp, sp, np.zeros(len(lp), bool), b1[s], b2[s], **R) if x >= 700]; d.append(h[0] if h and h[0] <= 600 else np.nan)
            d = np.array(d); out.append(dict(noise=nm, volume_Mm3=V, rule=rn, detected=np.isfinite(d).mean(), median_alarm_s=np.nanmedian(d) if np.isfinite(d).any() else np.nan))
I = pd.DataFrame(out); I.to_csv("injection_test.csv", index=False); print(I.pivot_table(index="volume_Mm3", columns=["noise", "rule"], values="detected").round(2).to_string()); print(I[I.volume_Mm3.isin([10, 100])].to_string())
# false alarms of the exploratory window on both data sets
for a, b in (("2026-05-25", "2026-07-01"), ("2026-07-01", "2026-10-16"), ("2022-05-25", "2022-10-16"), ("2021-05-25", "2021-10-16")):
    t0, o = joined(fl("NK.KKN", a, b)); b1 = detector.background(o["lp1"], o["bad"]); b2 = detector.background(o["sp"], o["bad"]); dd = (~o["bad"]).sum() / 86400
    print(a, b, "days", round(dd, 1), {rn: [T(t0 + int(x)).isoformat()[5:19] for x in detector.detect(o["lp1"], o["sp"], o["bad"], b1, b2, **R)] if a[:4] == "2026" else len(detector.detect(o["lp1"], o["sp"], o["bad"], b1, b2, **R)) for rn, R in RL.items()})
