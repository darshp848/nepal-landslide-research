"""Per window: grid label and window index of geometry and of each product for sample pairs of each label group."""
import sys,json,glob,re,collections,numpy as np; sys.path.insert(0,'scripts'); import fetch as F, rasterio
from rasterio.windows import from_bounds
def head(u,bx):
    with rasterio.open('/vsicurl/'+u) as d:
        w=from_bounds(*bx,d.transform).round_offsets(); return dict(shape=d.shape,x0=round(d.transform[2],6),y0=round(d.transform[5],6),aop=d.tags().get('AREA_OR_POINT'),co=int(w.col_off),ro=int(w.row_off))
for d in sorted(glob.glob('cache/win/*')):
    n=d.split('/')[-1]; f=n.split('_',1)[1]; j=json.load(open(sorted(glob.glob(d+'/sel_*.json'))[-1])); bx=F.box(j['la'],j['lo'],20); g=np.load(d+'/geom.npz')
    try: r=[('geomU',head(f'{F.B}/{int(f[:3])}/{f}/metadata/{f}.geo.U.tif',bx))]
    except Exception as e: r=[('geomU',str(e)[:60])]
    G=collections.defaultdict(list)
    for q in sorted(glob.glob(d+'/2*_2*.npz')):
        z=np.load(q); G[tuple(float(x) for x in np.round((z['tr']-g['tr'])[[2,5]]/.001,1))].append(q[-21:-4])
    for k,v in G.items():
        for p in (v[0],v[-1]):
            h=F.S.get(f'{F.B}/{int(f[:3])}/{f}/interferograms/{p}',timeout=60).text
            for a in ('cc','diff_unfiltered_pha','unw'):
                u=re.findall(r"href='([^']*"+p+r"\.geo\."+a+r"\.tif)'",h)
                if u:
                    try: r.append((str(k)+p+a[:4],head(u[0].replace('data.ceda','dap.ceda'),bx)))
                    except Exception as e: r.append((p+a,str(e)[:50]))
    print('##',n)
    c=collections.OrderedDict()
    for a,b in r: c.setdefault(json.dumps(b),[]).append(a)
    for b,a in c.items(): print('  ',b,a[:7])
