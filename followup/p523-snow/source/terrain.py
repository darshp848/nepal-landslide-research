"""Exploratory sensitivity. Export only derived values for the check."""
from summer import *
def main():
 rows=read(D/'input_edges.csv');out=[];points=[]
 for r in read(D/'spatial.csv'):
  if r['opt0']!='20260701' or r['cut']!='0.8':continue
  t=r['track'];part=sorted([v for v in rows if v['track']==t and v['start']>=r['start'] and v['end']<=r['end'] and v['why']=='ok'],key=lambda x:x['start'])
  stack=[chip(v) for v in part];g=stack[0][0]
  a,bg,mat,_=old.setup(idx,*g)
  s=np.sum([v[1] for v in stack],axis=0)
  A,B=mask(g,r['opt0']),mask(g,r['opt1'])
  d=distance_transform_edt(~a)*80
  z=mat[:,:,3]*1000
  south,east=np.gradient(z,80)
  aspect=(np.degrees(np.arctan2(-east,south))%360)
  slope=np.degrees(np.arctan(np.hypot(south,east)))
  mid=float(np.median(s[a&np.isfinite(s)]))
  with np.load(root/'Lband'/(filename(part[0])+'.npz')) as f:
   e,n=[float(f[k][idx]) for k in ('losUnitVectorX','losUnitVectorY')]
  for i,j in zip(*np.where((d<=480)&np.isfinite(s))):
   points.append(dict(track=t,i=i,j=j,dist=rnd(d[i,j]),height=rnd(z[i,j]),slope=rnd(slope[i,j]),aspect=rnd(aspect[i,j]),bare0=A[0,i,j],bare1=B[0,i,j],snow0=A[1,i,j],snow1=B[1,i,j],relative_mm=rnd(s[i,j]-mid)))
  for cut in [.8,1.]:
   live=(A[0]>=cut)&(B[0]>=cut)&(A[1]<=.05)&(B[1]<=.05)&np.isfinite(s)
   ring=live&(d>160)&(d<=480);m=a&live
   def diff(u,v):return rnd(np.median(s[u])-np.median(s[v])) if u.sum() and v.sum() else ''
   def wrap(x):return (x+180)%360-180
   vals=[];matches=set()
   for i,j in zip(*np.where(m)):
    keep=ring&(abs(z-z[i,j])<=75)&(abs(slope-slope[i,j])<=10)&(abs(wrap(aspect-aspect[i,j]))<=35)
    if keep.sum()<3:continue
    matches.update(np.flatnonzero(keep))
    vals.append(s[i,j]-np.median(s[keep]))
   rec=dict(track=t,days=r['days'],links=len(part),cut=cut,inc_deg=rnd(np.median([v[3] for v in stack])),east=rnd(e),north=rnd(n),proj=rnd(np.mean([float(v['projection']) for v in part])),nt=m.sum(),nr=ring.sum(),near_mm=diff(m,ring),target_z=rnd(np.median(z[m])),ring_z=rnd(np.median(z[ring])),target_slope=rnd(np.median(slope[m])),aspect=rnd(np.median(wrap(aspect[m]))),nm=len(vals),unique_ctrl=len(matches),matched_mm=rnd(np.median(vals)) if vals else '')
   if cut==.8:assert rec['near_mm']==float(r['near_mm'])
   print(rec);out.append(rec)
 write('terrain.csv',out);write('cells.csv',points)
if __name__=='__main__':main()
