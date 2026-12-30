"""Decompose shared-grid summer measurements at the 15 common target cells."""
from summer import *
def main():
 rows=read(D/'input_edges.csv')
 z=[r for r in read(D/'spatial.csv') if r['opt0']=='20260701' and r['cut']=='0.8' and r['track']!='149']
 st=[]
 for r in z:
  part=sorted([v for v in rows if v['track']==r['track'] and v['start']>=r['start'] and v['end']<=r['end'] and v['why']=='ok'],key=lambda x:x['start'])
  st.extend([(v,*chip(v)[:2]) for v in part])
 g=st[0][1];assert all(o[1]==g for o in st);print(g)
 a,bg,mat,_=old.setup(idx,*g)
 A,B=mask(g,'20260701'),mask(g,'20260812')
 live=(A[0]>=.8)&(B[0]>=.8)&(A[1]<=.05)&(B[1]<=.05)&np.isfinite(np.sum([v[2] for v in st],axis=0))
 d=distance_transform_edt(~a)*80;ring=live&(d>160)&(d<=480)
 out=[]
 for v,grid,s in st:
  with np.load(root/'Lband'/(filename(v)+'.npz')) as f:cc=f['P523_coherenceMagnitude'];wl=float(f['wl'])
  e=s-np.median(s[ring])
  print(v['track'],v['start'],v['end'],rnd(np.median(e[live&a])),rnd(e[28,28]),rnd(cc[28,28]),wl)
  for i,j in zip(*np.where(live&a)):
   out.append(dict(track=v['track'],start=v['start'],end=v['end'],i=i,j=j,nring=ring.sum(),relative_mm=rnd(e[i,j]),coh=rnd(cc[i,j])))
 write('increments.csv',out)
if __name__=='__main__':main()
