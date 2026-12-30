from seven_compare import d,read,sites,write,date,Path
import json,shutil,hashlib
h=d/'holdout'
extra=json.loads((h/'sites.json').read_text())
src=read(d/'source_manifest.csv')
out=d/'panel'
out.mkdir(exist_ok=True)
dest=out/'bundle'
dest.mkdir(exist_ok=True)
for k,s in sites.items():
 for path,suffix in [(d,'a'),(h,'b')]:
  file=path/(k+'.npz')
  item=dest/(k+suffix+'.npz')
  if not item.exists():shutil.copyfile(file,item)
  assert hashlib.sha256(file.read_bytes()).digest()==hashlib.sha256(item.read_bytes()).digest()
meta=[]
for r in src:
 k=r['site']
 s=sites[k] if r['round_id']=='initial' else extra[k]
 t=date(r['scene']);p=s['patch']
 i=s['ids'].index(r['scene'])+(4 if r['round_id']=='new' else 0)
 meta.append(dict(site=k,i=i,day=t.toordinal(),season=t.replace(year=2020).timetuple().tm_yday,view=r['view_angle'],az=r['satellite_azimuth'],sun=r['sun_elevation'],sunaz=r['sun_azimuth'],bearing=p['facing_deg'],slope=p['mean_slope_deg'],speed=s['radar']['speed_pairs_72_96d']))
write('panel/bundle/meta.csv',meta)
(out/'sites.txt').write_text('\n'.join(sites)+'\n')
print(len(meta))
