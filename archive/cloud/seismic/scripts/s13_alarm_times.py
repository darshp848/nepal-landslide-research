"""When could each broadband/accelerometer station have raised the alarm on 26 Aug 2026? Frozen rules plus simple threshold crossings."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from s4_features import load, features, sens
from s5_run_detector import RULES
import detector, pandas as pd, glob
rows = []
for net, sta, loc, ch, km, lat_s in (("NK","KKN","--","BHZ",59.3,20), ("NQ","KTNP2","01","HNZ",67.2,None), ("NQ","KNSET","01","HNZ",73.7,None), ("IO","EVN","--","HHZ",131.4,None), ("IN","SHL","--","HHZ",697.0,7)):
    f = [x for x in glob.glob(f"{CACHE}/{net}.{sta}/*{ch}.20260826T000000.86400.mseed")][0]; t0, sr, x = load(f)
    x = x[: int(4 * 3600 * sr)]
    if ch == "HNZ":
        b = np.isnan(x); x = np.where(b, np.nanmedian(x), x); x = x - x.mean()
        from scipy.signal import butter, sosfilt
        x = np.cumsum(sosfilt(butter(2, 0.01, "high", fs=sr, output="sos"), x)) / sr
    F = features(x, sr, sens(f"{net}.{sta}")); lp, sp = F["lp1"], F["sp"]; bad = F["bad"]; raw = F["gap"].copy(); raw[:300] = True
    r = dict(station=f"{net}.{sta}", distance_km=km, stream_delay_s=lat_s if lat_s else "not live (hours to weeks)")
    for tag, bd in (("", bad), (" (gaps ignored, exploratory)", raw)):
        bl, bs = detector.background(lp, bd), detector.background(sp, bd); i0 = int(OT - t0)
        for rn, R in RULES.items():
            a = [i - i0 for i in detector.detect(lp, sp, bd, bl, bs, **R) if 0 <= i - i0 <= 600]; r[f"{rn} alarm, s after 02:52:10{tag}"] = a[0] if a else "missed"
        if tag:
            for nm, v, b, th in (("SP 3x", sp, bs, 3), ("SP 10x", sp, bs, 10), ("LP 5x", lp, bl, 5), ("LP 20x", lp, bl, 20)):
                h = np.flatnonzero(v[i0:i0 + 600] >= th * b[i0]); r[f"{nm} noise, s"] = h[0] if len(h) else "never"
    rows.append(r)
D = pd.DataFrame(rows); D.to_csv("alarm_times.csv", index=False); print(D.T.to_string())
