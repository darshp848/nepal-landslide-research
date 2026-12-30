import pandas as pd
import numpy as np

archive = {"P179": 34.108, "P523": 29.592}
df = pd.read_csv("radar.csv", dtype={"track": str})
df = df[df.why.eq("ok")].dropna(subset=["start", "end", "projection", "plane"])
for col in ("start", "end"):
    df[col] = pd.to_datetime(df[col], format="%Y%m%d")
df = df.sort_values("start")
df["days"] = (df.end - df.start).dt.days
assert (df.days > 0).all()
df["years"] = df.days * df.projection / 365.25
c = df[[f"c{i}" for i in range(8)]]
df["med"] = c.median(axis=1).where(c.count(axis=1) >= 4)
df["adj"] = df.plane - df.med
df["win"] = df.plane.gt(c.max(axis=1))
df["offset"] = df[[f"s{i}" for i in range(4)]].median(axis=1)
versions = ["plane", "ring", "raw", "adj"]
lo, hi = pd.Timestamp("2026-06-29"), pd.Timestamp("2026-12-17")
common = df[(df.start >= lo) & (df.end <= hi)]
rows = []
for period, data in [("all", df), ("pre", df[df.end <= lo]), ("common", common)]:
    for (site, track), g in data.groupby(["site", "track"]):
        m = g.dropna(subset=["adj"])
        weak = g.projection.abs().lt(.2).any()
        r = dict(period=period, site=site, track=track, n=len(g),
                 days=g.days.sum(), shared=g.start.isin(g.end).sum(),
                 weak=int(weak), positive=(g.plane > 0).sum(),
                 wins=m.win.sum(), matched=len(m), med=m.med.sum())
        for v in versions:
            h = g.dropna(subset=[v])
            r[v] = h[v].sum(min_count=1)
            r[v+"_v"] = r[v] / h.years.sum()
        r["flips"] = "/".join(str((g[v]*g.plane < 0).sum())
                              for v in versions[1:])
        r["ion"] = (g.ring*g.raw < 0).sum()
        r["offset"] = g.offset.sum()
        if period == "common":
            pair = g.dropna(subset=["c2"])
            r["c2_n"] = len(pair)
            r["c2"] = pair.c2.sum()
            r["paired"] = pair.plane.sum()
            early = g[g.end <= "2026-09-30"]
            r["early_d"] = early.days.sum()
            r["early"] = early.plane.sum()
            ref = common[(common.site == site) & (common.track == "048")]
            for v in versions:
                speed = ref[v].sum() / ref.years.sum()
                error = g[v] - speed*g.years
                if v == "plane":
                    r["pred"] = speed*g.years.sum()
                    r["rms"] = np.sqrt((error**2).mean())
                    r["arch_res"] = g.plane.sum() - archive[site]*g.years.sum()
                r[v+"_res"] = error.sum() if track != "048" else 0
        rows.append(r)
print(pd.DataFrame(rows).to_csv(index=False, float_format="%.2f"), end="")
