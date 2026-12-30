"""What does the offset product say about its baseline, and how many bytes does it cost to read? One file, metadata only."""
import json

from remote import open_h5
from win import W

p = [q for q in json.load(open(f"{W}/watch/langtang_pairs.json")) if q["d1"] == "20260726"][0]
h, f = open_h5(p["goff"], block=64 << 10)
R = h["science/LSAR/GOFF/metadata/radarGrid"]
print("after opening", f.bytes / 1e6, "MB,", f.nreq, "requests")
for n in R:
    print(n, R[n].shape, getattr(R[n], "chunks", None))
for n in ("perpendicularBaseline", "parallelBaseline"):
    print(n, {k: (v.decode() if isinstance(v, bytes) else v) for k, v in R[n].attrs.items() if k in ("description", "units")})
print("before the cube", f.bytes / 1e6)
b = R["perpendicularBaseline"][:]
print(b.shape, b[:, b.shape[1] // 2, b.shape[2] // 2], "total", f.bytes / 1e6, "MB,", f.nreq)
h.close()
