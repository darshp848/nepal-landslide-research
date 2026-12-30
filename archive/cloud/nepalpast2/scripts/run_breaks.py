"""Run the break search on a stack. usage: run_breaks.py DIR"""
import sys,json,os,ctypes,datetime as dt,numpy as np,time
from multiprocessing.pool import ThreadPool
H=os.path.dirname(os.path.abspath(__file__)); L=ctypes.CDLL(H+'/breaks.so'); d=sys.argv[1]
m=json.load(open(d+'/meta.json')); keep=[x for x in m['layers'] if x['valid']>0.03]
keep.sort(key=lambda x:(x['date'],x['i'])); X=np.load(d+'/stack.npy',mmap_mode='r'); idx=np.array([k['i'] for k in keep])
D=[dt.date.fromisoformat(k['date']) for k in keep]
sy=[x.year if x.month>=4 else x.year-1 for x in D]           # season year (Apr..Mar)
doy=np.array([(x-dt.date(s,4,1)).days for x,s in zip(D,sy)],np.int32); day=np.array([x.toordinal() for x in D],np.int32)
y0,y1=min(sy),max(sy); Y=y1-y0+1; yr=np.array(sy,np.int32)-y0; T=len(keep); h,w=m['h'],m['w']
names=dict(A='u1',Pre='u1',Post='u1',la='i2',fa='i2',dn='i1',B='u1',lb='i2',fb='i2',Old='u1',Nob='u1',Pmx='u1',Nx='u1',nds='u1',ngr='u1',brt='u1')
out={k:np.lib.format.open_memmap(f'{d}/br_{k}.npy',mode='w+',dtype=v,shape=(Y,h,w)) for k,v in names.items()}; out['Old'][:]=255
p=lambda a:a.ctypes.data_as(ctypes.c_void_p); t0=time.time(); R=max(8,int(1.2e9/(T*w*4)))
Q=np.lib.format.open_memmap(d+'/q.npy',mode='w+',dtype=np.uint8,shape=(T,h,w))
def qj(a):
    i=int(idx[a]); xx=np.ascontiguousarray(X[i]); l=np.empty((h,w),np.float32); L.locref(p(xx),h,w,p(l)); o=np.empty((h,w),np.uint8); L.qindex(p(xx),p(l),ctypes.c_long(h*w),p(o)); Q[a]=o
def job(r):
    r1=min(h,r+R); N=(r1-r)*w; C=np.empty((T,r1-r,w,4),np.uint8)
    for a,i in enumerate(idx): C[a]=X[i,r:r1]
    o={k:np.zeros((Y,N),v) for k,v in names.items()}; o['Old'][:]=255
    qq=np.ascontiguousarray(Q[:,r:r1]); L.breaks(p(C),p(qq),T,ctypes.c_long(N),p(day),p(doy),p(yr),Y,2250,*[p(o[k]) for k in names])
    for k in names: out[k][:,r:r1]=o[k].reshape(Y,r1-r,w)
with ThreadPool(2) as tp:
    list(tp.imap_unordered(qj,range(T))); print('q',round(time.time()-t0),flush=True)
    for n,_ in enumerate(tp.imap_unordered(job,range(0,h,R))): print(n,round(time.time()-t0),flush=True)
json.dump(dict(y0=y0,dates=[k['date'] for k in keep],idx=idx.tolist(),paths=[k['path'] for k in keep],sats=[k['sat'] for k in keep]),open(d+'/br_meta.json','w'))
print('DONE',T,Y,flush=True)
