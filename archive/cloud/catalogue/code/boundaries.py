"""How much do the main counts move when the unit boundaries change? Usage: python boundaries.py [out_folder]
Same data and rules, five ways of drawing the units. Written before the results were seen: the two finer and coarser stream sizes, a coarser one, and a plain square grid that ignores the terrain."""
import sys

import numpy as np
import pandas as pd

import build as B

F = sys.argv[1] if len(sys.argv) > 1 else "../"
CASES = [("half-basins, stream 1 km2 (used)", None, "halfbasin"), ("half-basins, stream 0.5 km2, min 0.05", dict(stream_km2=.5, min_km2=.05), "halfbasin"), ("half-basins, stream 2 km2", dict(stream_km2=2.), "halfbasin"),
         ("half-basins, stream 4 km2", dict(stream_km2=4.), "halfbasin"), ("squares of 700 m", None, "700")]
R, ref, L0 = [], None, None
for nm, par, how in CASES:
    p = {**B.U.P, **par} if par else None
    u, o, s, lab = B.main("/tmp/none/", p, how, light=True)
    st = np.array([""] + u.status.tolist())[lab]
    if ref is None:
        ref, L0 = set(u.unit_id), st
    both = (st != "") & (L0 != "")
    blind = u.status == "not_observable"
    ppl = u.people_within_10km_downstream == "yes"
    d = dict(units_drawn_as=nm, units=len(u), ground_km2=round(u.area_km2.sum()), median_km2=round(u.area_km2.median(), 2))
    for k in ("moving", "no_motion_above_limit", "not_observable", "not_yet_examined"):
        m = u.status == k
        d[k + "_n"], d[k + "_pct_units"], d[k + "_km2"], d[k + "_pct_area"] = int(m.sum()), round(100 * m.mean(), 1), round(u.area_km2[m].sum(), 1), round(100 * u.area_km2[m].sum() / u.area_km2.sum(), 1)
    d |= dict(unseen_above_people_n=int((blind & ppl).sum()), unseen_above_people_km2=round(u.area_km2[blind & ppl].sum(), 1), above_people_pct_units=round(100 * ppl.mean(), 1), units_of_failed_slope=len(s["scar_units"]),
              failed_slope_status="; ".join(f"{a} x{b}" for a, b in u[u.unit_id.isin(s["scar_units"])].status.value_counts().items()), same_ID_as_used_pct=round(100 * u.unit_id.isin(ref).mean(), 1), ground_with_same_status_pct=round(100 * (st == L0)[both].mean(), 1))
    R.append(d)
    print(d, flush=True)
pd.DataFrame(R).to_csv(F + "boundary_test.csv", index=False)
