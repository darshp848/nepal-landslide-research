from pathlib import Path
import json,hashlib,datetime,csv
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
web=['eps.pdf','lac.xml','eq1','eq2','np.zip','Langtang.gpkg','Lirung.gpkg']+[k+'.'+ext for k in ['asm','166947','166965','rg'] for ext in ['shp','shx','prj','dbf','cpg']]
logs={v[1]:v for v in map(json.loads,open('web/access')) if v[3]==200}
with open('out/maps.csv','x') as f:
 w=csv.writer(f);w.writerow('file bytes sha256 retrieved_utc url'.split())
 for k in web:
  p=Path('web')/k; t,_,u,_,l,h=logs[k]; assert sha(p)==h;w.writerow([p,l,h,t,u])
files=[Path('web')/k for k in web]+sorted(Path('raw').glob('*.tif'))+[Path('out')/k for k in 'maps.csv rules.md published.py pairs.py pairs.csv terrain.py terrain.csv'.split()]+[Path('packet/fillcat')/k for k in ['states.csv','summary.json']]
with open('out/frozen.sha256','x') as f:
 for p in files:f.write(sha(p)+'  '+str(p)+'\n')
open('out/seal.txt','x').write(datetime.datetime.now(datetime.timezone.utc).isoformat()+' before spatial comparisons, workspace clock.\n'+sha(Path('out/frozen.sha256'))+'  out/frozen.sha256\n')
