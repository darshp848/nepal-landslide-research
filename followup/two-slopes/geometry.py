from io import StringIO
from pathlib import Path
import numpy as np

path = Path("models.csv")
source = path if path.is_file() else StringIO("""site,track,period,days,edges,all_pixels,common_pixels,min_needed,changing_mm,fixed_mm,fixed25,fixed75,positive,controls,max_abs_ctrl,slope_days,down_days,east_days,north_days
P179,048,common,108,8,41,11,17,24.075,18.342,11.959,36.496,11,3,14.1,68.0336,88.2465,59.5785,-18.082
P179,098,common,120,9,41,10,17,31.844,22.482,5.795,36.024,8,4,8.64,56.5253,91.4661,-75.3266,-18.9698
P523,048,common,144,11,20,17,8,36.167,25.99,17.568,42.662,16,5,16.74,50.9273,118.4228,78.4066,-23.7582
P523,098,common,144,11,20,19,8,25.263,25.449,15.831,35.225,17,4,9.9,21.1938,108.8901,-91.3496,-23.1125
P523,149,common,120,9,24,19,10,28.489,17.818,9.806,32.151,17,7,14.78,32.4925,84.1892,81.528,-25.7947
""")
data = np.genfromtxt(source, delimiter=",", names=True, dtype=None,
                     encoding="utf-8", converters={1: str})

def rms(v):
    return np.sqrt(np.mean(v**2))

print("site,set,support,model,mm_day,rms_mm,p048,p098,p149,loo_mm,h098")
for site in ("P179", "P523"):
    rows = data[data["site"] == site]
    for label in (["primary", "all"] if site == "P523" else ["primary"]):
        group = rows if label == "all" else rows[rows["track"] != "149"]
        for support in ("changing", "fixed"):
            y = group[support + "_mm"]
            name = support
            if support == "fixed" and np.any(group["common_pixels"] < group["min_needed"]):
                name = "fixed_inadequate"
            for model in ("slope", "down"):
                x = group[model + "_days"]
                rate = (x @ y) / (x @ x)
                h = x**2 / (x @ x)
                pred = np.empty_like(y)
                for i in range(len(x)):
                    keep = np.arange(len(x)) != i
                    a, b = x[keep], y[keep]
                    pred[i] = x[i] * (a @ b) / (a @ a)
                p = dict(zip(group["track"], pred))
                values = [f"{p[t]:.3f}" if t in p else "" for t in ("048", "098", "149")]
                print(site, label, name, model, f"{rate:.5f}", f"{rms(y-x*rate):.3f}",
                      *values, f"{rms(y-pred):.3f}", f"{h[group['track']=='098'][0]:.3f}",
                      sep=",")
        matrix = np.column_stack([group[k+"_days"] for k in ("east", "north", "down")])
        matrix /= group["days"][:, None]
        n, d = matrix[:, 1:].T
        print(site, label, matrix.round(5), "N/D", (n/d).round(5),
              "cos", (n @ d) / (np.linalg.norm(n)*np.linalg.norm(d)),
              "singular values", np.linalg.svd(matrix, compute_uv=False))
