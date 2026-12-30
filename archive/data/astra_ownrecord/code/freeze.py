from pathlib import Path
import hashlib,datetime,sys
p=Path('frozen.txt')
def digest(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
if not p.exists():
    assert '--create' in sys.argv
    files=[*Path('code').glob('*.py'),*Path('packet').rglob('*'),*Path('open').glob('*'),*[Path(k) for k in ['records.csv','protocol.md','events.csv','access.txt','search_start.txt','search_end.txt']]]
    with p.open('x') as f:
        print('# UTC cloud clock',datetime.datetime.now(datetime.timezone.utc).isoformat(),file=f)
        print('# Original packet SHA256 7ebaaffe0e80953011411f2e33d66511b1137d0eab8ce4893279fceccc9cc582',file=f)
        print('# Both user additions included before first evaluation. SHA256, file',file=f)
        for a in sorted(files):
            if a.is_file() and '__pycache__' not in str(a):print(digest(a),a,file=f)
for row in p.read_text().splitlines():
    if row.startswith('#'):continue
    h,a=row.split(' ',1)
    assert digest(a)==h,a
print('Verified freeze',digest(p))
