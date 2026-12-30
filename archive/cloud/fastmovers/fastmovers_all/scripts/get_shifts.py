"""Exact whole-pixel offset of every product of every pair, relative to the frame geometry, from the file headers."""
import sys,json,glob,re,os,time; sys.path.insert(0,'scripts'); import fetch as F, rasterio
from rasterio.windows import from_bounds
from concurrent.futures import ThreadPoolExecutor
fn='cache/shifts.json'; out=json.load(open(fn)) if os.path.exists(fn) else {}
def off(u,bx):
    for k in range(4):
        try:
            with rasterio.open('/vsicurl/'+u) as d: w=from_bounds(*bx,d.transform).round_offsets(); return int(w.col_off),int(w.row_off),d.shape
        except Exception as e: err=str(e); time.sleep(2*2**k)
    raise RuntimeError(err[:80])
for d in sorted(glob.glob('cache/win/*'),key=lambda x:'devL' in x and 1 or 0):
    n=d.split('/')[-1]; f=n.split('_',1)[1]; j=json.load(open(sorted(glob.glob(d+'/sel_*.json'))[-1])); bx=F.box(j['la'],j['lo'],20); o=out.setdefault(n,{})
    g=off(f'{F.B}/{int(f[:3])}/{f}/metadata/{f}.geo.U.tif',bx)
    def one(p):
        if p in o: return p,o[p]
        try:
            h=F.S.get(f'{F.B}/{int(f[:3])}/{f}/interferograms/{p}',timeout=60).text; r=[]
            u={a:(re.findall(r"href='([^']*"+p+r"\.geo\."+a+r"\.tif)'",h) or [''])[0].replace('data.ceda','dap.ceda') for a in ('cc','diff_unfiltered_pha','diff_pha','unw')}
            for a in ('cc','diff_unfiltered_pha' if u['diff_unfiltered_pha'] else 'diff_pha','unw'):
                c=off(u[a],bx); assert c[2]==g[2],'full grid differs'; r.append([c[0]-g[0],c[1]-g[1]])
            return p,r
        except Exception as e: return p,'ERR '+str(e)[:60]
    ps=[q[-21:-4] for q in sorted(glob.glob(d+'/2*_2*.npz'))]
    with ThreadPoolExecutor(3) as ex: res=dict(ex.map(one,ps))
    o.update({k:v for k,v in res.items() if not isinstance(v,str)}); json.dump(out,open(fn,'w')); bad=[v for v in res.values() if isinstance(v,str)]
    import collections; print(n,len(ps),'bad',len(bad),bad[:1],dict(collections.Counter(str(v) for v in res.values())),flush=True)
print('ALLDONE',flush=True)
