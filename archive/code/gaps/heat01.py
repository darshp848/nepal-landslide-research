"""HEAT01: rule in data/gaps/HEAT01.md. usage: python -X utf8 code/gaps/heat01.py list | run"""
import concurrent.futures as cf, csv, datetime as dt, hashlib, json, math, os, re, sys, urllib.request
import numpy as np
A, B = "data/forecast/catalogue.csv", "data/cloud/notquake/notquake_all/notquake/cases.csv"
W = "data/gaps/weather"


def km(a, b):
    p = math.pi / 180
    h = math.sin((b[0] - a[0]) * p / 2) ** 2 + math.cos(a[0] * p) * math.cos(b[0] * p) * math.sin((b[1] - a[1]) * p / 2) ** 2
    return 12742 * math.asin(min(1, h ** .5))


def cases():
    out = []
    for r in csv.DictReader(open(A, encoding="utf-8-sig")):
        if r["outcome"] == "catastrophic_failure" and re.fullmatch(r"\d{4}-\d\d-\d\d", r["failure_date"]) and r["lat"]:
            if re.search("mine|pit|Krakatau", r["name"] + r["process_type"], re.I):
                continue
            out.append(dict(name=r["name"], day=dt.date.fromisoformat(r["failure_date"]), lat=float(r["lat"]), lon=float(r["lon"]), type=r["process_type"], cold=(r["cryosphere"] or "none").lower() not in ("none", "no", "unknown", "")))
    for r in csv.DictReader(open(B, encoding="utf-8-sig")):
        if not re.match(r"\d{4}-\d\d-\d\d", r["time_utc"]) or not r["lat"] or not r["lon"]:
            continue
        out.append(dict(name=r["place"], day=dt.date.fromisoformat(r["time_utc"][:10]), lat=float(r["lat"]), lon=float(r["lon"]), type=r["type"], cold=False))
    keep = []
    for c in sorted(out, key=lambda c: c["day"]):
        c["cold"] = c["cold"] or bool(re.search("ice|glaci", c["type"], re.I)) or abs(c["lat"]) >= 55
        if not dt.date(1983, 1, 1) <= c["day"] <= dt.date(2026, 10, 31) or abs(c["lat"]) < 20 or re.search(r"\bmine\b|\bpit\b|Krakatau", c["name"], re.I):
            continue
        if km((c["lat"], c["lon"]), (28.288, 85.527)) < 20 and c["day"].year == 2026:
            continue
        twin = [k for k in keep if (km((c["lat"], c["lon"]), (k["lat"], k["lon"])) < 50 and abs((c["day"] - k["day"]).days) <= 3) or (km((c["lat"], c["lon"]), (k["lat"], k["lon"])) < 20 and (c["day"] - k["day"]).days <= 60)]
        if twin:
            twin[0]["cold"] |= c["cold"]
        else:
            keep.append(c)
    return keep


def weather(c):
    f = f"{W}/{c['lat']:.2f}_{c['lon']:.2f}.json"
    if not os.path.exists(f):
        u = f"https://power.larc.nasa.gov/api/temporal/daily/point?parameters=T2M,PRECTOTCORR&community=AG&latitude={c['lat']}&longitude={c['lon']}&start=19810101&end=20261031&format=JSON"
        for k in range(3):
            try:
                b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "research/1.0"}), timeout=60).read(); break
            except Exception as e:
                err = e
        else:
            return None
        open(f, "wb").write(b)
    p = json.load(open(f))["properties"]["parameter"]
    return {k: {d: v for d, v in p[k].items() if v > -900} for k in p}


def score(c, w, key, n):
    def m(day):
        v = [w[key].get((day - dt.timedelta(i)).strftime("%Y%m%d")) for i in range(1, n + 1)]
        v = [a for a in v if a is not None]
        return sum(v) / len(v) if len(v) >= .9 * n else None
    y0 = c["day"].year; Y, V = [], []
    for y in range(y0 - 10, y0 + 11):
        if y == y0:
            continue
        d = c["day"].replace(year=y, day=min(c["day"].day, 28) if c["day"].month == 2 else c["day"].day)
        for s in (-7, 0, 7):
            v = m(d + dt.timedelta(s))
            if v is not None:
                Y.append(y - y0); V.append(v)
    x = m(c["day"])
    if x is None or len(V) < 24:
        return None
    b, a = np.polyfit(Y, V, 1)                       # the trend line is taken at the event year, so x is compared with a
    r = np.array(V) - a - b * np.array(Y); e = x - a
    return float((r < e).mean() + .5 * (r == e).mean())


if __name__ == "__main__":
    C = cases(); print(len(C), "cases,", sum(c["cold"] for c in C), "in the cold-mountain group")
    if sys.argv[1] == "list":
        for c in C:
            print(c["day"], "cold" if c["cold"] else "    ", c["name"][:44], "|", c["type"][:50])
        sys.exit()
    print("rule", hashlib.sha256(open("data/gaps/HEAT01.md", "rb").read()).hexdigest()[:16], "code", hashlib.sha256(open(__file__, "rb").read()).hexdigest()[:16])
    os.makedirs(W, exist_ok=True)
    L = dict(name="Langtang 2026 (not in the test)", day=dt.date(2026, 8, 26), lat=28.288, lon=85.527, type="rock-ice", cold=True)
    with cf.ThreadPoolExecutor(5) as ex:
        D = list(ex.map(weather, C + [L]))
    M = [("T2M", 7), ("T2M", 30), ("PRECTOTCORR", 7), ("PRECTOTCORR", 30)]; rows = []
    for c, w in zip(C + [L], D):
        rows.append(dict(name=c["name"], day=str(c["day"]), cold=c["cold"], **{f"{k}_{n}": (score(c, w, k, n) if w else None) for k, n in M}))
    csvw = csv.DictWriter(open("data/gaps/heat01.csv", "w", newline="", encoding="utf-8"), rows[0]); csvw.writeheader(); csvw.writerows(rows)
    rng = np.random.default_rng(1)
    for g, sel in (("COLD MOUNTAINS (main)", [r for r in rows[:-1] if r["cold"]]), ("ALL", rows[:-1])):
        for k, n in M:
            u = np.array([r[f"{k}_{n}"] for r in sel if r[f"{k}_{n}"] is not None]); N = len(u)
            p = (np.sort(rng.random((100000, N)).mean(1)) >= u.mean()).mean(); hi = (u >= .9).mean()
            bs = np.percentile(rng.choice(u, (5000, N)).mean(1), [2.5, 97.5])
            print(f"{g:22s} {k}_{n:<3d} n={N} mean u {u.mean():.3f} ({bs[0]:.2f}-{bs[1]:.2f}) p={p:.4f} share>=0.9: {hi:.1%} ({(u >= .9).sum()}) share<=0.1: {(u <= .1).mean():.1%}")
    print("Langtang:", {k: round(v, 3) for k, v in rows[-1].items() if isinstance(v, float)}, "| weather missing for", sum(w is None for w in D))
