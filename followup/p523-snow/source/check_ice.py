import sqlite3,shapely as sh,json
from pyproj import Transformer
from pathlib import Path
D=Path(__file__).resolve().parent
c=sqlite3.connect((D.parents[2]/'data/nisar/holdout/rgi_all.gpkg').as_uri()+'?mode=ro',uri=True)
tf=Transformer.from_crs(4326,32645,always_xy=True)
def project(geom):return sh.transform(geom,tf.transform,interleaved=False)
area=project(sh.from_wkt(json.loads((D/'sites.json').read_text())[0]['outline_wkt']))
out=[]
for name,b in c.execute('SELECT rgi_id,geom FROM [rgi_all.gpkg.tmp] JOIN [rtree_rgi_all.gpkg.tmp_geom] ON fid=id WHERE minx<85.16 AND maxx>84.96 AND miny<28.8 AND maxy>28.6'):
 assert b[:2]==b'GP'
 off=8+8*[0,4,6,6,8][(b[3]>>1)&7]
 g=project(sh.from_wkb(b[off:]))
 out.append((sh.Point(310600,3176360).distance(g),name,area.distance(g)))
print(len(out),sorted(out)[:3],min(x[2] for x in out))
