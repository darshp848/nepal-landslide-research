"""Open seismic stations near a place on a day.

    python3 -m core.stations FOLDER_WITH_FDSN_TEXT_FILES     rebuilds sources/stations.csv.gz (see SOURCES.md)

The table holds one line per station and unbroken listing period, for vertical short-period and broadband channels.
"Listed as open" does not prove that data exist for that minute.
"""
import csv, gzip, io, math, sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "sources"
TABLE = SRC / "stations.csv.gz"
_cells = None


def km(a, b, c, d):
    a, b, c, d = map(math.radians, (a, b, c, d))
    h = math.sin((c - a) / 2) ** 2 + math.cos(a) * math.cos(c) * math.sin((d - b) / 2) ** 2
    return 12742.0 * math.asin(min(1.0, math.sqrt(h)))


def load():
    global _cells
    if _cells is None:
        _cells = {}
        with gzip.open(TABLE, "rt", encoding="utf-8") as f:
            for code, la, lo, a, b in csv.reader(f):
                if code != "code":
                    la, lo = float(la), float(lo)
                    _cells.setdefault((math.floor(la), math.floor(lo)), []).append((code, la, lo, a, b))
    return _cells


def near(lat, lon, first, last, radius):
    """Stations within radius km, listed as open on at least one day of first..last -> [(km, code)] by distance."""
    cells = load()
    dla = radius / 110.0
    dlo = radius / (111.0 * max(0.05, math.cos(math.radians(min(89.0, abs(lat) + dla)))))
    out = {}
    for i in range(math.floor(lat - dla), math.floor(lat + dla) + 1):
        for j in range(math.floor(lon - dlo), math.floor(lon + dlo) + 1):
            for code, la, lo, a, b in cells.get((i, (j + 180) % 360 - 180), ()):
                if a <= last[:10] and b >= first[:10]:
                    d = km(lat, lon, la, lo)
                    if d <= radius and d < out.get(code, 1e9):
                        out[code] = d
    once = {}  # the same station is often listed under two networks
    for c, d in sorted(out.items()):
        once.setdefault((c.split(".")[1], round(d, 1)), c)
    return sorted((d, c) for (_, d), c in once.items())


def rebuild(folder):
    spans = {}
    for f in sorted(Path(folder).glob("*.txt")):
        for line in open(f, encoding="utf-8", errors="replace"):
            p = line.rstrip("\n").split("|")
            if len(p) < 17 or line.startswith("#"):
                continue
            try:
                key = (p[0].strip() + "." + p[1].strip(), round(float(p[4]), 4), round(float(p[5]), 4))
            except ValueError:
                continue
            if key[1] == key[2] == 0 or abs(key[1]) > 90 or abs(key[2]) > 180:
                continue
            spans.setdefault(key, []).append((p[15][:10], p[16][:10] or "2999-12-31"))
    rows = []
    for (code, la, lo), s in sorted(spans.items()):
        s.sort()
        cur = list(s[0])
        for a, b in s[1:]:
            if a <= cur[1]:
                cur[1] = max(cur[1], b)
            else:
                rows.append((code, la, lo, *cur))
                cur = [a, b]
        rows.append((code, la, lo, *cur))
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["code", "lat", "lon", "first", "last"])
    w.writerows(rows)
    with open(TABLE, "wb") as raw, gzip.GzipFile("", "wb", 9, raw, mtime=0) as z:
        z.write(buf.getvalue().encode())
    print(len(rows), "station periods,", len({r[0] for r in rows}), "stations")


if __name__ == "__main__":
    rebuild(sys.argv[1])
