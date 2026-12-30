"""Run from beside this file with the unpacked packet as the sole argument."""
from common import *
import sys,subprocess,tempfile
modules=['hashes','flow','photo','history','land','width','power','joins','extra','record']
def assemble(folder):
    for ext,file,header in [('r','recount.csv',['study','statement','reported','recomputed','verdict']),('c','choices.csv',['study','choice changed','result','verdict changed or not'])]:
        with open(file,'w') as out:
            w=csv.writer(out);w.writerow(header)
            for k in ['record','extra',O,H,L,F,'width','power','joins','hashes']:
                with (folder/(k+'.'+ext)).open() as f:
                    for row in csv.reader(f):
                        assert len(row)==len(header)
                        w.writerow(row)
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('python build.py /path/to/unpacked_packet')
    p=Path(sys.argv[1]).resolve()
    assert (p/'TASK.md').is_file() and (p/'studies').is_dir()
    os.environ['PACKET']=str(p)
    with tempfile.TemporaryDirectory() as f:
        for k in modules:
            print(k,flush=True)
            subprocess.run([sys.executable,str(Path(__file__).resolve().with_name(k+'.py'))],cwd=f,check=True)
        assemble(Path(f))
