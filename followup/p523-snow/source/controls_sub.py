"""Post hoc optical common-area comparisons with shifts on a 160m spacing.
No spatial independence or p-values implied. Restrict centers to 640-960m.
"""
from summer import *
def translate(a,dx,dy):
 y,x=np.nonzero(a);u,v=y-dy,x+dx
 assert min(u)>=0 and min(v)>=0 and max(u)<a.shape[0] and max(v)<a.shape[1]
 z=np.zeros_like(a);z[u,v]=True;return z
def main():
 rows=read(D/'input_edges.csv')
 origins=[r for r in read(D/'spatial.csv') if r['opt0']=='20260701' and r['cut']=='0.8']
 records=[]
 for r in origins:
  t=r['track'];part=sorted([v for v in rows if v['track']==t and v['start']>=r['start'] and v['end']<=r['end'] and v['why']=='ok'],key=lambda x:x['start'])
  stack=[chip(v) for v in part];g=stack[0][0]
  a,bg,mat,_=old.setup(idx,*g)
  s=np.sum([v[1] for v in stack],axis=0)
  A,B=mask(g,r['opt0']),mask(g,r['opt1'])
  live=(A[0]>=.8)&(B[0]>=.8)&(A[1]<=.05)&(B[1]<=.05)&np.isfinite(s)
  # same broad plane for all patches, local rings are computed independently
  e=robust(mat,bg&live,s)
  for dx in range(-12,13,2):
   for dy in range(-12,13,2):
    if (dx or dy) and not 8<=math.hypot(dx,dy)<=12:continue
    m=translate(a,dx,dy)
    if (dx or dy) and np.any(a&m):continue
    d=distance_transform_edt(~m)*80
    assert min(d[:,0].min(),d[:,-1].min(),d[0].min(),d[-1].min())>480
    ring=(d>160)&(d<=480)&live
    # Exclude the original target in the control rings. Propagate masked pixels.
    v=m&live;ring&=~a
    if v.sum()<int(r['min_n']) or ring.sum()<20:continue
    raw=np.median(s[v])-np.median(s[ring])
    if not dx and not dy:assert abs(raw-float(r['near_mm']))<.00011
    records.append(dict(track=t,dx=dx*80,dy=dy*80,n=v.sum(),nr=ring.sum(),near=rnd(raw),plane=rnd(np.median(e[v])),height_rel_m=round(1000*np.median(mat[v,3])),pos=int((s[v]>np.median(s[ring])).sum())))
 write('places.csv',records)
 loc=sorted(set((v['dx'],v['dy']) for v in records))
 out=[]
 for x,y in loc:
  it=[r for r in records if r['dx']==x and r['dy']==y]
  if len(it)!=3:continue
  out.append(dict(dx=x,dy=y,**{'m'+r['track']:r['near'] for r in it}))
 write('trios.csv',out)
 for t in ['048','098','149']:
  rr=[v for v in records if v['track']==t];o=next(v for v in rr if v['dx']==v['dy']==0)
  z=[v for v in rr if v!=o]
  print(t,o['near'],len(z),sum(v['near']>=o['near'] for v in z),np.percentile([abs(v['near']) for v in z],90),len([v for v in z if abs(v['height_rel_m']-o['height_rel_m'])<=150]))
 print('joint',len(out))
if __name__=='__main__':main()

