import csv,json,sys
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
from rasterio.features import rasterize
from affine import Affine
from math import pi
from shapely import transform
from shapely.geometry import shape
from pyproj import Transformer
D=Path('data/planet')
ll=Transformer.from_crs(4326,3857,always_xy=True)
R=6378137*pi
s=2*R/2**14
gt=Affine(s/256,0,12084*s-R,0,-s/256,R-6848*s)
def mask(k):
 return rasterize([transform(shape(json.load(open(D/(k+'.geojson')))),ll.transform,interleaved=False)],(256,256),transform=gt).astype(bool)
p=mask('patch')
a=[json.loads(l) for l in (D/(sys.argv[1]+'.jsonl')).read_text().splitlines()]
def tile(i):return Image.open(D/'preview'/(i+'.png')).convert('RGBA')
def tex(t):
 x=np.array(t.convert('L'),float)
 return gaussian_filter(x,0.8)-gaussian_filter(x,3)
ref=tex(tile('20240815_050625_04_24d7'))
rows=[]
for item in a:
 i=item['id']; q=item['properties']
 if not (D/'preview'/(i+'.png')).exists():continue
 t=tile(i)
 g=tex(t)
 ok=(np.array(t)[:,:,3]>0)&p
 corr=0
 if ok.sum()>.85*p.sum() and g[ok].std()>0.1:
  corr=max(np.corrcoef(ref[ok],np.roll(g,(dy,dx),axis=(0,1))[ok])[0,1] for dy in (-1,0,1) for dx in (-1,0,1))
 rows.append(dict(id=i,correlation=round(corr,3),coverage=round(ok.sum()/p.sum(),3),cloud=q['cloud_cover'],quality=q['quality_category'],angle=q['view_angle'],azimuth=q['satellite_azimuth'],ground_control=q['ground_control']))
rows.sort(key=lambda r:-r['correlation'])
with open(D/(sys.argv[1]+'_prior.csv'),'w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
out=Image.new('RGB',(8*122,((len(rows)+7)//8)*119),'#101820')
d=ImageDraw.Draw(out)
for k,r in enumerate(rows):
 x,y=k%8*122,k//8*119
 out.paste(tile(r['id']).crop((55,158,175,256)),(x,y))
 d.text((x+2,y+99),r['id'][4:13]+' %.2f'%r['correlation'],fill='white')
out.save(D/(sys.argv[1]+'_prior.png'))
print(len(rows))
for r in rows[:15]:print(*r.values())

