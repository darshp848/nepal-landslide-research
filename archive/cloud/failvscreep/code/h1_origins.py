"""Grid origin of every LiCSAR file used: reads the first 64 KB of each unw and cc GeoTIFF and its tags (size, pixel size, tie point, pixel-is-area or pixel-is-point). <= 6 requests per host.
argv: json list file of [frame, [pairs...]] entries, output json. Restartable."""
import sys,os,json,struct,time,threading,requests; from concurrent.futures import ThreadPoolExecutor
SEM={'g':threading.Semaphore(6),'c':threading.Semaphore(6)}; loc=threading.local(); PREF={}
def url(h,f,p,k):
    t=int(f[:3])
    if p=='META': return f'https://gws-access.jasmin.ac.uk/public/nceo_geohazards/LiCSAR_products.public/{t}/{f}/metadata/{f}.geo.{k}.tif'
    return f'https://gws-access.jasmin.ac.uk/public/nceo_geohazards/LiCSAR_products.public/{t}/{f}/interferograms/{p}/{p}.geo.{k}.tif' if h=='g' else f'https://dap.ceda.ac.uk/neodc/comet/data/licsar_products/{t:02d}/{f}/{p}/{p}.geo.{k}.tif'
SZ={1:1,2:1,3:2,4:4,5:8,11:4,12:8,16:8}
def get(h,u,a,b):
    if not hasattr(loc,'s'): loc.s=requests.Session()
    with SEM[h]: r=loc.s.get(u,headers={'Range':f'bytes={a}-{b}'},timeout=60,stream=True); d=r.raw.read(b-a+1,decode_content=False) if r.status_code in(200,206) else b''; r.close()
    return r.status_code,d
def tags(h,u):
    s,b=get(h,u,0,65535)
    if s not in(200,206): raise IOError(str(s))
    e='<' if b[:2]==b'II' else '>'; off=struct.unpack(e+'I',b[4:8])[0]; base=0
    if off+2>len(b): _,b=get(h,u,off,off+65535); base=off
    n=struct.unpack(e+'H',b[off-base:off-base+2])[0]; T={}
    for i in range(n):
        q=off-base+2+12*i; t,ty,c=struct.unpack(e+'HHI',b[q:q+8]); L=SZ.get(ty,1)*c
        if t in(256,257,33550,33922,34735):
            if L<=4: d=b[q+8:q+8+L]
            else:
                o=struct.unpack(e+'I',b[q+8:q+12])[0]; d=b[o-base:o-base+L] if 0<=o-base and o-base+L<=len(b) else get(h,u,o,o+L-1)[1]
            T[t]=struct.unpack(e+str(c)+{3:'H',4:'I',12:'d'}[ty],d)
    k=T.get(34735,()); rt=next((k[j+3] for j in range(4,len(k)-3,4) if k[j]==1025),None); tp=T[33922]; sc=T[33550]
    return [T[256][0],T[257][0],round(tp[3]-tp[0]*sc[0],7),round(tp[4]+tp[1]*sc[1],7),sc[0],rt]   # width, height, tie longitude, tie latitude, step, 1 = area / 2 = point
def one(a):
    f,p,k=a; er=None
    for i in range(3):
        for h in (PREF.get(f,'g'),'c' if PREF.get(f,'g')=='g' else 'g'):
            if p=='META' and h=='c': continue
            try: v=tags(h,url(h,f,p,k)); PREF[f]=h; return a,v+[h]
            except Exception as e: er=str(e)[:60]
        if er in('404','403') and i: break
        time.sleep(1+i)
    return a,er
if __name__=='__main__':
    J=json.load(open(sys.argv[1])); fn=sys.argv[2]; O=json.load(open(fn)) if os.path.exists(fn) else {}; todo=[(f,'META',k) for f,_ in J for k in('E','N','U','hgt')]+[(f,p,k) for f,P in J for p in P for k in('unw','cc')]; todo=[a for a in todo if '|'.join(a) not in O]; print(len(todo),flush=True); t0=time.time()
    with ThreadPoolExecutor(16) as ex:
        for n,(a,v) in enumerate(ex.map(one,todo)):
            O['|'.join(a)]=v
            if n%2000==1999: json.dump(O,open(fn+'.t','w')); os.replace(fn+'.t',fn); print(n+1,round(time.time()-t0),flush=True)
    json.dump(O,open(fn,'w')); print('done',len(O),round(time.time()-t0))
