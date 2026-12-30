"""recheck: the two small tables that need no download. usage: python small_tables.py OUTDIR   (after nq_mine.py)
va_case_choice.csv = the 17 cases cut in other ways; notquake_counts.csv = my rerun against the published alarm seconds."""
import os, sys, pandas as pd
from scipy.stats import beta
PKT = os.environ.get("PKT", "./work/pkt"); OUT = sys.argv[1]
cp = lambda k, n: (0 if k == 0 else round(100 * beta.ppf(.025, k, n - k + 1)), 100 if k == n else round(100 * beta.ppf(.975, k + 1, n - k)))
c = pd.read_csv(PKT + "/netalarm/netalarm_cases.csv"); m = c[c.main_result].copy(); m["a"] = m.a_caught.astype(str).eq("True"); ty = m.case.isin([8, 9, 52, 53]); far = m.third_km > 200; one = m[m.case == 9]
am = m.case.isin([3, 24, 25, 40, 41, 42]); R = []
for lab, d in (("all 17", m), ("without the four Taiwan slides of one typhoon", m[~ty]), ("typhoon counted once", pd.concat([m[~ty], one])), ("third station within 200 km", m[~far]), ("third station within 200 km, typhoon once", pd.concat([m[~ty & ~far], one])),
               ("places the makers never used", m[~m.case.isin([3, 25, 41, 42])]), ("outside Alaska and western Canada", m[~am]), ("Alaska and western Canada", m[am]), ("Asia", m[m.case.isin([8, 9, 10, 30, 46, 52, 53])]), ("low volume estimate still 10 or more", m[~m.case.isin([32, 40, 42])])):
    k, n = int(d.a.sum()), len(d); R.append(dict(what=lab, k=k, n=n, pct=round(100 * k / n), lo=cp(k, n)[0], hi=cp(k, n)[1]))
R = pd.DataFrame(R); R.to_csv(OUT + "/va_case_choice.csv", index=False); print(R.to_string())
P = PKT + "/notquake/"; M = pd.read_csv(P + "cases_scored.csv").merge(pd.read_csv(P + "rulec_cases.csv"), on="case", how="left"); q = M[M.usable == True].merge(pd.read_csv(OUT + "/notquake_rerun.csv"), on="case", suffixes=("_o", "_m")); big = (q.volume_Mm3_o >= 10) & (q.near_km_o <= 150); S = []
for n in ("second_rule", "low_limit_variant", "rival", "rulec", "rulec_noveto"):
    o, x = q[n + "_o"], q[n + "_m"]; r = dict(rule=n, published=int(o[big].le(180).sum()), mine=int(x[big].le(180).sum()), identical_second=int(((o == x) | (o.isna() & x.isna())).sum()), of=len(q), at_or_after_start=int(x[big].between(0, 180).sum()))
    if n + "_in_service" in q: s = q[n + "_in_service"][big]; r.update(in_service_own_dead_time=int(s.le(180).sum()), in_service_0_180=int(s.between(0, 180).sum()))
    S.append(r)
S = pd.DataFrame(S); S.to_csv(OUT + "/notquake_counts.csv", index=False); print(S.to_string())
