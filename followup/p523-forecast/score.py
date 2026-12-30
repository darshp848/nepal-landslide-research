"""P523 fixed-site validation. Run without arguments for offline verification and score any observations.csv.
Use --fetch in the original private project for current NASA products. Never rewrites forecasts."""
import csv,sys,json,statistics as st,datetime as dt,hashlib
from pathlib import Path
D=Path(__file__).resolve().parent
def verify():
 for line in (D/'frozen.sha256').read_text(encoding='utf-8-sig').splitlines()[1:]:
  digest,name=line.split('  ')
  if hashlib.sha256((D/name).read_bytes()).hexdigest().upper()!=digest:raise ValueError('Frozen file changed: '+name)
def read(name):
 with (D/name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def write(n,r):
 if not r:return
 p=D/n;q=p.with_suffix('.tmp')
 with q.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=r[0].keys());w.writeheader();w.writerows(r)
 q.replace(p)
def measure(f):
 import numpy as np,shapely as sh
 from pyproj import Transformer
 with np.load(f,allow_pickle=False) as z:
  x,y=np.meshgrid(z['x'],z['y']);crs=int(z['epsg']);p=z['z'];cc=z['cc'];wl=float(z['wl'])
 assert np.iscomplexobj(p) and p.shape==cc.shape==x.shape and .23<wl<.26
 assert np.allclose(np.diff(x,axis=1),20) and np.allclose(np.diff(y,axis=0),-20)
 x,y=Transformer.from_crs(crs,32645,always_xy=True).transform(x,y)
 site=json.loads((D/'sites.json').read_text())[0]
 geom=sh.transform(sh.from_wkt(site['outline_wkt']),Transformer.from_crs(4326,32645,always_xy=True).transform,interleaved=False)
 d=sh.distance(sh.points(x,y),geom);a=np.hypot(x-310600,y-3176360)<=40
 assert min(d[0].min(),d[-1].min(),d[:,0].min(),d[:,-1].min())>480 and a.sum()>=8
 valid=np.isfinite(p)&(abs(p)>0)&np.isfinite(cc)&(cc>=.4)&(cc<=1.001)
 ring=valid&(d>160)&(d<=480);t=valid&a
 def unit(m):return np.mean(np.exp(1j*np.angle(p[m]).astype(float))) if m.any() else 0j
 u,v=unit(t),unit(ring)
 status='ok'
 if t.sum()<max(4,.4*a.sum()):status='point_support'
 elif ring.sum()<100:status='ring_support'
 elif min(abs(u),abs(v))<.5:status='concentration'
 return dict(n=int(t.sum()),all=int(a.sum()),nref=int(ring.sum()),rt=round(abs(u),5),rr=round(abs(v),5),status=status,mm=round(float(np.angle(u*v.conjugate())*wl*1000/(4*np.pi)),4) if status=='ok' else '')
def replay():
 import replay as rp
 for r in read('training.csv'):
  f,=(D.parent/'wrap').glob(r['track']+'_'+r['start']+'_*.npz')
  assert abs(measure(f)['mm']-float(r['wrapped_mm']))<.00011
 print('24 training apertures match')
 out=[]
 for v in rp.select():
  f=D/'replay'/(rp.wrap.filename(v)+'.npz')
  if not f.exists():continue
  out.append(dict(track=v['track'],start=v['start'],end=v['end'],previous=v['why'],**measure(f)))
 write('replay.csv',out)
 print(len(out),'additional measurements')
def key(r):return (r['track'],r['start_utc'],r['end_utc'])
def fetch():
 import replay as rp
 from win import cmr_products
 cat=cmr_products(85.06120117,28.70064799,'2026-12-17')
 frames=dict(zip(['048','098','149'],['074','016','074']))
 path=D/'future';path.mkdir(exist_ok=True)
 known={key(r):r for r in read('observations.csv')} if (D/'observations.csv').exists() else {}
 for r in read('predictions.csv'):
  t,a,b=key(r)
  if key(r) in known or b>dt.datetime.now(dt.timezone.utc).date().isoformat():continue
  can=[g for g in cat if g['track']==t and g['type']=='GUNW' and g['frame']==frames[t] and g['d1']==a.replace('-','') and g['d2']==b.replace('-','') and g['crid'].startswith('P') and g['name'].split('_')[10].endswith('H')]
  if not can:continue
  g=min(can,key=lambda v:(v['pub'],v['name']))
  w=rp.wrap;w.cat=[g];w.out=path/g['name'];w.out.mkdir(exist_ok=True)
  v=dict(track=t,start=g['d1'],end=g['d2'],series=g['crid'])
  w.fetch(v)
  known[key(r)]=dict(track=t,start_utc=a,end_utc=b,granule=g['name'],**measure(w.out/(w.filename(v)+'.npz')))
  write('observations.csv',list(known.values()))
def score(obs,today):
 forecasts=read('predictions.csv')
 exp={key(r) for r in forecasts};assert len(exp)==len(forecasts)==68
 seen={key(r):r for r in obs};assert len(obs)==len(seen) and not (set(seen)-exp)
 joined=[]
 for r in forecasts:
  m=seen.get(key(r));end=r['end_utc']
  if m and end>today:raise ValueError('future measurement')
  state=m['status'] if m else ('pending' if end>today else 'not_available')
  joined.append(dict(**r,status=state,mm=m['mm'] if m and state=='ok' else ''))
 summary=[]
 for start,end in [('2027-01-01','2027-03-31'),('2027-04-01','2027-06-30'),('2027-07-01','2027-09-30')]:
  valid=[z for z in joined if z['status']=='ok' and z['both_future']=='1' and start<=z['end_utc']<=end]
  groups=[[z for z in valid if z['track']==t] for t in ['048','098','149']]
  row=dict(quarter_end=end,n048=len(groups[0]),n098=len(groups[1]),n149=len(groups[2]),status='pending' if today<=end else 'insufficient',motion_mae='',snow_mae='',median_mae='',zero_mae='',beats_median='',observed048='',observed098='',observed149='')
  if all(groups):
   for m in ['motion','snow','median','zero']:
    row[m+'_mae']=st.mean(st.mean(abs(float(z['mm'])-float(z[m+'_mm'])) for z in g) for g in groups)
   a,b,c=[st.median(float(z['mm']) for z in g) for g in groups]
   row.update(observed048=a,observed098=b,observed149=c,beats_median=row['motion_mae']<row['median_mae'])
   if today>end and min(map(len,groups))>=4:
    row['status']='pattern_supported' if min(a,c)>b and row['motion_mae']<min(row['snow_mae'],row['zero_mae']) else 'pattern_not_supported'
  summary.append(row)
 return joined,summary
if __name__=='__main__':
 verify()
 if '--replay' in sys.argv:replay()
 if '--fetch' in sys.argv:fetch()
 obs=read('observations.csv') if (D/'observations.csv').exists() else []
 z,q=score(obs,dt.datetime.now(dt.timezone.utc).date().isoformat())
 write('status.csv',z);write('scores.csv',q)
 print('Forecasts',len(z),'published observations',len(obs),[r['status'] for r in q])

