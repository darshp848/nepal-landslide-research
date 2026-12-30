"""Post hoc diagnostics only. Test dependence on a single edge for all tracks with support."""
from pathlib import Path
import csv,collections
D=Path(__file__).resolve().parent
def read(name):
 with (D/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
groups=collections.defaultdict(list)
for r in read('nisar_edges.csv'):
 if r['why']=='ok':groups[r['site'],r['track']].append(r)
rows=[]
for r in read('nisar_summary.csv'):
 if r['group']!='combined' or r['status'] not in ('disagrees or noisy','passes'):continue
 data=groups[r['site'],r['track']]
 plane=[float(x['plane']) for x in data]
 assert abs(sum(plane)-float(r['plane_mm']))<.0006
 controls=[[float(x[k]) for x in data] for k in ['c'+str(i) for i in range(8)] if all(x[k] for x in data)]
 assert len(controls)==int(r['controls'])
 maximum=max(abs(sum(c)) for c in controls)
 omit=[sum(plane)-v for v in plane]
 gaps=[abs(omit[j])-max(abs(sum(c)-c[j]) for c in controls) for j in range(len(data))]
 rows.append(dict(site=r['site'],track=r['track'],n=len(data),positive=sum(x>0 for x in plane),total_mm=r['plane_mm'],max_abs_control_mm=round(maximum,3),min_omit_mm=round(min(omit),3),max_omit_mm=round(max(omit),3),min_omit_margin_vs_controls_mm=round(min(gaps),3)))
with (D/'robust.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

