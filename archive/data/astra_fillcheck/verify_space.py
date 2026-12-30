"""Independent spatial join of selected maps using explicit polygon buffers."""
from pairs import units
from published import optical,radar
import numpy as np,pandas as pd,geopandas as g
s=units()
pts=g.GeoSeries(g.points_from_xy(s.lon,s.lat),crs=4326,index=s.index).to_crs(32645)
found=pd.read_csv('out/all_hits.csv')
cases=pd.read_csv('out/pairs.csv').query('design=="main"')
q=pd.concat([g.read_file('web/eq1'),g.read_file('web/eq2')],ignore_index=True).drop_duplicates('fid')
r=[]
for k,z in [('V20',optical()),('L11',radar()),('Monsoon',g.read_file('web/asm.shp')),('Quake',q)]:
 z=z.to_crs(32645)
 z.geometry=z.geometry.make_valid()
 z=g.GeoDataFrame(geometry=z.geometry)
 for x,y in [(0,0),(100,0),(-100,0),(0,100),(0,-100)]:
  subset=s.index if not (x or y) else cases.unit.tolist()+cases.partner.unique().tolist()
  d=pts.loc[subset].translate(x,y).buffer(s.loc[subset,'radius'],quad_segs=64)
  h=g.sjoin(g.GeoDataFrame(geometry=d),z,predicate='intersects').index.unique()
  if not x and not y:assert set(h)==set(found.loc[found.inventory==k,'unit'])
  r.append([k,x,y,cases.unit.isin(h).sum(),cases.partner.isin(h).sum()])
pd.DataFrame(r,columns=['inventory','east_m','north_m','case_hits','control_hits']).to_csv('out/shift.csv',index=False)
