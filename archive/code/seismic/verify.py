"""Check every cached miniSEED/StationXML file is readable; list damaged ones (does not delete)."""
import glob, os, warnings
warnings.filterwarnings("ignore")
from obspy import read, read_inventory
D = "./data/seismic/"
bad = 0
for f in sorted(glob.glob(D + "**/*.*", recursive=True)):
    try:
        if f.endswith(".mseed"):
            raw = os.path.getsize(f)
            st = read(f)
            n = sum(len(t.data) for t in st)
            print("ok ", os.path.relpath(f, D), raw, len(st), "traces", n, "samples", st[0].stats.starttime, st[-1].stats.endtime)
        elif f.endswith(".xml"):
            read_inventory(f)
            print("ok ", os.path.relpath(f, D))
        else:
            print("-- ", os.path.relpath(f, D), os.path.getsize(f))
    except Exception as e:
        bad += 1
        print("BAD", os.path.relpath(f, D), os.path.getsize(f), str(e)[:80])
print("bad", bad)
