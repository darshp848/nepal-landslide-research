"""Rock/ice split of the scar from the cached pre-event Sentinel-2 image; writes a 10 m mask for later use."""
import numpy as np

import lib

z = np.load(f"{lib.ROOT}/data/s2_prepost.npz", allow_pickle=True)
for k in z.files:
    a = z[k]
    print(k, a.shape, a.dtype, a if a.size < 12 else "")
