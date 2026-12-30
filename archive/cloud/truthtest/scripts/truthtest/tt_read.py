"""truthtest part B: small windows of the radar pairs of the listed slopes. Three readers at most; a 403 or 429 stops everything. usage: tt_read.py FRAME[,FRAME]"""
import sys,threading,time,requests,re,pandas as pd; from tt_lib import *; from concurrent.futures import ThreadPoolExecutor
STOP=threading.Event(); LOG=open(P+'tt/read_log.csv','a'); LK=threading.Lock(); SS=requests.Session(); W=json.load(open(P+'tt/windows.json')); PR=json.load(open(P+'tt/pairs_b.json')); nd=lambda p:(pd.Timestamp(p[9:])-pd.Timestamp(p[:8])).days
def choose(ps):
    ps=sorted(p for p in ps if p[:4]>='2015'); d=np.array([nd(p) for p in ps]); th=lambda Z,n:[Z[i] for i in np.unique(np.linspace(0,len(Z)-1,min(n,len(Z))).round().astype(int))] if Z else []; s=lambda a,b:[p for p,x in zip(ps,d) if a<=x<=b]; return sorted(th(s(1,24),110)+th(s(36,60),60)+s(72,96))
def listed(f,p,k):
    r=SS.get(f'{B}{int(f[:3])}/{f}/interferograms/{p}',timeout=60,verify=CA)
    if r.status_code in(403,429): raise RuntimeError(f'{r.status_code} index')
    x=re.findall(r"href=['\"]([^'\"]*\.geo\."+k+r"\.tif)['\"]",r.text); return x[0].replace('data.ceda.ac.uk','dap.ceda.ac.uk') if x else None
def one(a):
    f,p=a; ws=[w for w in W if w['frame']==f and not os.path.exists(f"{P}tt/ifg/{w['id']}/{p}.npz")]
    if not ws: return 1
    if STOP.is_set(): return -9
    Z=f'https://dap.ceda.ac.uk/neodc/comet/data/licsar_products/{int(f[:3])}/{f}/{p}/{p}.geo.'; R={}; lab={}; t=time.time()
    for k in ('cc','diff_unfiltered_pha'):
        url=Z+k+'.tif'
        for n in range(5):
            if STOP.is_set(): return -9
            try:
                with rasterio.open('/vsicurl/'+url) as d:
                    T=d.transform; lab[k]=f"{T[2]:.5f}|{d.tags().get('AREA_OR_POINT')}|{d.height}x{d.width}"; r0=min(w['ref'][0] for w in ws); r1=max(w['ref'][0] for w in ws)
                    for w in ws:
                        r,q,h_,w_=w['ref']
                        if (d.height,d.width)!=(h_,w_): r=int(round((w['ul'][0]-T[5])/T[4])); q=int(round((w['ul'][1]-T[2])/T[0]))
                        R[w['id'],k]=d.read(1,window=Window(q,r,2*HW,2*HH),boundless=True,fill_value=0)
                break
            except Exception as e:
                s=str(e)
                if '403' in s or '429' in s: STOP.set(); open(P+'tt/REFUSED.txt','a').write(f'{time.ctime()} {f} {p} {k} {s[:300]}\n'); return -9
                if '404' in s or 'does not exist' in s:
                    try: u=listed(f,p,k) if url==Z+k+'.tif' else None
                    except RuntimeError as x: STOP.set(); open(P+'tt/REFUSED.txt','a').write(f'{time.ctime()} {f} {p} {x}\n'); return -9
                    except Exception: time.sleep(2); continue
                    if u is None or u==url: break
                    url=u; continue
                time.sleep(2*2**n)
        if any((w['id'],k) not in R for w in ws):
            with LK: LOG.write(f'{f},{p},missing_{k}\n'); LOG.flush()
            return 0
    for w in ws:
        o=f"{P}tt/ifg/{w['id']}/{p}.npz"; os.makedirs(os.path.dirname(o),exist_ok=True); np.savez(o+'.tmp.npz',w=np.round(np.nan_to_num(R[w['id'],'diff_unfiltered_pha'])*9000).astype('i2'),c=np.nan_to_num(R[w['id'],'cc']).astype('u1'),lab=np.array([lab['cc'],lab['diff_unfiltered_pha']])); os.rename(o+'.tmp.npz',o)
    with LK: LOG.write(f"{f},{p},ok,{time.time()-t:.1f},{len(ws)}\n"); LOG.flush()
    return 1
J=[]
for f in sys.argv[1].split(','): J+=[(f,p) for p in choose(PR[f])]
if __name__=='__main__':
    t=time.time(); print('pairs',len(J),flush=True)
    with ThreadPoolExecutor(3) as ex: r=list(ex.map(one,J))
    print('got',r.count(1),'missing',r.count(0),'not tried',r.count(-9),round(time.time()-t),'s','REFUSED' if STOP.is_set() else 'END',flush=True)
