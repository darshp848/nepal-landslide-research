import numpy as np
import shapely as s
import pyproj, numcodecs, json, csv, sys
from pathlib import Path
from urllib.request import urlopen
from threading import Lock, Event
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

root = "https://its-live-data.s3.amazonaws.com/datacubes/v2-updated-october2024/N20E080/ITS_LIVE_vel_EPSG32645_G0120_X350000_Y3150000.zarr"
cache = Path("chunks")
cache.mkdir(exist_ok=True)
pool = ThreadPoolExecutor(2)
remaining = 990000000 - sum(p.stat().st_size for p in cache.iterdir() if p.suffix!='.npy')
lock = Lock()
stopped = Event()
def get(c, key):
    if stopped.is_set():
        raise RuntimeError("Read stopped")
    try:
        return fetch(c,key)
    except Exception:
        stopped.set()
        raise

def fetch(c, key):
    global remaining
    p = cache / (str(c)+"_"+key.replace("/", "_"))
    if not p.exists():
        with urlopen(root.replace("X350", "X"+str(c))+"/"+key, timeout=20) as r:
            size = int(r.headers['Content-Length'])
            with lock:
                if size > remaining:
                    raise RuntimeError("Download limit")
                remaining -= size
            data = r.read(size)
            assert len(data)==size
            p.write_bytes(data)
    return p.read_bytes()

def read(c, name, idx):
    a = meta[c][name+"/.zarray"]
    raw = get(c, name+"/"+idx)
    return np.frombuffer(numcodecs.get_codec(a['compressor']).decode(raw),
                         a['dtype']).reshape(a['chunks'])

