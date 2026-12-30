"""Exploratory balanced-panel test. Do the same pieces of ground match across many images?
Use all admissible early/late combinations, with fixed common windows in the selected panel.
"""
import numpy as np,csv,sys,math,itertools
from scipy.ndimage import gaussian_filter,distance_transform_edt,minimum_filter
from scipy.signal import correlate
from pathlib import Path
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
d=Path("bundle")
a,b=[np.load(d/(k+x+'.npz')) for x in ['a','b']]
assert np.array_equal(a['patch'],b['patch'])
mask=a['patch'];dist=distance_transform_edt(~mask)*3
meta={int(x['i']):{z:float(v) for z,v in x.items() if z!='site'} for x in csv.DictReader(open(d/'meta.csv')) if x['site']==k}
theta=math.radians(meta[0]['bearing']);axis=np.array([math.sin(theta),math.cos(theta)])
rate=meta[0]['speed']*math.cos(math.radians(meta[0]['slope']))
def view(r):
 az=math.radians(r['az'])
 return np.array([math.sin(az),math.cos(az)])*r['view']
A=[0,2,4,6];B=[1,3,5,7]
ok=(np.concatenate((a['flags'],b['flags']))&11)==9
early=minimum_filter(ok,(1,5,5));late=minimum_filter(ok,(1,17,17))
def pairs(image):
 result={};counts=[0,0,0]
 for i,j in itertools.product(A,B):
  p,q=meta[i],meta[j]
  if abs(p['season']-q['season'])>30 or np.linalg.norm(view(p)-view(q))>3.5 or math.hypot(.7*(p['sunaz']-q['sunaz']),p['sun']-q['sun'])>10:continue
  counts[0]+=1
  good=early[i]&late[j]
  if (ok[i]&ok[j])[mask].mean()<.60 or good[mask].mean()<.35:continue
  counts[1]+=1
  t={};c={}
  for y in range(22,len(mask)-53,32):
   for x in range(22,mask.shape[1]-53,32):
    z=np.s_[y:y+32,x:x+32];m=mask[z]
    if m.mean()>=.4:dst=t
    elif dist[z].min()>=150 and dist[z].max()<=409:dst=c;m=np.ones_like(m)
    else:continue
    g=good[z]&m
    if g.sum()<m.sum()*.65:continue
    hit=match(image[i][z],image[j][y-6:y+38,x-6:x+38],g)
    if hit is None or hit[2]<.70:continue
    dst[x,y]=np.array(hit[:2])
  if len(t)>=3 and len(c)>=8:
   counts[2]+=1;result[i,j]=(t,c)
 return result,counts
def subsets(xs):
 return [z for m in [2,3,4] for z in itertools.combinations(xs,m)]
def score(z,edges):
 if not all(e in z for e in edges):return None
 t=set.intersection(*(set(z[e][0]) for e in edges))
 c=set.intersection(*(set(z[e][1]) for e in edges))
 if len(t)<3 or len(c)<8:return None
 return sorted(t),sorted(c)
def features(z,edges,t,c):
 delta=np.array([(meta[j]['day']-meta[i]['day'])/365.25 for i,j in edges])
 raw=np.array([[z[e][0][w] for w in t] for e in edges])
 ctrl=np.array([[z[e][1][w] for w in c] for e in edges])
 def calc(near,other):
  vector=np.median(near,axis=1)-np.median(other,axis=1)
  per=100*vector/delta[:,None]
  return np.median(per,axis=0),per
 vector,per=calc(raw,ctrl)
 dirs=per@axis
 leave=[]
 for epoch in sorted(set(itertools.chain(*edges))):
  more=[ii for ii,e in enumerate(edges) if epoch not in e]
  leave.append(np.median(per[more],axis=0)@axis)
 pseudo=[]
 if len(c)>=len(t)+8:
  pos=np.array(c)
  for point in pos:
   order=np.argsort(((pos-point)**2).sum(axis=1))
   obs,null=np.split(order,[len(t)])
   v,_=calc(ctrl[:,obs],ctrl[:,null]);pseudo.append(v)
 return dict(estimated=vector@axis,across=vector@np.array([axis[1],-axis[0]]),positive=int((dirs>0).sum()),drop_low=min(leave),drop_high=max(leave),reference_p90=np.percentile(np.linalg.norm(pseudo,axis=1),90) if pseudo else '',axis90=np.percentile(abs(np.array(pseudo)@axis),90) if pseudo else '')
def process(band):
 image=[gaussian_filter(x.astype(float),.75)-gaussian_filter(x.astype(float),3) for x in np.concatenate([a[band],b[band]])]
 return pairs(image)
z,counts=process('red')
panels=[]
for E,L in itertools.product(subsets(A),subsets(B)):
 edges=list(itertools.product(E,L))
 tc=score(z,edges)
 if not tc:continue
 t,c=tc
 key=(-len(edges),-min(len(E),len(L)),-len(t),-len(c),E,L)
 panels.append((key,edges,t,c))
fields=['estimated','across','positive','drop_low','drop_high','reference_p90','axis90']
r=dict(site=k,predicted=rate,geometry=counts[0],coverage=counts[1],matched=counts[2],panels=len(panels),early='',late='',pairs=0,targets=0,references=0,**{x:'' for x in fields},nir_same_windows='')
if panels:
 key,edges,t,c=min(panels)
 stats=features(z,edges,t,c)
 r.update(**stats,early=' '.join(map(str,key[-2])),late=' '.join(map(str,key[-1])),pairs=len(edges),targets=len(t),references=len(c))
 nir,_=process('nir')
 if all(e in nir and set(t)<=set(nir[e][0]) and set(c)<=set(nir[e][1]) for e in edges):
  r['nir_same_windows']=features(nir,edges,t,c)['estimated']
print(r)
with open(k+'_panel.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(r));w.writeheader();w.writerow(r)
