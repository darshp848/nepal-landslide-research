"""Small-baseline inversion of every usable pixel, 2 processes. argv: npz-folder"""
import sys,os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'): os.environ[k]='1'
sys.path.insert(0,'./work/src')
import numpy as np,time,json; from multiprocessing import Pool; from s3_lib import *
F=sys.argv[1]; P=json.load(open(F+'/pairs.json')); Uu=np.load(F+'/u.npy',mmap_mode='r'); Ok=np.load(F+'/ok.npy',mmap_mode='r'); Cc=np.load(F+'/c.npy',mmap_mode='r')
def run(ch):
    r,c=np.unravel_index(ch,(360,410)); u=Uu[:,ch]; o=Ok[:,ch]; q=Cc[:,ch]
    return sbas(u[:,:,None],o[:,:,None],q[:,:,None],P,(np.arange(len(ch)),np.zeros(len(ch),int)))[1:]
if __name__=='__main__':
    n=np.load(F+'/n.npy'); pix=np.flatnonzero(n>=int(sys.argv[2])); ch=np.array_split(pix,max(1,len(pix)//400)); t0=time.time(); print(len(pix),len(P),flush=True)
    with Pool(2) as pool:
        out=[]
        for i,o in enumerate(pool.imap(run,ch)):
            out.append(o)
            if i%20==0: print(i,len(ch),round(time.time()-t0),flush=True)
    np.savez_compressed(F+'/sbas.npz',pix=pix,t=out[0][0],ts=np.concatenate([o[1] for o in out]).astype('f4'),nc=np.concatenate([o[2] for o in out]),vel=np.concatenate([o[3] for o in out]),used=np.concatenate([o[4] for o in out])); print('done',round(time.time()-t0))
