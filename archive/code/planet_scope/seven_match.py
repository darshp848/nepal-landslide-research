"""3 m local image matching, southeastern image rows inverted to geographic north.
Input has no scene metadata, account or coordinates. Output units are metres.
"""
import numpy as np, csv,sys
from scipy.ndimage import gaussian_filter,minimum_filter,distance_transform_edt,shift
from scipy.signal import correlate
k=sys.argv[1]
data=np.load(k+'.npz')
mask=data['patch']
dist=distance_transform_edt(~mask)*3
flags=data['flags']
pairs=[(0,1,'first'),(2,3,'repeat'),(0,2,'base'),(1,3,'later')]
results=[];raw=[]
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
def tex(a,b,m):
 a=a[m];b=b[m]
 if len(a)<100 or min(a.std(),b.std())<15:return np.nan
 return np.corrcoef(a,b)[0,1]
def run(i,j,pair,band,mode,im,ok):
 a,b=im[i],im[j]
 # Same valid support for every lag of the later scene, protect filter edges.
 good=minimum_filter(ok[i],5)&minimum_filter(ok[j],17)
 H,W=a.shape
 tt=[];cc=[];total=0;possible=0
 for y in range(22,H-53,32):
  for x in range(22,W-53,32):
   z=np.s_[y:y+32,x:x+32];m=mask[z]
   if m.mean()>=.4:kind='target';possible+=1
   elif dist[z].min()>=150 and dist[z].max()<=409:kind='background';m=np.ones_like(m)
   else:continue
   g=good[z]&m
   if g.sum()<m.sum()*.65:continue
   if kind=='target':total+=1
   hit=match(a[z],b[y-6:y+38,x-6:x+38],g)
   if hit is None:continue
   dx,dy,ncc=hit
   raw.append(dict(site=k,pair=pair,band=band,mode=mode,kind=kind,x=x+16,y=y+16,east=dx,north=dy,ncc=ncc,pixels=g.sum()))
   if ncc>=.70:(tt if kind=='target' else cc).append((dx,dy))
 r=dict(site=k,pair=pair,band=band,mode=mode,clear=100*float((ok[i]&ok[j])[mask].mean()),support=100*float(good[mask].mean()),possible=possible,eligible=total,target=len(tt),background=len(cc),
        east='',north='',plane_east='',plane_north='',mad_e='',mad_n='',noise='',p90='',group90='',scatter='',inside='',ring='',loss='',quality='')
 for name,fail in [('coverage',r['clear']<60),('support',r['support']<35),('target',len(tt)<3),('background',len(cc)<8)]:
  if fail:r['quality']+=name+' '
 if len(cc)>=8:
  c=np.array(cc);bias=np.median(c,axis=0)
  resid=c-bias
  noise=np.linalg.norm(resid,axis=1)
  r.update(noise=np.median(noise),p90=np.percentile(noise,90),mad_e=np.median(abs(resid[:,0])),mad_n=np.median(abs(resid[:,1])))
  # Whole-footprint texture test uses one background translation for both areas.
  bs=shift(b,[bias[1]/3,-bias[0]/3],order=1,mode='nearest')
  ring=(dist>=60)&(dist<=145)
  if good[ring].mean()>=.35 and good[mask].mean()>=.35:
   outside=tex(a,bs,good&ring); inside=tex(a,bs,good&mask)
   if np.isfinite(inside+outside):r.update(inside=inside,ring=outside,loss=outside-inside)
  if len(tt)>=3:
   t=np.array(tt);center=np.median(t,axis=0)
   vec=center-bias
   r.update(east=vec[0],north=vec[1],scatter=np.median(np.linalg.norm(t-center,axis=1)))
   # Affine reference sensitivity, using exactly the accepted windows.
   rows=[z for z in raw if z['pair']==pair and z['mode']==mode and z['band']==band and z['ncc']>=.70]
   def xy(kind):return np.array([[1,z['x']/W-.5,z['y']/H-.5] for z in rows if z['kind']==kind])
   fit=np.linalg.lstsq(xy('background'),c,rcond=None)[0]
   pl=np.median(t-xy('target')@fit,axis=0)
   r.update(plane_east=pl[0],plane_north=pl[1])
   # Neighbouring reference groups with as many matches as the target.
   if len(cc)>=len(tt)+8:
    pos=xy('background')[:,1:]*[W,H]
    control=[]
    for point in pos:
     order=np.argsort(((pos-point)**2).sum(axis=1))
     z0,z1=np.split(c[order],[len(tt)])
     control.append(np.median(z0,axis=0)-np.median(z1,axis=0))
    r['group90']=np.percentile(np.linalg.norm(control,axis=1),90)
 r['quality']=r['quality'].strip() or 'OK'
 results.append(r)
def save(name,rows):
 with open(k+'_'+name+'.csv','w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
rng=np.random.default_rng(13)
a=gaussian_filter(rng.normal(size=(64,64)),1.2)*1000
for dx,dy in [(0,0),(2.1,-1.1),(-.045,.03)]:
 b=shift(a,(-dy,dx),order=3)
 v=match(a[6:-6,6:-6],b,np.ones((52,52),bool))
 print('test',dx,dy,v)
 assert abs(v[0]/3-dx)<.04 and abs(v[1]/3-dy)<.04
for band in ('red','nir'):
 im=[gaussian_filter(z.astype(float),.75)-gaussian_filter(z.astype(float),3) for z in data[band]]
 for mode,ok in [('screened',(flags&11)==9), ('udm',(flags&9)==9),('unmasked',(flags&8)==8)]:
  if band=='nir' and mode!='screened':continue
  for i,j,name in pairs:run(i,j,name,band,mode,im,ok)
orig=mask.copy()
for y,x,label in [(24,0,'south'),(-24,0,'north'),(0,24,'east'),(0,-24,'west')]:
 mask=np.roll(orig,(y,x),axis=(0,1))
 dist=distance_transform_edt(~mask)*3
 im=[gaussian_filter(z.astype(float),.75)-gaussian_filter(z.astype(float),3) for z in data['red']]
 for i,j,name in pairs[:2]:run(i,j,name,'red',label,im,(flags&11)==9)
save('metrics',results)
if raw:save('windows',raw)
for row in results[:4]:print(row)

