"""B veto. An alarm stands only if 5-10 Hz shaking at KKN also rose: largest 10-s RMS between onset and max(alarm, onset + 40 s), divided by the median 10-s RMS of the 300 s that end 10 s before onset, must be >= k.
Distant earthquakes lose their high frequencies on the way; nearby sources do not. Stages: design (2020-2023), test (2024-2025, 2026, slides)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b2_veto_measures import *
from b1_run_collapse import _M
def measure(on, al):
    end = max(al, on + 40); st = day_seg(on - 700, end + 5)
    if not st: return np.nan
    st.sort(); st.merge(fill_value="interpolate"); tr = st[0]; sr = tr.stats.sampling_rate; x = tr.data.astype("f8"); x -= np.median(x); t0 = tr.stats.starttime.timestamp
    c = np.cumsum(np.r_[0, filt(x, sr, 5, 10, 4) ** 2]); f = lambda t: np.sqrt((c[np.clip(((t - t0) * sr).astype(int), 0, len(x))] - c[np.clip(((t - 10 - t0) * sr).astype(int), 0, len(x))]) / (10 * sr))
    if tr.stats.endtime.timestamp < end - 2 or on - t0 < 330: return np.nan
    return f(np.arange(on + 2, end + .5)).max() / (np.median(f(np.arange(on - 300, on - 9))) + 1e-30)
def table(A): return A.assign(hf_rise=[measure(T(o).timestamp, T(a).timestamp) for o, a in zip(A.onset_utc, A.alarm_utc)])
if __name__ == "__main__":
    A = pd.read_csv("b1_alarms.csv"); C = pd.read_csv("b1_counts.csv").set_index("year").usable_days_unseen
    if sys.argv[1] == "design":
        D = table(A[(A.year <= 2023) & A.unseen & ~A.real_slide]); D.to_csv("b3_design_alarms.csv", index=False); L = pd.read_csv(CACHE + "/veto_local_2020_2023.csv"); L = L[L.hf_40.notna() & (L.snr_b2_40 > 3)]
        L["hf_rise"] = [measure(T(o).timestamp, T(o).timestamp) for o in L.onset_utc]; d = C[C.index <= 2023].sum(); rows = []
        for k in (0, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10, 12, 15, 20, 30):
            r = dict(k=k, local_quakes_kept=round((L.hf_rise >= k).mean(), 3), local_within_1p2deg_kept=round((L[L.deg <= 1.2].hf_rise >= k).mean(), 3))
            for rn in RL: q = D[D.rule == rn]; n = int((~(q.hf_rise < k)).sum()); r[rn + "_false"] = n; r[rn + "_per_30d"] = round(30 * n / d, 2); e = q[q.cause == "distant earthquake"]; r[rn + "_distant_removed"] = round((e.hf_rise < k).mean(), 2); r[rn + "_other_removed"] = round((q[q.cause != "distant earthquake"].hf_rise < k).mean(), 2)
            rows.append(r)
        X = pd.DataFrame(rows); X.to_csv("b3_design_table.csv", index=False); print("design days", round(d, 1), "local quakes", len(L), "missing measure", int(D.hf_rise.isna().sum())); print(X.to_string())
    if sys.argv[1] == "test":
        k = 10.; X = table(A[(A.year >= 2024)].copy()); Q = A[(A.year <= 2023) & A.unseen].copy(); Q = table(Q); X = pd.concat([Q, X]); X["kept"] = ~(X.hf_rise < k); X.to_csv("b3_alarms_with_veto.csv", index=False); rows = []
        for nm, ys in (("design 2020-2023", range(2020, 2024)), ("TEST 2024-2025", (2024, 2025)), ("2024", (2024,)), ("2025", (2025,)), ("2026, unseen days", (2026,)), ("all unseen 2024-2026", (2024, 2025, 2026)), ("all unseen 2020-2026", range(2020, 2027))):
            d = C[C.index.isin(ys)].sum()
            for rn in RL:
                q = X[X.year.isin(ys) & X.unseen & ~X.real_slide & (X.rule == rn)]
                for v, z in (("unchanged", q), ("with veto", q[q.kept])):
                    if d: n = len(z); rows.append(dict(period=nm, rule=rn, version=v, usable_days=round(d, 1), false_alarms=n, per_30d=round(30 * n / d, 2), ci95_low=round(ci(n, d)[0], 2), ci95_high=round(ci(n, d)[1], 2), distant=int((z.cause == "distant earthquake").sum()), regional=int((z.cause == "regional earthquake").sum()), no_source=int((z.cause == "no catalogued source").sum())))
        R = pd.DataFrame(rows); R.to_csv("b3_false_alarms.csv", index=False); print(R.to_string())
        Z = []
        for nm, t in SL.items():
            for rn in RL:
                q = X[(X.rule == rn)]; ts = np.array([T(a).timestamp for a in q.alarm_utc]) - t.timestamp; q = q[(ts >= -15) & (ts <= 600)]
                r = dict(slide=nm, origin_utc=str(t)[:19], rule=rn, alarm_utc=q.alarm_utc.iloc[0] if len(q) else "missed", delay_s=round(T(q.alarm_utc.iloc[0]) - t) if len(q) else "", hf_rise=round(q.hf_rise.iloc[0], 1) if len(q) else "", stands_after_veto=bool(q.kept.iloc[0]) if len(q) else "")
                if len(q): r["delay_with_veto_s"] = round(max(T(q.alarm_utc.iloc[0]), T(q.onset_utc.iloc[0]) + 40) - t)
                Z.append(r)
        Z = pd.DataFrame(Z); Z.to_csv("b3_slides.csv", index=False); print(Z.to_string())
        s26 = X[(X.year == 2026) & ~X.unseen]; print("seen 2026 (25 May-15 Oct), false alarms kept:", s26[~s26.real_slide].groupby("rule").kept.agg(["size", "sum"]).to_dict())
