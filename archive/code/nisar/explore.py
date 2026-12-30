"""Print the HDF5 tree of one GUNW, one GOFF or one GSLC (metadata reads only)."""
import sys
import time

import h5py
from remote import granules, open_h5

typ, d0 = sys.argv[1], sys.argv[2]
crid = sys.argv[3] if len(sys.argv) > 3 else "P05023"
g = [r for r in granules() if r["type"] == typ and r["dates"] and r["dates"][0] == d0 and r["cridv"] == crid and r["ver"] == "PR"][0]
print(g["name"])
t = time.time()
h, f = open_h5(g["h5"])


def show(n, o):
    if isinstance(o, h5py.Dataset):
        v = ""
        if o.shape == () or (o.size < 6):
            v = str(o[()])[:110]
        print(n.replace("science/LSAR/", ""), o.shape, o.dtype, o.chunks or "", v)


h.visititems(show)
print("MB read", f.bytes / 1e6, "s", time.time() - t)
