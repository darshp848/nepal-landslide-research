"""Added check, not registered: 19D and 121D, VV and VH, S1 scaled by the controls' spread and averaged, for each year."""
import os

import numpy as np
import pandas as pd

import backscatter as B

out, frac = pd.read_pickle(os.environ["RADAR_DATA"] + "series.pkl")
rows = []
for y in range(2017, 2027):
    J = {}
    for (o, pol), df in out.items():
        if o == "85A":
            continue
        js = [j for j in df.columns[1:] if np.isfinite(df[j]).mean() > .9 and frac[o][j] >= .2 * 491]
        a = B.anomalies(B.residuals(df[[0] + js]), pd.Timestamp(f"{y}-07-01"), pd.Timestamp(f"{y}-08-26T02:52:10"), leave=y if y < 2026 else None)
        if len(a):
            s = a.mean()
            J[(o, pol)] = s / (1.48 * s.iloc[1:].abs().median())
    m = pd.concat(J.values(), axis=1).dropna().mean(axis=1)
    rows.append((y, len(J), m.iloc[0], *B.p_rank(m.values)))
t = pd.DataFrame(rows, columns=["year", "n_series", "combined_scaled_S1", "p", "n_controls"])
t.to_csv(os.environ.get("RADAR_OUT", "../") + "backscatter_combined_by_year.csv", index=False, float_format="%.3g")
print(t.to_string())
