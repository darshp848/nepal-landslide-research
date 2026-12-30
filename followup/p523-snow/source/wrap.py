"""Small authenticated HDF windows at 20 m. Fixed coordinates across grids, no phase unwrapping."""
from summer import *
sys.path.insert(0,str(root.parent/'code/nisar'))
from remote import open_h5
out=D/'wrap';out.mkdir(exist_ok=True)
src=read(D/'input_edges.csv');cat=json.loads((root/'west.json').read_text())
def fetch(v):
 fpath=out/(filename(v)+'.npz')
 if fpath.exists():return
 g,=[g for g in cat if (g['track'],g['d1'],g['d2'],g['crid'])==(v['track'],v['start'],v['end'],v['series'])]
 h,f=open_h5(g['h5'],threads=1)
 try:
  b=h['science/LSAR/GUNW/grids/frequencyA'];w=b['wrappedInterferogram/HH'];crs=int(w['projection'][()])
  x,y=w['xCoordinates'][:],w['yCoordinates'][:]
  assert np.allclose(np.diff(x),20) and np.allclose(np.diff(y),-20)
  cx,cy=Transformer.from_crs(32645,crs,always_xy=True).transform(310600,3176360)
  a=np.flatnonzero(abs(x-cx)<1000);c=np.flatnonzero(abs(y-cy)<1000)
  assert len(a)>=99 and len(c)>=99
  roi=np.s_[c.min():c.max()+1,a.min():a.max()+1]
  z=w['wrappedInterferogram'][roi];cc=w['coherenceMagnitude'][roi]
  assert np.iscomplexobj(z)
  np.savez_compressed(fpath,wl=299792458./float(b['centerFrequency'][()]),x=x[a],y=y[c],z=z,cc=cc,epsg=crs)
  print(filename(v),z.shape,round(f.bytes/1e6,1),flush=True)
 finally:h.close();f.pool.shutdown()
if __name__=='__main__':
 targets=[(r['track'],r['start']) for r in read(D/'hot.csv') if r['search']=='0' and r['days']=='12' and '20260629'<=r['start'] and r['end']<='20261217']
 assert len(targets)==24
 for t,day0 in sorted(targets,key=lambda v:v[1])[:int(sys.argv[1])]:
  v,=[r for r in src if r['track']==t and r['start']==day0 and r['why']=='ok']
  try:fetch(v)
  except Exception as e:
   import traceback
   print(type(e).__name__,[(Path(k.filename).name,k.lineno) for k in traceback.extract_tb(e.__traceback__)[-5:]],getattr(getattr(e,'response',None),'status_code',None),flush=True);sys.exit(1)
