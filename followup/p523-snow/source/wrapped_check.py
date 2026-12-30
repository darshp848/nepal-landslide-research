"""At 20m posting, use raw wrapped complex phases. No ionosphere correction, no search over maxima."""
from summer import *
import shapely as sh
def slope_at():
 geom=sh.transform(sh.from_wkt(sites[idx]['outline_wkt']),Transformer.from_crs(4326,32645,always_xy=True).transform,interleaved=False)
 return geom
def main():
 geom=slope_at();out=[];maps=[]
 print('edge',geom.boundary.distance(sh.Point(310600,3176360)))
 for q in read(D/'hot.csv'):
  tag=q['track']+'_'+q['start']+'_'
  fs=list((D/'wrap').glob(tag+'*.npz'))
  if not fs:continue
  with np.load(fs[0]) as z:
   X,Y=np.meshgrid(z['x'],z['y'])
   x,y=Transformer.from_crs(int(z['epsg']),32645,always_xy=True).transform(X,Y)
   p=z['z'];cc=z['cc'];fac=float(z['wl'])*1000/(4*np.pi)
  d=sh.distance(sh.points(x,y),geom);r=np.hypot(x-310600,y-3176360)
  good=np.isfinite(p)&(abs(p)>0)&np.isfinite(cc)&(cc>=.4)&(cc<=1.001)
  phase=np.exp(1j*np.angle(p).astype(float))
  ring=good&(d>160)&(d<=480)
  ref=np.mean(phase[ring])
  for rad in [40,60,100]:
   m=good&(r<=rad);n=m.sum();n0=(r<=rad).sum()
   v=np.mean(phase[m]) if n else 0j
   # Need 40% of posted cells and at least four, coherent mean vectors.
   ok=n>=max(4,.4*n0) and ring.sum()>=100 and min(abs(ref),abs(v))>=.5
   out.append(dict(track=q['track'],start=q['start'],end=q['end'],rad=rad,n=n,nominal=n0,nr=ring.sum(),resultant=rnd(abs(v)),r_ref=rnd(abs(ref)),wrapped_mm=rnd(fac*np.angle(v*np.conj(ref))) if ok else '',hot80=q['hot']))
  for a in range(-6,7):
   for b in range(-6,7):
    m=good&(abs(x-(310600+a*40))<20)&(abs(y-(3176360+b*40))<20)
    if m.sum()<2 or abs(ref)<.5:continue
    v=np.mean(phase[m])
    if abs(v)<.5:continue
    maps.append(dict(track=q['track'],start=q['start'],east=a*40,north=b*40,range_mm=rnd(fac*np.angle(v*np.conj(ref))),n=m.sum()))
 write('wrapped.csv',out);write('grid40.csv',maps)
 for t in ['048','098','149']:
  for rad in [40,60,100]:
   good=[v for v in out if v['track']==t and v['rad']==rad and v['wrapped_mm']!='']
   if not good:continue
   a=[v['wrapped_mm'] for v in good];print(t,rad,len(a),sum(x>0 for x in a),rnd(np.median(a)),[v['wrapped_mm'] for v in good] if rad==40 else '')
if __name__=='__main__':main()
