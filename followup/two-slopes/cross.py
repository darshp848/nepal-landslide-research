"""Join per-window relative optical displacement to exact radar-span checks."""
from pathlib import Path
from datetime import date
import csv,json,math
import numpy as np
from pyproj import Proj
D=Path(__file__).resolve().parent
def read(name):
 with (D/(name+'.csv')).open() as f:return list(csv.DictReader(f))
def write(name,rows):
 with (D/(name+'.csv')).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def dt(a):return date.fromisoformat(a[:8])
def rnd(x):return round(float(x),4) if np.isfinite(x) else ''
import sys
tag='_extra' if '--extra' in sys.argv else ''
radar=read('radar')
output=[];overlap=[]
for p in json.loads((D/'sites.json').read_text()):
 k=p['patch_id']
 if not (D/(k+tag+'_windows.csv')).exists():continue
 z=read(k+tag+'_windows');ids=[v['scene'] for v in read(k+'_quality')]
 bearing=float(p['facing_deg'])-Proj('epsg:32645').get_factors(float(p['centre_lon']),float(p['centre_lat'])).meridian_convergence
 a=np.deg2rad(bearing);R=np.array([[np.sin(a),np.cos(a)],[np.cos(a),-np.sin(a)]])
 rate={'P179':.034108,'P523':.029592}[k]
 cos=math.cos(math.radians(float(p['mean_slope_deg'])))
 for r in read(k+tag+'_pairs'):
  i,j=map(int,[r['i'],r['j']]);t0,t1=[ids[o][:8] for o in [i,j]]
  base=(dt(t1)-dt(t0)).days
  rows=[v for v in z if all(v[h]==r[h] for h in ['i','j','band','mode']) and float(v['ncc'])>=.70]
  def group(l):return np.array([[float(v[c]) for c in ['east','north','x','y','ncc']] for v in rows if v['kind']==l]).reshape(-1,5)
  T=group('T');B=group('B');nt=len(T);nb=len(B)
  v=dict(**r,start=t0,end=t1,days=base,prior_horizontal_m=rnd(rate*cos*base/365.25),nt=nt,nb=nb,median_target_ncc=rnd(np.median(T[:,4])) if nt else '',median_bg_ncc=rnd(np.median(B[:,4])) if nb else '')
  limits=[a for a,b in [('clear',float(r['clear'])<60),('support',float(r['support'])<35),('target',nt<3),('reference',nb<8),('controls',nb<nt+8)] if b]
  along=cross=aff=affx=noise=radial=be=bn=float('nan')
  if nt>=3 and nb>=8:
   be,bn=np.median(B[:,:2],0)
   along,cross=(np.median(T[:,:2],0)-[be,bn])@R
   design=lambda a:np.column_stack([np.ones(len(a)),a[:,2:4]])
   fit=np.linalg.lstsq(design(B),B[:,:2],rcond=None)[0]
   aff,affx=np.median(T[:,:2]-design(T)@fit,axis=0)@R
   if nb>=nt+8:
    ctrl=[]
    for xy in B[:,2:4]:
     o=np.argsort(((B[:,2:4]-xy)**2).sum(1),kind='stable')
     ctrl.append((np.median(B[o[:nt],:2],0)-np.median(B[o[nt:],:2],0))@R)
    noise=np.percentile(np.linalg.norm(ctrl,axis=1),90)
    radial=np.percentile(abs(np.array(ctrl)[:,0]),90)
  v.update(background_e=rnd(be),background_n=rnd(bn),along=rnd(along),cross=rnd(cross),affine=rnd(aff),affine_cross=rnd(affx),group90=rnd(noise),along90=rnd(radial),quality=' '.join(limits) if limits else 'eligible',direction_pass=int(not limits and along>noise and abs(cross)<along and aff>0 and abs(affx)<aff))
  output.append(v)
  if r['band']=='red' and r['mode']=='screened' and t0.startswith('2026'):
   for track in ('048','098','149'):
    allr=[m for m in radar if m['site']==k and m['track']==track and m['why']=='ok']
    inside=[m for m in allr if m['start']>=t0 and m['end']<=t1]
    if not allr:continue
    part=lambda l:sum(float(m['plane']) for m in l)
    days=sum((dt(m['end'])-dt(m['start'])).days for m in inside)
    proj=np.median([float(m['projection']) for m in allr])
    overlap.append(dict(site=k,start=t0,end=t1,track=track,span_days=base,edges=len(inside),days=days,net_los_mm=rnd(part(inside)) if inside else '',projection=rnd(proj),implied_horizontal_m=rnd(.001*cos*part(inside)/proj) if inside and abs(proj)>=.2 else '',optical_m=v['along'],group90=v['group90'],quality=v['quality']))
if output:write('optical'+tag,output)
if overlap:write('timing'+tag,overlap)
for v in output:
 if v['mode']=='screened' and v['band']=='red':print(*[v[i] for i in ('site','start','end','clear','support','nt','nb','along','cross','affine','group90','quality')])


