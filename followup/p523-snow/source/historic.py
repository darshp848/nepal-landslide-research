import csv,io,json,os,re,signal,sys,time
from datetime import date,timedelta
import requests,numpy as np,rasterio,tifffile
from pyproj import Transformer
from shapely import wkt
from shapely.geometry import shape
import shapely
def transform(fn,g): return shapely.transform(g,fn,interleaved=False)
from rasterio.io import MemoryFile
from rasterio.features import geometry_mask,geometry_window

J="https://gws-access.jasmin.ac.uk/public/nceo_geohazards/LiCSAR_products/"
C="https://dap.ceda.ac.uk/neodc/comet/data/licsar_products/"
S="https://earth-search.aws.element84.com/v1/search"
frames=["085A_06253_131313","085A_06053_131313","019D_06217_131313"]
project=Transformer.from_crs(4326,32645,always_xy=True)
poly=transform(project.transform,wkt.loads("POLYGON ((85.05872 28.69922, 85.05872 28.70222, 85.05972 28.70222, 85.05972 28.70322, 85.06072 28.70322, 85.06072 28.70422, 85.06172 28.70422, 85.06172 28.69822, 85.06072 28.69822, 85.06072 28.69922, 85.05872 28.69922))"))
outer=poly.buffer(480)
ring=outer.difference(poly.buffer(160))
http=requests.Session()
used=125000000 if "--saved" in sys.argv else 0
import threading
lock=threading.Lock()
deadline=float(os.getenv("P523_DEADLINE",time.time()+810))
signal.alarm(max(1,int(deadline-time.time())))
def get(url,span=None,params=None):
    global used
    headers={"Accept-Encoding":"identity"}
    if span: headers["Range"]="bytes=%d-%d"%span
    with http.get(url,params=params,headers=headers,stream=True,timeout=(6,15)) as r:
        if r.status_code in (403,429): os._exit(r.status_code%256)
        if r.status_code not in (200,206): raise ValueError("HTTP "+str(r.status_code))
        cap=min(335000000-used,8000000)
        if span:
            if r.status_code!=206: raise ValueError("range "+str(r.status_code))
            a,b,total=map(int,re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)",r.headers["Content-Range"]).groups())
            if (a,b)!=span: raise ValueError("span")
            cap=min(cap,b-a+1)
        if cap<=0 or int(r.headers.get("Content-Length",0))>cap: sys.exit("byte cap")
        data=r.raw.read(cap)
        with lock: used+=len(data)
        if span:
            if len(data)!=b-a+1: raise ValueError("short range")
            return data,total
        if len(data)==cap: sys.exit("metadata cap")
        return data

def base(f): return str(int(f[:3]))+"/"+f+"/"
def day(t): return date.fromisoformat(t)
def index(f):
    u=J+base(f)+"interferograms/"
    body=get(u).decode()
    pairs=sorted(set(re.findall(r"\b\d{8}_\d{8}\b",body)))
    return [p for p in pairs if "20180101"<=p[:8] and p[9:]<="20251231" and 12<=(day(p[9:])-day(p[:8])).days<=96]
def url(f,p,k): return C+base(f)+p+"/"+p+".geo."+k+".tif"
def catalog(y):
    params=dict(collections="sentinel-2-l2a",bbox="85.05,28.69,85.07,28.71",limit=100,
                datetime=f"{y}-01-01T00:00:00Z/{y}-12-31T23:59:59Z")
    u=S
    while u:
        page=json.loads(get(u,params=params))
        for item in page["features"]:
            p=item["properties"]
            if p.get("eo:cloud_cover",101)>65: continue
            if not transform(project.transform,shape(item["geometry"])).covers(outer): continue
            if "45RUM" not in item["id"]: continue
            yield day(p["datetime"][:10]),p["eo:cloud_cover"],item["id"],item["assets"]["scl"]["href"]
        u=next((l["href"] for l in page["links"] if l["rel"]=="next"),None)
        params=None
