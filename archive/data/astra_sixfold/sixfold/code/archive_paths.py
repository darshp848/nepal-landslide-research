# Save analysis-ready paths from the explicitly reusable sources. Always use full inputs here.
from data import *
d=getall()
S.to_csv(O/'metadata.csv')
arrays={};info=[]
for k,items in d.items():
 for s,v in items.items():
  x=v['x'];j=str(len(info))
  arrays[j+'t']=x.index.to_numpy(dtype='datetime64[ns]')
  arrays[j+'x']=x.values
  if v['err'] is not None:arrays[j+'e']=v['err'].reindex(x.index).to_numpy()
  info.append([k,s,v['mode'],float(v['step']),float(v['res'])])
(O/'tracks.json').write_text(json.dumps(info,indent=1,ensure_ascii=False))
np.savez_compressed(O/'tracks.npz',**arrays)
