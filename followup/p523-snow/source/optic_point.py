"""Revisit fixed location on private Planet imagery without redistributing pixels."""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from extract import *
p=next(q for q in sites if q['patch_id']=='P523')
# Keep original access environment. Save outputs here only.
import extract
extract.write=lambda *args:None
ims,mask=load(p)
geom=sh.transform(sh.from_wkt(p['outline_wkt']),fwd,interleaved=False)
l,b=np.floor(np.array(geom.bounds[:2])/3)*3-402
x,y=round((310600-l)/3),mask.shape[0]-round((3176360-b)/3)
print(x,y)
rows=[]
for channel,band in [(2,'red'),(3,'nir')]:
 plane=[gaussian_filter(v[0][channel].astype(float),.75)-gaussian_filter(v[0][channel].astype(float),3) for v in ims]
 for i,j in [(0,1),(0,2),(1,2),(2,3),(4,5),(6,7)]:
  src='P523_extra_windows.csv' if (i,j)==(0,2) else 'P523_windows.csv'
  cc=[v for v in csv.DictReader((D/src).open()) if v['band']==band and v['mode']=='screened' and v['kind']=='B' and int(v['i'])==i and int(v['j'])==j and float(v['ncc'])>=.7]
  bg=np.array([[float(v['east']),float(v['north'])] for v in cc])
  for h in [14,20]:
   roi=np.s_[y-h:y+h,x-h:x+h]
   good=(minimum_filter(ims[i][1],5)&minimum_filter(ims[j][1],15))[roi]
   rec=dict(i=i,j=j,band=band,width=h*6,clear0=round(ims[i][1][roi].mean(),4),clear1=round(ims[j][1][roi].mean(),4),support=round(good.mean(),4),nb=len(bg),ncc='',east='',north='',along='',p90='',status='mask')
   if good.mean()>=.65:
    hit=match(plane[i][roi],plane[j][y-h-5:y+h+5,x-h-5:x+h+5],good);rec['status']='no_peak'
    if hit:
     dx,dy,ncc=hit;rec.update(ncc=round(ncc,3),status='correlation' if ncc<.7 else 'reference' if len(bg)<10 else 'ok')
     if len(bg)>=3:
      vec=np.array([dx,dy])-np.median(bg,axis=0)
      axis=np.array([np.sin(np.radians(26.0586)),np.cos(np.radians(26.0586))])
      rec.update(east=round(vec[0],3),north=round(vec[1],3),along=round(vec@axis,3),p90=round(np.percentile(abs((bg-np.median(bg,axis=0))@axis),90),3))
   rows.append(rec)
extract.D=here
write('optic_point',rows)
