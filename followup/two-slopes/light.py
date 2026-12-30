from extract import *
rows=[]
for p in sites:
 k=p['patch_id'];im,m=load(p)
 for j,(bands,ok,valid) in enumerate(im):
  red=bands[2];z=red[ok&m]
  rows.append(dict(site=k,index=j,scene=orders[k]['ids'][j],n=len(z),median_red=int(np.median(z)) if len(z) else '',low_pct=round(float(np.mean(z<400)*100),2) if len(z) else '',low_pct_600=round(float(np.mean(z<600)*100),2) if len(z) else ''))
write('illumination',rows)

