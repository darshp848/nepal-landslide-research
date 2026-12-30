"""Write the three small cloud-optimised GeoTIFFs. Same steps as the cells that made the delivered files."""
import os

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.shutil import copy as rcopy

D = os.environ["RADAR_DATA"]
OUT = os.environ.get("RADAR_OUT", "../")
tb = np.load(D + "terrain_box.npz")
dom = (tb["slope"] > 30) & (tb["z"] > 4000)
src = gpd.read_file(D + "source.geojson").to_crs(32645)
with rasterio.open(D + "visibility_class.tif") as s:
    code, nm, T = s.read(), list(s.descriptions), s.transform
keep = dom | geometry_mask(src.geometry, dom.shape, T, invert=True)
S1 = ["S1_85A", "S1_12A", "S1_19D", "S1_121D"]
NI = [n for n in nm if n.startswith("NI") and n != "NI_26A"]


def cog(name, arr, desc, nodata, meaning):
    tmp = D + "tmp.tif"
    with rasterio.open(tmp, "w", driver="GTiff", height=arr.shape[1], width=arr.shape[2], count=len(arr), dtype=arr.dtype, crs="EPSG:32645", transform=T, nodata=nodata, tiled=True, compress="deflate") as d:
        d.write(arr)
        d.update_tags(MEANING=meaning)
        for i, x in enumerate(desc):
            d.set_band_description(i + 1, x)
    rcopy(tmp, OUT + name, driver="COG", compress="deflate", level=9, overview_resampling="nearest")
    os.remove(tmp)


def count(names, level):
    return (code[[nm.index(n) for n in names]] >= level).sum(0).astype("uint8")


c = np.stack([count(g, lev) for lev in (4, 5) for g in (S1, NI, S1 + NI)])
c[:, ~keep] = 255
cog("well_seen_counts_cog.tif", c, ["S1 >=0.3", "NISAR >=0.3", "S1+NISAR >=0.3", "S1 >=0.5", "NISAR >=0.5", "S1+NISAR >=0.5"], 255, "number of geometries that see the pixel well; slopes >30 deg above 4000 m plus the failed slope")
k = code[[nm.index(n) for n in S1 + NI]].copy()
k[:, ~keep] = 255
cog("visibility_class_cog.tif", k, S1 + NI, 255, "0 outside swath, 1 shadow, 2 layover, 3 imaged but poor, 4 well seen (sensitivity>=0.3), 5 well seen (sensitivity>=0.5)")
b = ["S1_85A", "S1_19D", "S1_121D", "NI_98A", "NI_48D"]
with rasterio.open(D + "downslope_sensitivity_x100.tif") as s:
    e = s.read([nm.index(n) + 1 for n in b])
e = np.rint(np.rint(e / 5) * 5 / 10.0) * 10  # rounded to 5, then to 10, as in the delivered file
e = e.astype("int8")
e[:, ~keep] = -128
cog("downslope_sensitivity_x100_cog.tif", e, b, -128, "line-of-sight share of downslope motion x100, rounded to 10; + towards the satellite")
