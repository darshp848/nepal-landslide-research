"""For each translated footprint compare to its own surrounding ring on the same links."""
from chain import *
def main():
 groups=collections.defaultdict(list)
 links=read(D/'links.csv')
 keys={(r['track'],r['start'],r['end']):r for r in read(D/'input_edges.csv')}
 for v in links:groups[v['chain']].append(keys[v['track'],v['start'],v['end']])
 checks=[]
 for r in read(D/'chains.csv'):
  part=groups[r['chain']];stack=[chip(v) for v in part]
  g=stack[0][0];a,bg,mat,ctrl=old.setup(idx,*g)
  s=np.sum([v[1] for v in stack],axis=0);q=np.isfinite(s)
  e=robust(mat,bg&q,s)
  def near(mask):
   d=distance_transform_edt(~mask)*80
   assert min(d[0].min(),d[-1].min(),d[:,0].min(),d[:,-1].min())>480
   inner=s[mask&q];outer=s[(d>160)&(d<=480)&q]
   return np.median(inner)-np.median(outer) if len(inner)>=int(r['min_cells']) and len(outer)>=20 else None
  assert abs(near(a)-float(r['near_mm']))<.00011
  vs=[near(c) for c in ctrl]
  tab={f'c{j}':rnd(w) for j,w in enumerate(vs)}
  vals=[w for w in vs if w is not None]
  wd=[abs(w) for w in vals]; threshold=np.percentile(wd,90) if len(vals)>=4 else None
  # c2 touches mapped ice; sensitivity excluding it
  alt=[abs(w) for j,w in enumerate(vs) if w is not None and j!=2]
  far=[abs(np.median(e[c&q])) for j,c in enumerate(ctrl) if j!=2 and (c&q).sum()>=int(r['min_cells'])]
  checks.append(dict(chain=r['chain'],track=r['track'],start=r['start'],end=r['end'],far_mm=r['fixed_mm'],far90=r['p90_mm'],near_mm=r['near_mm'],near_n=len(vals),near90=rnd(threshold),max_near=rnd(max(wd)) if wd else '',near90_no_c2=rnd(np.percentile(alt,90)) if len(alt)>=4 else '',far90_no_c2=rnd(np.percentile(far,90)) if len(far)>=4 else '',**tab))
 write('controls.csv',checks)
 for r in checks:print(*[r[h] for h in list(r)[:12]])
if __name__=='__main__':main()

