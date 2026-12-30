import json, numpy as np
from pathlib import Path
from pyproj import Transformer
from shapely.geometry import shape,mapping,box
from shapely.ops import transform,unary_union
from rasterio.features import shapes
from rasterio.transform import from_origin
D=Path("data/planet")
ll=Transformer.from_crs(32645,4326,always_xy=True).transform
m=np.load("data/nisar/patch_mask.npz")
mask=m['patch'].astype("uint8")
tr=from_origin(m['x'][0]-2.5,m['y'][0]+2.5,5,5)
p=unary_union([shape(s) for s,v in shapes(mask,mask=mask,transform=tr) if v])
src=json.load(open("data/optical/source_refined.geojson"))
scar=next(f['geometry'] for f in src["features"] if f["properties"]["zone"]=="scar")
for name,geom in [('scar',shape(scar)),('patch',transform(ll,p)),('target',transform(ll,box(*p.bounds))),('clip',transform(ll,box(354000,3128600,357000,3131600)))]:
 print(name,geom.bounds,geom.centroid.coords[0],geom.is_valid)
 (D/(name+".geojson")).write_text(json.dumps(mapping(geom)))
