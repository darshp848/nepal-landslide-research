import numpy as np
from io import StringIO
from pathlib import Path

path = Path("models.csv")
source = path if path.is_file() else StringIO("""site,track,fixed_mm,east_days,north_days,down_days
P523,048,25.99,78.4066,-23.7582,118.4228
P523,098,25.449,-91.3496,-23.1125,108.8901
P523,149,17.818,81.528,-25.7947,84.1892
""")
data = np.genfromtxt(source, names=True, delimiter=",", encoding="utf-8",
                     dtype=None, converters={1: str})
rows = data[data["site"] == "P523"]
rows = rows[np.argsort(rows["track"])]
assert rows["track"].tolist() == ["048", "098", "149"]
y = rows["fixed_mm"]
los = np.column_stack([rows[k] for k in ("east_days", "north_days", "down_days")])

def rate(x, y):
    return max(0.0, (x @ y) / (x @ x))

def rms(pred):
    return np.sqrt(np.mean((pred - y)**2))

models = [
    ("footprint", 10, 30.1),
    ("source", 19, 37.7),
    ("dem30m", 17.643, 29.867),
    ("q25", -1.03, 30.1),
    ("q75", 21.99, 30.1),
    ("north", 0, 30.1),
    ("vertical", 0, 90),
]
print("model,az_deg,slope_deg,x048_d,x098_d,x149_d,mm_day,h144_mm,"
      "fit048,fit098,fit149,rms_mm,loo048,loo098,loo149,loo_rms_mm")
for name, az, slope in models:
    a, s = np.deg2rad([az, slope])
    direction = np.array([np.cos(s)*np.sin(a), np.cos(s)*np.cos(a), np.sin(s)])
    if name == "vertical":
        direction = np.array([0., 0., 1.])
    x = los @ direction
    r = rate(x, y)
    fit = x * r
    horizontal = 144 * r * np.hypot(*direction[:2])
    loo = np.empty_like(y)
    for i in range(len(y)):
        keep = np.arange(len(y)) != i
        loo[i] = x[i] * rate(x[keep], y[keep])
    values = [*x, r, horizontal, *fit, rms(fit), *loo, rms(loo)]
    print(name, az if name != "vertical" else "", slope,
          *(f"{v:.5f}" for v in values), sep=",")
