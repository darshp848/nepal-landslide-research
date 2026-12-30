import json,re,sys
sys.path.insert(0,'scripts')
from list_frames import get,B,ThreadPoolExecutor
F=json.load(open('cache/frames.json'))
sites=dict(tsangburi=(28.288,85.527),blatten=(46.395,7.838),brienz=(46.677,9.583),moosfluh=(46.405,8.036),cengalo=(46.295,9.602),achoma=(-15.665,-71.79),baige=(31.082,98.705),xinmo=(32.07,103.65),mudcreek=(35.865,-121.43),chamoli=(30.375,79.73),barryarm=(61.152,-148.16),aniangzhai=(30.98,101.87),slumgullion=(37.99,-107.24),marmolada=(46.43,11.86),kunlun_aru=(34.02,82.3),siguniang=(31.1,102.9),fluela=(46.8,9.95),sedongpu=(29.79,94.92),vaiont=(46.27,12.33),laconchita=(42.6,44.7),shisper=(36.4,74.55),veslemannen=(62.49,7.77),wulong=(29.2,107.8),chaos=(40.26,-105.65),joffre=(50.35,-122.5),elliot=(50.9,-124.6),tungnak=(63.75,-19.2),cookl=(0,0))
poly=json.load(open('cache/poly.json')) if __import__('os').path.exists('cache/poly.json') else {}
need=[f for v in F.values() for f in v if f not in poly and any(abs((90-la)*100-int(f[5:10]))<260 for la,lo in sites.values())]
def one(f): return f,get(f'{B}{int(f[:3])}/{f}/metadata/{f}-poly.txt')
with ThreadPoolExecutor(6) as ex:
    for f,t in ex.map(one,need): poly[f]=[float(x) for x in re.findall(r'-?\d+\.\d+',t or '')]
json.dump(poly,open('cache/poly.json','w'))
def inside(x,y,p):
    c=False;n=len(p)
    for i in range(n):
        (x1,y1),(x2,y2)=p[i],p[i-1]
        if (y1>y)!=(y2>y) and x<(x2-x1)*(y-y1)/(y2-y1)+x1: c=not c
    return c
for s,(la,lo) in sites.items():
    out=[]
    for f,v in poly.items():
        if len(v)>=8:
            p=list(zip(v[::2],v[1::2]))
            if inside(lo,la,p): out.append(f)
    r=[]
    for f in out:
        h=get(f'{B}{int(f[:3])}/{f}/interferograms/') or ''
        ps=sorted(set(re.findall(r'(?:>|/|")(\d{8}_\d{8})',h))); json.dump(ps,open(f'cache/pairs_{f}.json','w'))
        r.append((f,len(ps),ps[0][:8] if ps else '',max(p[9:] for p in ps) if ps else ''))
    print(s,r,flush=True)
