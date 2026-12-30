"""Run on a local copy. No external services or third-party code downloads."""
from pathlib import Path
import os,sys,subprocess,hashlib
home=Path(__file__).resolve().parent
for line in (home/'checksums.sha256').read_text().splitlines():
 h,f=line.split('  ',1)
 if '--verify' in sys.argv or f in ['tracks.npz','tracks.json','metadata.csv','freeze.sha256']:
  if hashlib.sha256((home/f).read_bytes()).hexdigest()!=h:raise ValueError('Checksum mismatch in '+f)
if '--verify' in sys.argv:
 print('Package hashes verified')
else:
 if not __debug__:raise RuntimeError('Run with assertions enabled')
 env=dict(os.environ,REBUILD='0',OPENBLAS_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
 for k in ['native','report','satellite','diagnostics','check']:
  if '--check' in sys.argv and k!='check':continue
  print('Running',k,flush=True)
  subprocess.run([sys.executable,str(home/'code'/(k+'.py'))],check=True,env=env,cwd=home)
