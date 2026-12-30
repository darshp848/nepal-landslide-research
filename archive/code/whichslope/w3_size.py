"""whichslope, exploratory: are later events near an earlier scar smaller or larger than the rest? Main split, all listed later events."""
import sys
sys.path.insert(0, "./code/whichslope")
import warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from scipy.stats import mannwhitneyu
import w1_score as w

rows = []
for reg in w.END:
    c = w.cases[w.cases.region == reg]
    early, late = c[c.year <= 2004], c[c.year > 2004].copy()
    late["d"] = cKDTree(early[["x", "y"]].values).query(late[["x", "y"]].values)[0]
    rows.append(late[["region", "id", "year", "area_km2", "d", "slope"]])
d = pd.concat(rows)
d["near500"] = d.d <= 500
d.to_csv(w.OUT + "later_events_size.csv", index=False)
out = []
out.append(str(d.groupby("near500").area_km2.describe().round(2)))
big = d.area_km2 >= d.area_km2.quantile(0.75)
out.append(f"largest quarter (>= {d.area_km2.quantile(0.75):.2f} km2): {int((big & d.near500).sum())} of {int(big.sum())} within 500 m of an earlier event")
big1 = d.area_km2 >= 1.0
out.append(f"1 km2 or larger: {int((big1 & d.near500).sum())} of {int(big1.sum())} within 500 m; {int((big1 & (d.d<=2000)).sum())} within 2 km")
out.append("Mann-Whitney p, area near vs far: %.3f" % mannwhitneyu(d.area_km2[d.near500], d.area_km2[~d.near500]).pvalue)
print("\n".join(out))
open(w.OUT + "after_the_fact.txt", "a", encoding="utf-8").write("\n== (d) exploratory: size (area_km2 column) of later events near and far from an earlier event\n" + "\n".join(out) + "\n")
