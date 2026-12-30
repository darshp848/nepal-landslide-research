"""Discovery case only (Langtang): what HyP3 burst coherence (20 m, 5x1 looks) reads on fully changed ground, on glacier ice and on ordinary rock.
Used to set the 'usable' limit of the registered coherence test before any other case is opened."""
import numpy as np

import rule
from s1 import D

T = rule.terrain()
src, ice = T["src"] >= .5, T["rgi"] >= .5
for tr, p in ((19, "T019_20260824_20260905"), (121, "T121_20260819_20260831"), (19, "T019_20260812_20260824"), (121, "T121_20260807_20260819"), (19, "T019_20260719_20260731")):
    z = np.load(D / "hyp" / f"{p}.npz")
    c = np.where(z["n"] >= 8, z["coh"], np.nan)
    v = (T[f"vis{tr}"] >= .5)
    far = (T["dist"] > 5000) & v
    f = lambda m: "%.2f (10-90 %%: %.2f-%.2f)" % (np.nanmean(c[m]), *np.nanpercentile(c[m], [10, 90]))  # noqa: E731
    print(p, "| scar rock", f(src & v & ~ice), "| scar ice", f(src & v & ice), "| far ice, steep", f(far & ice & (T["slope"] > 25)), "| far rock, steep", f(far & ~ice & (T["slope"] > 25)))
