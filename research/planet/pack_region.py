import sys
from pathlib import Path
mode=globals().get('mode','')
"""Read the cached PNG tiles once, cut to the radar outline and 10-pixel border.
Prepare grayscale chips and patch masks for local processing.
"""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
import json,csv,math,sys
import numpy as np
from PIL import Image
import shapely as sh
from shapely.affinity import translate
from rasterio.features import rasterize
from affine import Affine
D=Path('data/planet/regional')
work=D/mode
work.mkdir(parents=True,exist_ok=True)
src={r['patch_id']:r for r in csv.DictReader(open('data/cloud/patches/patches_all/patches.csv'))}
scenes=list(csv.DictReader((work/'footprints.csv').open()))
def xy(x,y):
 return ((x+180)*16384/360*256,(1-np.arcsinh(np.tan(np.radians(y)))/np.pi)*8192*256)
meta=[];chips={};missing=[]
for r in scenes:
 k=r['patch']
 old,new=r['old'],r['new']
 x1,y1,x2,y2=[int(r[v]) for v in ('x1','y1','x2','y2')]
 g=translate(sh.transform(sh.from_wkt(src[k]['outline_wkt']),xy,interleaved=False),-x1*256,-y1*256)
 x,y,w,h=g.bounds;left,top=math.floor(x)-10,math.floor(y)-10
 right,bottom=math.ceil(w)+10,math.ceil(h)+10
 assert min(left,top)>=0 and right<=256*(x2-x1+1) and bottom<=256*(y2-y1+1)
 mask=rasterize([g],(bottom-top,right-left),transform=Affine.translation(left,top)).astype(np.uint8)
 arr=[mask]
 filenames=[]
 for scene in (old,new):
  mos=Image.new('RGBA',(256*(x2-x1+1),256*(y2-y1+1)))
  for tx in range(x1,x2+1):
   for ty in range(y1,y2+1):
    file=D/'preview'/f'{scene}_{tx}_{ty}.png'
    if not file.exists():missing.append(str(file));continue
    with Image.open(file) as t:
     assert t.size==(256,256)
     mos.paste(t,((tx-x1)*256,(ty-y1)*256))
  tile=mos.crop((left,top,right,bottom))
  arr.extend([np.asarray(tile.convert('L')),np.asarray(tile.getchannel('A'))])
 if missing:break
 chips[k]=np.stack(arr)
 paths=[[[round(xx,1),round(yy,1)] for xx,yy in z.exterior.coords] for z in sh.get_parts(g)]
 meta.append(dict(**r,paths=paths,bounds=g.bounds,mask_px=int(mask.sum())))
 if '--test' in sys.argv:break
if missing:print(missing[:5]);raise SystemExit(1)
print(len(meta),sum(a.nbytes for a in chips.values()),min(z['mask_px'] for z in meta))
if '--test' not in sys.argv:
 assert len(meta)==len(scenes)
 np.savez(work/'grays.npz',**chips)
 (work/'geometry.json').write_text(json.dumps(meta))
