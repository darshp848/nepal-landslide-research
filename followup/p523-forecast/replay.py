"""Retrieve all 12d P-series original granules outside calibration, excluding selected dates. Serial I/O."""
from pathlib import Path
import sys,csv,datetime
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
import wrap
wrap.out=D/'replay';wrap.out.mkdir(exist_ok=True)
def rows(f):return list(csv.DictReader(f.open()))
def select():
 excluded={(r['track'],r['start']) for r in rows(D/'training.csv')}
 excluded.update((r['track'],r['start']) for r in rows(D.parent/'hot.csv') if r['search']=='1')
 return [v for v in wrap.src if v['series'].startswith('P') and (v['track'],v['start']) not in excluded and (datetime.date.fromisoformat(v['end'])-datetime.date.fromisoformat(v['start'])).days==12]
if __name__=='__main__':
 z=select()
 print('testing',[(r['track'],r['start'],r['why']) for r in z],flush=True)
 for v in z:
  try:wrap.fetch(v)
  except Exception as e:print(type(e).__name__,flush=True);break

