"""Runs freeze_new.py or measure_new.py over all cases in the fixed random order, a few at a time, each with a cache folder of its own. usage: pool.py freeze|measure workers"""
import sys,os,subprocess
from concurrent.futures import ThreadPoolExecutor
B=os.environ['OP_ROOT']; os.environ['OP_CACHE']=B+'/cache/_order'; os.makedirs(B+'/cache/_order',exist_ok=True)
from new_cases import ORDER
H=os.path.dirname(os.path.abspath(__file__)); step=sys.argv[1]
def go(s):
    c=f'{B}/cache/{s}'; os.makedirs(c,exist_ok=True)
    if not os.path.lexists(c+'/rgi'): os.symlink(os.environ['OP_RGI'],c+'/rgi')
    if step=='freeze' and os.path.exists(f'{c}/frozen_{s}.json'): return
    subprocess.run([sys.executable,'-u',H+'/freeze_new.py','0','1',s] if step=='freeze' else [sys.executable,'-u',H+'/measure_new.py',s],env=dict(os.environ,OP_CACHE=c),stdout=open(f'{B}/{step}.log','a'),stderr=subprocess.STDOUT)
if __name__=='__main__':
    open(B+'/order.txt','w').write('\n'.join(ORDER)+'\n')
    with ThreadPoolExecutor(int(sys.argv[2])) as ex: list(ex.map(go,ORDER))
