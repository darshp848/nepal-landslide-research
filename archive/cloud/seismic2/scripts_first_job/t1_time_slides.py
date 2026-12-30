"""T1 (exploratory, separately named): time-slide background for the E1 two-station event count."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e1_two_station import *
import pickle
SH = [s for a in range(60, 601, 30) for s in (a, -a)]
def one(d):
    K, E = snr(env("NK", "KKN", "BHZ", d)), snr(env("IO", "EVN", "HHZ", d)); o = {}
    for s in [0] + SH:
        e = events(K, np.roll(E, -int(s / DT)), 21.8); o[s] = e[:, :2]
    return d, float((np.isfinite(K) & np.isfinite(E)).mean() * 24), o
if __name__ == "__main__":
    D = [(T("2026-07-01") + 86400 * i).strftime("%Y%m%d") for i in range(76)]
    with mp.Pool(2) as p: R = p.map(one, D, chunksize=2)
    pickle.dump(R, open(CACHE + "/t1.pkl", "wb")); rows = []
    for s in [0] + SH:
        fin = [e for d, h, o in R for e in o[s] if d == "20260826" and e[0] < 10270] + [e for d, h, o in R for e in o[s] if d == "20260825" and e[0] >= 86400 - 530]
        al = np.array([e[1] for d, h, o in R if d != "20260826" for e in o[s]]); fin = np.array([e[1] for e in fin]); rows.append((s, (fin >= 2).sum(), (fin >= 3).sum(), (al >= 2).sum(), (al >= 3).sum()))
    X = pd.DataFrame(rows, columns="extra_shift_s final3h_ge2 final3h_ge3 summer_ge2 summer_ge3".split()); X.to_csv("t1_time_slides.csv", index=False)
    s = X[X.extra_shift_s != 0]; print("hours", sum(h for d, h, o in R)); print("true lag", X.iloc[0].to_dict()); print(s.describe().loc[["mean", "std", "min", "max"]].round(2).to_string()); print("DONE")
