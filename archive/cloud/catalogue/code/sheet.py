"""Draw the reading sheets for the optical check: local contrast stretch, unit outline (solid), flagged NISAR zone (dashed)."""
import os

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from skimage import exposure

K = os.environ.get("CAT_DATA", "./data/")
M = pd.read_csv(K + "optical_meta.csv")
C = np.load(K + "optical_chips.npz")["chips"].astype(float)
G = gpd.read_file(os.environ.get("CAT_OUT", "../") + "slope_catalogue.gpkg", layer="units").set_index("unit_id")
Z = gpd.read_file(K + "meena/inventory/candidates_attributed.gpkg").to_crs(32645)


def picture(im, clip=.02):
    lo, hi = np.percentile(im, .5), np.percentile(im, 99.8)
    return exposure.equalize_adapthist(np.clip((im - lo) / max(hi - lo, 1), 0, 1), kernel_size=65, clip_limit=clip)


def panel(a, i, lw=1.3):
    m = M.iloc[i]
    e = (m.x - 1300, m.x + 1300, m.y - 1300, m.y + 1300)
    a.imshow(picture(C[i]), extent=e, interpolation="lanczos")
    g = G.geometry[m.unit_id]
    gpd.GeoSeries([g]).boundary.plot(ax=a, color="#FFD400", lw=lw)
    z = Z[Z.intersects(g)]
    if len(z):
        z.boundary.plot(ax=a, color="#00E5FF", lw=lw, ls="--")
    a.set(xlim=e[:2], ylim=e[2:], xticks=[], yticks=[], xlabel="", ylabel="")
    return m


if __name__ == "__main__":
    for s in range(5):
        f, ax = plt.subplots(2, 2, figsize=(12, 12.6), layout="constrained")
        for a, i in zip(ax.flat, range(4 * s, 4 * s + 4)):
            m = panel(a, i)
            a.set_title(f"{i + 1}  {m.unit_id}  {m.date}", fontsize=10)
        f.savefig(K + f"../opt{s}.png", dpi=110)
        plt.close(f)