meta, grids, info = {}, {}, {}
for c in (350,450):
    m = meta[c] = json.loads(get(c, ".zmetadata"))["metadata"]
    assert int(m[".zattrs"]["projection"])==32645
    x,y = grids[c] = [read(c,k,"0") for k in "xy"]
    assert (np.diff(x)==120).all() and (np.diff(y)==-120).all()
    x0,w,_,y0,_,h = map(float,m['mapping/.zattrs']['GeoTransform'].split())
    assert np.allclose(x,x0+(np.arange(len(x))+.5)*w)
    assert np.allclose(y,y0+(np.arange(len(y))+.5)*h)
    print(c,x[[0,-1]],y[[0,-1]],m['vx/.zarray']['shape'],file=sys.stderr)
    for k in ('vx','vy'):
        assert m[k+'/.zattrs']['units']=='meter/year'
        assert m[k+'/.zattrs']['missing_value']==-32767
        assert m[k+'/.zarray']['chunks']==[20000,10,10]
    n = m['vx/.zarray']['shape'][0]
    info[c] = {}
    for k in ['date_dt','acquisition_date_img1','acquisition_date_img2',
              'mission_img1','mission_img2','satellite_img1','satellite_img2',
              'sensor_img1','sensor_img2']:
        step = m[k+"/.zarray"]["chunks"][0]
        info[c][k] = np.concatenate(list(pool.map(
            lambda i:read(c,k,str(i)),range((n+step-1)//step))))[:n]
    assert m['date_dt/.zattrs']['units']=='days'
    for k in ('acquisition_date_img1','acquisition_date_img2'):
        assert m[k+'/.zattrs']['units']=='days since 1970-01-01'
    assert m['landice/.zattrs']['flag_values']==[0,1]

# Integer offsets from the supplied vertices in units of 0.001 degree
sites = """
179 173 85.15772 28.71722 22 12 13 03 05 35 36 66 60 50 51 31 30 20 22
250 90 85.18072 28.65422 10 11 01 02 22 26 46 4a 5a 5b 8b 89 79 78 68 67 57 53 43 42 32 30 10
269 14 85.13872 28.68622 00 04 24 23 33 31 11 10 00
427 279 86.16056 28.14917 11 01 04 14 13 23 24 34 35 75 74 64 62 42 41 21 20 10 11
468 232 86.47956 28.08617 00 02 12 13 33 34 44 42 32 31 11 10 00
498 47 86.37711 28.22211 90 20 21 01 02 a2 a1 91 90
523 10 85.05872 28.69822 01 04 14 15 25 26 36 30 20 21 01
563 346 86.42656 28.08617 02 05 35 32 42 41 31 30 20 22 02
602 233 85.19294 28.61417 11 15 25 26 36 32 22 20 00 01 11
640 77 85.19872 28.65322 62 82 81 91 90 70 71 61 62 / 51 01 04 14 13 63 62 52 51 / 67 57 5c 6c 6d 8d 8a 9a 96 66 67 / 22.19 20.19 20.18 19.18 19.20 22.20 22.19 / 23.20 23.21 24.21 24.20 23.20
"""
proj = pyproj.Transformer.from_crs(4326,32645,always_xy=True)
utm = pyproj.Proj("EPSG:32645")
def vertex(t):
    return tuple(map(int,t.split('.'))) if '.' in t else tuple(int(i,16) for i in t)

def polygons():
    for row in sites.strip().splitlines():
        pid,az,lon,lat,body = row.split(maxsplit=4)
        parts = []
        for part in body.split('/'):
            xy = [(float(lon)+i/1000,float(lat)+j/1000)
                  for i,j in map(vertex,part.split())]
            parts.append(s.Polygon(xy))
        g = s.MultiPolygon(parts)
        assert g.is_valid
        center = g.centroid
        angle = np.deg2rad(float(az)-utm.get_factors(center.x,center.y).meridian_convergence)
        lon2,lat2,_ = pyproj.Geod(ellps="WGS84").fwd(center.x,center.y,float(az),100)
        dx,dy = np.subtract(proj.transform(lon2,lat2),proj.transform(center.x,center.y))
        assert np.allclose([np.sin(angle),np.cos(angle)],[dx,dy]/np.hypot(dx,dy),atol=1e-5)
        yield 'P'+pid,angle,s.transform(g,proj.transform,interleaved=False)

jobs, areas = set(), {}
for pid,angle,g in polygons():
    l,b,r,t = g.bounds
    c = 350 if l<400000 else 450
    x,y = grids[c]
    assert x[0]<l-1300 and x[-1]>r+1300 and y[-1]<b-1300 and y[0]>t+1300
    j,i = np.where((x[None,:]>=l-1300)&(x[None,:]<=r+1300)&
                   (y[:,None]>=b-1300)&(y[:,None]<=t+1300))
    points = s.points(x[i],y[j])
    d = s.distance(g,points)
    target = s.contains(g,points)
    use = target | ((d>=500)&(d<=1300))
    i,j = i[use],j[use]
    areas[pid] = c,angle,target[use],i,j
    jobs.update(zip([c]*len(i),j//10,i//10))
    print(pid,target.sum(),len(i),file=sys.stderr)

pairs = {}
for c,h in info.items():
    optical = np.ones(len(h['date_dt']),bool)
    for k in ('_img1','_img2'):
        optical &= ((h['mission'+k]=='L') | (np.isin(h['satellite'+k],['2A','2B']) & (h['sensor'+k]=='MSI')))
    dt = h['date_dt']
    a,b = h['acquisition_date_img1'],h['acquisition_date_img2']
    assert np.max(abs((b-a)[optical]-dt[optical]))<0.01
    assert np.all(dt[optical]>0)
    pairs[c] = np.where(optical & (abs(dt-365.25)<=30))[0]
    print(c,len(pairs[c]),np.bincount(pairs[c]//20000),file=sys.stderr)
print(len(jobs),file=sys.stderr)

def tile(job):
    c,j,i = job
    sel = pairs[c]
    arr = np.empty((len(sel),10,10,2),np.int16)
    for t in blocks[c]:
        ix = sel//20000==t
        for axis,k in enumerate(('vx','vy')):
            arr[ix,:,:,axis] = read(c,k,f'{t}.{j}.{i}')[sel[ix]%20000]
    np.save(cache/f"{c}_{j}_{i}.npy",arr)

blocks = {350:[2,3,4,5],450:[2,3,4,5]}
for c in pairs:
    pairs[c] = pairs[c][np.isin(pairs[c]//20000,blocks[c])]
    ice = np.block([[read(c,'landice',f'{a}.{b}') for b in range(2)] for a in range(2)])
    np.save(cache/f'{c}_ice.npy',ice)
for j, result in enumerate(pool.map(tile,sorted(jobs))):
    if j%5==0:
        print(j,remaining,file=sys.stderr)

def rotate(v,angle):
    a,b = np.sin(angle),np.cos(angle)
    return v @ np.array([[a,b],[b,-a]])

assert np.allclose(rotate(np.eye(2),0),[[0,1],[1,0]])
assert np.allclose(rotate(np.eye(2),np.pi/2),[[1,0],[0,-1]])
assert np.allclose(rotate([120,-120],0),[-120,120])

def med(x):
    return np.median(x,axis=0)

def mad(x):
    return med(abs(x-med(x)))

def references(v,xy,n,angle):
    # Greedy disjoint local groups with the same finite count as the target
    residuals = []
    ids = np.arange(len(v))
    while len(ids)>=n and len(v)-n>=12:
        order = np.argsort(np.sum((xy-xy[0])**2,axis=1),kind='stable')
        group = ids[order[:n]]
        residuals.append(rotate(med(v[group])-med(np.delete(v,group,axis=0)),angle))
        ids,xy = ids[order[n:]],xy[order[n:]]
    return residuals

def day(x):
    return date(1970,1,1)+timedelta(days=int(x))

def sensor(h,k,idx):
    return {'C':'OLI','O':'OLI','E':'ETM','T':'TM','MSI':'MSI'}[h['sensor_img'+k][idx]]

def analyze(pid):
    c,angle,target,i,j = areas[pid]
    h = info[c]
    ice = np.load(cache/f'{c}_ice.npy')
    bg = ~target & (ice[j,i]==0)
    v = np.empty((len(pairs[c]),len(i),2),np.int16)
    lookup = {}
    for row,col in sorted(set(zip(j//10,i//10))):
        tile = np.load(cache/f'{c}_{row}_{col}.npy')
        sel = (j//10==row)&(i//10==col)
        v[:,sel] = tile[:,j[sel]%10,i[sel]%10]
        for y,x in zip(*np.indices((10,10)).reshape(2,-1)):
            lookup[row*10+y,col*10+x] = tile[:,y,x]
    shifts = []
    assert all((y+dy,x+dx) in lookup for y,x in zip(j[target],i[target])
               for dy,dx in [(0,1),(0,-1),(-1,0),(1,0)])
    for dy,dx in [(0,1),(0,-1),(-1,0),(1,0)]:
        shifts.append(np.stack([lookup[y+dy,x+dx]
                                for y,x in zip(j[target],i[target])],1))
    valid = (v!=-32767).all(2)
    keep = np.where(((valid&target).sum(1)>=3)&((valid&bg).sum(1)>=12))[0]
    rows = []
    for p in keep:
        idx = pairs[c][p]
        t = v[p,valid[p]&target]
        mask = valid[p]&bg
        ref = v[p,mask]
        xy = np.column_stack((i[mask],j[mask]))
        z = rotate(med(t)-med(ref),angle)
        controls = references(ref,xy,len(t),angle)
        delta = []
        for shifted in shifts:
            u = shifted[p]
            u = u[(u!=-32767).all(1)]
            delta.append(rotate(med(u)-med(t),angle)[0] if len(u)>=3 else np.nan)
        a,b = [day(h['acquisition_date_img'+k][idx]) for k in ('1','2')]
        sensors = [sensor(h,k,idx) for k in ('1','2')]
        rows.append((a,b,sensors[0] if sensors[0]==sensors[1] else '+'.join(sensors),
                     z,controls,delta))
    return rows

def fmt(v):
    return 'NA' if not np.isfinite(v) else f'{v:.2f}'

def summary(pid,group,rows):
    if not rows:
        return [pid,group,0,'NA','NA',0]+['NA']*13
    a,b,_,z,ctrl,delta = zip(*rows)
    z = np.array(z)
    controls = np.array([u for group in ctrl for u in group])
    scatter = mad(controls) if len(controls) else [np.nan]*2
    shifts = [med(d[np.isfinite(d)]) if np.isfinite(d).any() else np.nan
              for d in np.array(delta).T]
    abs_delta = np.abs(delta)
    q90 = np.nanpercentile(abs_delta,90) if np.isfinite(abs_delta).any() else np.nan
    return [pid,group,len(rows),min(a),max(b),len(set(d.year for d in a)),
            *map(fmt,[*med(z),*mad(z),*scatter]),len(controls),*map(fmt,shifts),
            sum(np.isfinite(delta).all(1)),fmt(q90)]

out = csv.writer(sys.stdout)
out.writerow('patch,group,pairs,first,last,years,along,across,MADa,MADc,refMADa,refMADc,groups,E,W,N,S,all4,shiftP90'.split(','))
for pid in areas:
    rows = analyze(pid)
    out.writerow(summary(pid,'all',rows))
    for sensor_name in sorted(set(r[2] for r in rows)):
        out.writerow(summary(pid,sensor_name,[r for r in rows if r[2]==sensor_name]))
    for year in sorted(set(r[0].year for r in rows)):
        out.writerow(summary(pid,str(year),[r for r in rows if r[0].year==year]))
    for key in sorted(set((r[0].year,r[2]) for r in rows)):
        out.writerow(summary(pid,str(key[0])+'_'+key[1],[r for r in rows if (r[0].year,r[2])==key]))
