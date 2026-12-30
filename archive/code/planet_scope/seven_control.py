"""Local empirical controls for the seven-slope comparison. Inputs are de-identified arrays."""
import csv,sys
import numpy as np
from scipy.ndimage import gaussian_filter,minimum_filter,shift,distance_transform_edt
from scipy.signal import correlate
def match(a,b,m):
 # b includes a search border of 6 pixels.
 w=m.astype(float)
 a=(a-a[m].mean())*w
 if a[m].std()<15:return None
 def dot(x,y):return correlate(x,y,mode='valid',method='fft')
 ss=dot(b*b,w)-dot(b,w)**2/w.sum()
 z=dot(b,a)/np.sqrt(np.maximum(ss,1)*(a*a).sum())
 y,x=np.unravel_index(z.argmax(),z.shape)
 if not (0<x<12 and 0<y<12):return None
 def frac(l,c,r):return .5*(l-r)/(l+r-2*c) if l+r<2*c else 0.
 return 3*(x-6+frac(*z[y,x-1:x+2])),-3*(y-6+frac(*z[y-1:y+2,x])),z[y,x]

k=sys.argv[1]
data=np.load(k+'.npz')
mask=data['patch']
flags=data['flags']
dist=distance_transform_edt(~mask)*3
ok=(flags&11)==9
im=[gaussian_filter(z.astype(float),.75)-gaussian_filter(z.astype(float),3) for z in data['red']]
inputs=[r for r in csv.DictReader(open('checks_input.csv')) if r['site']==k]
assert len(inputs)==2
def vec(seq):return np.array([r[:2] for r in seq])
def measure(a,b,good,axis,step):
 result={'target':[],'background':[]}
 # Only the matching calculation changes, never the footprint or support.
 shifted=[shift(b,(-s*axis[1]/3,s*axis[0]/3),order=3,mode='reflect') for s in [step,-step]]
 for y in range(22,len(a)-53,32):
  for x in range(22,a.shape[1]-53,32):
   z=np.s_[y:y+32,x:x+32];m=mask[z]
   if m.mean()>=.4:key='target'
   elif dist[z].min()>=150 and dist[z].max()<=409:key='background';m=np.ones_like(m)
   else:continue
   g=good[z]&m
   if g.sum()<m.sum()*.65:continue
   def sample(v):return match(a[z],v[y-6:y+38,x-6:x+38],g)
   obs=sample(b)
   if obs is None or obs[2]<.70:continue
   plus,minus=map(sample,shifted)
   result[key].append((x+16,y+16,obs,plus,minus))
 return result
def summary(ms):
 v=vec([m[2] for m in ms])
 return np.median(v,axis=0)
def response(ms,n):
 # Fixed tracking windows selected on real unshifted imagery.
 if any(m[n] is None for m in ms):return None
 return np.median(vec([m[n] for m in ms]),axis=0)-summary(ms)
res=[];controls=[]
for row in inputs:
 i,j=(0,1) if row['pair']=='first' else (2,3)
 az=np.deg2rad(float(row['bearing_deg']));axis=np.array([np.sin(az),np.cos(az)])
 pred=float(row['pred_m'])
 base=dict(site=k,pair=row['pair'],prediction=pred)
 fw=measure(im[i],im[j],minimum_filter(ok[i],5)&minimum_filter(ok[j],17),axis,pred)
 T=fw['target'];B=fw['background']
 assert len(T)==int(row['target']) and len(B)==int(row['background']),(k,len(T),len(B))
 stats=dict(**base,quality=row['quality'],targets=len(T),backgrounds=len(B),signed='',backward='',recovered_plus='',recovered_minus='',groups=0,abs_axis90='',above_expected_fraction='',recovered_group_median='',signal_threshold_fraction='',false_positive_fraction='')
 res.append(stats)
 if row['quality']!='OK':continue
 Est=(summary(T)-summary(B))@axis
 assert abs(Est-float(row['axis_m']))<.0001
 stats['signed']=Est
 rev=measure(im[j],im[i],minimum_filter(ok[j],5)&minimum_filter(ok[i],17),axis,pred)
 if len(rev['target'])>=3 and len(rev['background'])>=8 and (minimum_filter(ok[j],5)&minimum_filter(ok[i],17))[mask].mean()>=.35:
  stats['backward']=(summary(rev['background'])-summary(rev['target']))@axis
 for n,key in [(3,'recovered_plus'),(4,'recovered_minus')]:
  delta=response(T,n)
  if delta is not None:stats[key]=delta@axis
 if len(B)<len(T)+8:continue
 pos=np.array([m[:2] for m in B])
 noise=[];signal=[];recover=[]
 for z in range(len(B)):
  order=np.argsort(((pos-pos[z])**2).sum(axis=1))
  A=[B[n] for n in order[:len(T)]]
  other=[B[n] for n in order[len(T):]]
  e=(summary(A)-summary(other))@axis
  delta=response(A,3)
  if delta is None:continue
  noise.append(e);signal.append(e+delta@axis);recover.append(delta@axis)
  controls.append(dict(**base,x=pos[z,0],y=pos[z,1],group_size=len(T),actual=e,with_injection=signal[-1],change=delta@axis))
 if not noise:continue
 noise=np.array(noise);signal=np.array(signal)
 cutoff=np.percentile(abs(noise),90)
 stats.update(groups=len(noise),abs_axis90=cutoff,above_expected_fraction=np.mean(noise>=pred),recovered_group_median=np.median(recover),signal_threshold_fraction=np.mean(signal>cutoff),false_positive_fraction=np.mean(noise>cutoff))
def save(tag,rows):
 with open(k+'_'+tag+'.csv','w',newline='') as f:
  if rows:
   w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
save('sensitivity',res);save('groups',controls)
print(k,[x['quality'] for x in res])

