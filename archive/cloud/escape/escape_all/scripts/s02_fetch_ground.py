"""Copernicus GLO-30 tiles and Overture 2026-11-18 buildings for the settlement windows (open buckets, no login)."""
import json,os,math,requests,duckdb,pickle
R=__import__('os').environ.get('ESCAPE_DIR','./work/escape'); C=json.load(open(R+'/escape_config.json'))
def bbox(la,lo,h):
    dy=h/110850.; dx=h/(111320*math.cos(math.radians(la))); return lo-dx,la-dy,lo+dx,la+dy
B=[bbox(s['lat'],s['lon'],C['window_half_m']) for s in C['settlements']]
T={(int(y),int(x)) for b in B for y in(b[1]-.002,b[3]+.002) for x in(b[0]-.002,b[2]+.002)}
for y,x in sorted(T):
    n='Copernicus_DSM_COG_10_N%02d_00_E%03d_00_DEM'%(y,x); f=R+'/data/'+n+'.tif'
    if not os.path.exists(f):
        r=requests.get('https://copernicus-dem-30m.s3.amazonaws.com/%s/%s.tif'%(n,n),timeout=300); print(n,r.status_code,len(r.content)); r.raise_for_status(); open(f,'wb').write(r.content)
f=R+'/data/overture_buildings.parquet'
if not os.path.exists(f):
    c=duckdb.connect(); c.execute("install httpfs;load httpfs;set s3_region='us-west-2'"); 
    for q in("set ca_cert_file='/root/.ccr/ca-bundle.crt'",):
        try: c.execute(q)
        except Exception as e: print(e)
    p=os.environ.get('HTTPS_PROXY','')
    if p: c.execute("set http_proxy='%s'"%p.replace('http://',''))
    c.execute("install spatial;load spatial")
    w=' or '.join('(bbox.xmin<%f and bbox.xmax>%f and bbox.ymin<%f and bbox.ymax>%f)'%(b[2],b[0],b[3],b[1]) for b in B)
    x0=min(b[0] for b in B);x1=max(b[2] for b in B);y0=min(b[1] for b in B);y1=max(b[3] for b in B)
    c.execute("copy (select id, ST_AsWKB(geometry) as wkb, sources[1].dataset as src, sources[1].record_id as rec, sources[1].update_time as upd from read_parquet('s3://overturemaps-us-west-2/release/2026-11-18.0/theme=buildings/type=building/*',hive_partitioning=1) where bbox.xmin<%f and bbox.xmax>%f and bbox.ymin<%f and bbox.ymax>%f and (%s)) to '%s' (format parquet)"%(x1,x0,y1,y0,w,f))
    print(c.execute("select src,count(*) from '%s' group by 1"%f).fetchall())
