"""Diagnostic on a selected cell, location fixed before checking dates outside the search."""
from summer import *
def main():
 print(Transformer.from_crs(32645,4326,always_xy=True).transform(310600,3176360))
 records={(v['track'],v['start']):v for v in read(D/'input_edges.csv')};out=[];pix=[]
 for r in read(D/'links.csv'):
  t=r['track'];v=records[t,r['start']];g,s,raw,inc=chip(v)
  a,bg,mat,_=old.setup(idx,*g)
  x0,y0,nx,ny,epsg=g
  x,y=Transformer.from_crs(32645,epsg,always_xy=True).transform(310600,3176360)
  xx,yy=np.meshgrid(x0+80*np.arange(nx),y0-80*np.arange(ny));dist=np.hypot(xx-x,yy-y)
  i,j=np.unravel_index(np.argmin(dist),dist.shape)
  test=(t=='048' and v['end']<='20260816') or (t=='098' and v['start']>='20260702' and v['end']<='20260819')
  d=distance_transform_edt(~a)*80;ring=(d>160)&(d<=480)&np.isfinite(s)
  e=s-np.median(s[ring])
  with np.load(root/'Lband'/(filename(v)+'.npz')) as f:cc=f['P523_coherenceMagnitude']
  for p,q in zip(*np.where(a&np.isfinite(s))):
   pix.append(dict(track=t,start=v['start'],end=v['end'],search=int(test),i=p,j=q,mm=rnd(e[p,q]),coh=rnd(cc[p,q]),dist=rnd(dist[p,q])))
  valid=np.isfinite(s);live=valid&a
  small=e[i-1:i+2,j-1:j+2];n=np.isfinite(small).sum()
  out.append(dict(track=t,start=v['start'],end=v['end'],chain=r['chain'],search=int(test),i=i,j=j,offset_m=rnd(dist[i,j]),in_target=int(a[i,j]),days=r['days'],n=live.sum(),ring=ring.sum(),hot=rnd(e[i,j]),coh=rnd(cc[i,j]),area=rnd(np.nanmedian(small)) if n>=5 else '',narea=n,slope=rnd(np.median(e[live])),rank=1+int(np.sum(e[live]>e[i,j])) if valid[i,j] else ''))
 write('hot.csv',out);write('hot_cells.csv',pix)
 for r in out:print(*[r[k] for k in ('track','start','search','offset_m','hot','coh','area','slope','rank')])
if __name__=='__main__':main()
