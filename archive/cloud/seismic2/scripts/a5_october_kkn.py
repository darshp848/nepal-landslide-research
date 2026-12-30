"""A5 side check (exploratory): KKN alone before the October slide, window ended before the slide's own first shaking (22:37:35)."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from common import *
import s6_precursor as S6, pandas as pd, warnings
warnings.simplefilter("ignore"); rows = []
for y in S6.Y:
    o = S6.year("NK.KKN", y); ds = np.flatnonzero(np.isfinite(o["b1"]).reshape(-1, 8640).mean(1) > .5)
    for d in range(ds[0], ds[-1] + 1):
        t = o["t0"] + d * 86400 + 22 * 3600 + 38 * 60 + 25; day = T(t).isoformat()[:10]           # hours() ends 60 s earlier, at 22:37:25
        if day != "2026-10-10" and "2026-08-26" <= day <= "2026-08-27": continue
        rows.append(dict(day=day, **S6.hours(o, t)))
s, _ = S6.score(pd.DataFrame(rows).set_index("day"), "2026-10-10"); s.round(4).to_csv("october_slide_kkn_only.csv", index=False); print(s[["test", "value", "n_controls", "p"]].round(3).to_string())
