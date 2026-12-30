"""Hash the packet, the rules, the frozen lists and the scripts. Run before any landform measure."""
import hashlib, pathlib, datetime
R=pathlib.Path('./work/results/landform'); h=lambda f: hashlib.sha256(f.read_bytes()).hexdigest()
fs=sorted(pathlib.Path('./work/packet').glob('*'))+sorted((R/'frozen').glob('*'))+[R/'code'/n for n in ['rules.md','lib.py','l0_fetch.py','l1_prep.py','l2_freeze.py','l2b_freeze_asia.py','l3_measure.py','l4_tests.py','l5_asia.py','l6_explore.py']]
out=['Frozen '+datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M:%S')+' UTC, before any landform measure was computed on real terrain','sha256  file']+[h(f)+'  '+(str(f.relative_to(R)) if R in f.parents else 'packet/'+f.name) for f in fs]
t=R/'frozen.txt'; assert not t.exists(),'already frozen'; t.write_text('\n'.join(out)+'\n'); print(t.read_text())
