"""Which stations within 12 deg have channel metadata open on 26 Aug 2026, per data centre (channel level)."""
import csv, concurrent.futures as cf, warnings
warnings.filterwarnings("ignore")
from obspy import UTCDateTime as T
from obspy.clients.fdsn import Client
from obspy.geodetics import gps2dist_azimuth
LAT, LON = 28.2884, 85.5251
OUT = "./data/seismic/"
CENT = ["IRIS", "GEOFON", "ORFEUS", "RESIF", "BGR", "ETH", "INGV", "KOERI", "NOA", "ICGC", "LMU", "UIB-NORSAR",
        "IRISPH5", "RASPISHAKE", "BGS", "AUSPASS", "EMSC", "NIEP", "GEONET", "USP", "TEXNET"]


def one(c):
    try:
        cl = Client(c, timeout=60)
        if "station" not in cl.services:
            return c, "no station service", []
        inv = cl.get_stations(latitude=LAT, longitude=LON, maxradius=12, level="channel",
                              starttime=T("2026-08-26T00:00"), endtime=T("2026-08-27T00:00"))
    except Exception as e:
        return c, "ERR " + str(e).replace("\n", " ")[:110], []
    rows = {}
    for n in inv:
        for s in n:
            ch = sorted({(x.location_code + "." + x.code) for x in s if x.code[1] in "HNL" or x.code[1] == "P"})
            d, az, _ = gps2dist_azimuth(LAT, LON, s.latitude, s.longitude)
            k = (n.code, s.code)
            r = rows.setdefault(k, [c, n.code, s.code, s.latitude, s.longitude, s.elevation, round(d / 1e3, 1), round(az), set(),
                                    n.restricted_status or "", (s.site.name or "")[:40]])
            r[8].update(ch)
    return c, "ok", [r[:8] + [" ".join(sorted(r[8]))] + r[9:] for r in rows.values()]


allr = []
with cf.ThreadPoolExecutor(10) as ex:
    for c, st, rows in ex.map(one, CENT):
        print(c, st, len(rows))
        allr += rows
allr.sort(key=lambda r: r[6])
with open(OUT + "stations_listed.csv", "w", newline="", encoding="utf8") as f:
    w = csv.writer(f)
    w.writerow("centre net sta lat lon elev dist_km az channels restricted site".split())
    w.writerows(allr)
for r in allr:
    print(r[0], r[1], r[2], r[6], r[7], r[8][:90], r[9], r[10])