def raster(href,radar=False):
    h,size=get(href,(0,131071 if radar else 16383))
    with tifffile.TiffFile(io.BytesIO(h)) as t:
        page=t.pages[0]
        off,count=page.dataoffsets,page.databytecounts
        tw=page.tilewidth if page.is_tiled else page.imagewidth
        th=page.tilelength if page.is_tiled else page.rowsperstrip
    with MemoryFile() as m:
        m.write(h)
        m.seek(size-1)
        m.write(b"\0")
        with m.open() as d:
            if radar:
                assert d.crs.to_epsg()==4326
                geoms=[transform(Transformer.from_crs(32645,4326,always_xy=True).transform,g) for g in (poly,ring)]
            else:
                assert d.crs.to_epsg()==32645 and d.res==(20,20)
                geoms=[poly,ring]
            win=geometry_window(d,geoms,boundless=True)
            (a,b),(c,e)=win.toranges()
            assert 0<=a<b<=d.height and 0<=c<e<=d.width
            grid=(d.crs,d.width,d.height,d.transform)
            nx=(d.width+tw-1)//tw
        for row in range(a//th,(b-1)//th+1):
            i=row*nx+c//tw
            j=row*nx+(e-1)//tw
            if radar: j=(b-1)//th*nx+(e-1)//tw
            start,end=off[i],off[j]+count[j]-1
            if end<len(h): continue
            part,n=get(href,(start,end))
            assert n==size
            m.seek(start)
            m.write(part)
            if radar: break
        with m.open() as d:
            v=d.read(1,window=win,masked=radar)
            masks=[geometry_mask([g],v.shape,d.window_transform(win),invert=True) for g in geoms]
            return grid,v,masks

def scene(t):
    dt,cloud,id,href=t
    try:
        _,v,masks=raster(href)
        pct=[100*np.mean(np.isin(v[m],codes)) for m in masks for codes in ([11],[4,5])]
        return [dt.isoformat(),cloud,id,*pct,"ok"]
    except Exception as e:
        return [dt.isoformat(),cloud,id,"","","","",type(e).__name__+" "+str(e)[:55]]
from concurrent.futures import ThreadPoolExecutor
def optical(pairs,extra=False):
    dates={day(x) for ps in pairs.values() for p in ps for x in p.split("_")}
    offsets=(-5,-4,4,5) if extra else range(-3,4)
    near={d+timedelta(days=i) for d in dates for i in offsets}
    name="scl_extra.csv" if extra else "scl.csv"
    if "--saved" in sys.argv:
        with open(name) as source: return list(csv.reader(source))[1:]
    rows=[]
    with open(name,"w",newline="") as out, ThreadPoolExecutor(2) as pool:
        w=csv.writer(out)
        w.writerow("date,cloud,id,T_snow,T_bare,C_snow,C_bare,status".split(","))
        for y in range(2025,2017,-1):
            if time.time()>deadline-170: break
            entries=[t for t in catalog(y) if t[0] in near and t[2] not in seen]
            for row in pool.map(scene,entries):
                w.writerow(row)
                out.flush()
                rows.append(row)
                seen.add(row[2])
            print("done",y,len(entries),used,flush=True)
    return rows

def matches(pairs,rows,extra=False):
    snow,bare,window=(10,60,5) if extra else (5,80,3)
    ok=[r for r in rows if r[-1]=="ok" and float(r[3])<=snow and float(r[4])>=bare and float(r[5])<=snow and float(r[6])>=bare]
    print("eligible scenes",len(ok),[r[0] for r in ok])
    choices={}
    for p in set(sum(pairs.values(),[])):
        for t in p.split("_"):
            opts=[r for r in ok if abs((day(r[0])-day(t)).days)<=window]
            if opts:
                choices[t]=min(opts,key=lambda r:(abs((day(r[0])-day(t)).days),float(r[1]),r[2]))
    def days(p): return (day(p[9:])-day(p[:8])).days
    good={}
    for f,ps in pairs.items():
        good[f]=[p for p in ps if p[:8] in choices and p[9:] in choices]
        print(f,len(ps),len(set(x for p in ps for x in p.split("_") if x in choices)),[sum(lo<=days(p)<=hi for p in good[f]) for lo,hi in [(12,24),(25,71),(72,96)]],good[f])
    return good,choices
def measure(f,p):
    g,ph,masks=raster(url(f,p,"diff_unfiltered_pha"),True)
    h,cc,_=raster(url(f,p,"cc"),True)
    if g!=h: raise ValueError("grid mismatch")
    if cc.dtype!=np.uint8: raise ValueError("CC scale")
    v=ph.astype(float).filled(np.nan)
    good=np.isfinite(v)&(abs(v)<=np.pi+1e-6)&(cc.filled(0)/255>=.3)
    vals=[v[m&good] for m in masks]
    z=[np.mean(np.exp(1j*a)) if len(a) else complex(np.nan) for a in vals]
    n=list(map(len,vals))
    r=list(map(abs,z))
    status="ok"
    if n[0]<4 or n[1]<20: status="support"
    elif min(r)<.5: status="concentration"
    mm=np.angle(z[0]*z[1].conjugate())*55.5/(4*np.pi) if status=="ok" else ""
    return [*n,*r,mm,status]

def attempts(good):
    pool=[(f,p) for f,ps in good.items() for p in ps]
    years=set()
    for i in range(24):
        if not pool: break
        track=["085","019"][i%2]
        options=[t for t in pool if t[0][:3]==track] or pool
        def key(t):
            f,p=t
            return ((f[:3],p[:4]) in years,-(day(p[9:])-day(p[:8])).days,p,f)
        f,p=min(options,key=key)
        years.add((f[:3],p[:4]))
        pool.remove((f,p))
        yield f,p

def radar(pairs,rows,extra=False):
    good,choices=matches(pairs,rows,extra)
    with open("exploratory.csv" if extra else "p523_results.csv","w",newline="") as output:
        w=csv.writer(output)
        w.writerow("frame,pair,days,S2a,TsA,TbA,CsA,CbA,S2b,TsB,TbB,CsB,CbB,nT,nC,rT,rC,mm,status".split(","))
        for f,p in attempts(good):
            if time.time()>deadline-25: break
            fields=[f,p,(day(p[9:])-day(p[:8])).days]
            for t in p.split("_"):
                r=choices[t]
                fields.extend([r[0],*map(float,r[3:7])])
            try: values=measure(f,p)
            except Exception as e: values=[""]*5+[type(e).__name__+" "+str(e)[:60]]
            result=[round(v,3) if isinstance(v,float) else v for v in fields+values]
            w.writerow(result)
            output.flush()
            print(result,used,flush=True)
    return any(good.values())

seen=set()
def main():
    pairs={f:index(f) for f in frames}
    active={}
    for f in frames:
        b=get(J+base(f)+"metadata/"+f+"-poly.txt").decode()
        g=shapely.Polygon([list(map(float,x.split())) for x in b.splitlines() if x.strip()])
        if transform(project.transform,g).covers(outer): active[f]=pairs[f]
        else: print("outside",f)
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
        rows=optical(pairs)
        if not radar(active,rows) and "--extra" in sys.argv:
            radar(active,rows+optical(pairs,True),True)
    print("total",used)
if __name__=="__main__": main()
