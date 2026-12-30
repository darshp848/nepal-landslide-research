"""Join median block offsets to terrain on the existing Copernicus GLO-30 grid."""
import csv,numpy as np
from pathlib import Path
D=Path('data/planet')
h=np.load('data/optical/dem_343000_3139400_20.npy')
assert h.shape==(550,700)
gy,gx=np.gradient(h,-20,20)
out=[]
for r in csv.DictReader((D/'windows.csv').open()):
 if float(r['ncc'])<.70 or r['start']+r['end'] not in ('2026081220260825','2024081520240831'):continue
 x,y=int(r['x']),int(r['y'])
 i,j=int((3139400-y)/20),int((x-343000)/20)
 k=np.s_[i-3:i+4,j-3:j+4]
 assert h[k].shape==(7,7) and h[k].min()>2000
 r.update(height=round(float(h[k].mean()),2),gx=round(float(gx[k].mean()),4),gy=round(float(gy[k].mean()),4),relief=round(float(np.std(h[k])),2))
 out.append(r)
with (D/'terrain_input.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
print(len(out),[(r['x'],r['height'],r['gx'],r['gy'])for r in out if r['kind']=='target'])
