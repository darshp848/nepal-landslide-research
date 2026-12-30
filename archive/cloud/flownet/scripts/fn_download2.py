
"""Step 1b. WorldPop China window (Kyirong side) and Overture Maps layers (OSM and others), read by bounding box."""
import os, sys, time, numpy as np
D=sys.argv[1]
BB=(84.0,27.5,86.3,29.2)
def tr(f,n):
    try: t=time.time(); r=f(); print("ok",n,r,round(time.time()-t),"s",flush=True)
    except Exception as e: print("FAIL",n,repr(e)[:300],flush=True)
def chn():
    import rasterio; from rasterio.windows import from_bounds
    env=dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",GDAL_HTTP_MAX_RETRY=4,GDAL_HTTP_RETRY_DELAY=2,CURL_CA_BUNDLE=os.environ["CURL_CA_BUNDLE"],GDAL_CURL_CA_BUNDLE=os.environ["CURL_CA_BUNDLE"])
    with rasterio.Env(**env):
        with rasterio.open("/vsicurl/https://data.worldpop.org/GIS/Population/Global_2000_2020_Constrained/2020/BSGM/CHN/chn_ppp_2020_constrained.tif") as s:
            w=from_bounds(BB[0],27.8,BB[2],BB[3],s.transform).round_offsets().round_lengths()
            a=s.read(1,window=w); p=s.profile; p.update(width=a.shape[1],height=a.shape[0],transform=s.window_transform(w),driver="GTiff",compress="deflate",tiled=False); p.pop("blockxsize",None);p.pop("blockysize",None)
            with rasterio.open(D+"/worldpop_chn_win.tif","w",**p) as d: d.write(a,1)
            return a.shape, float(a[a>0].sum())
def overture(theme,typ,cols,filt=None):
    import pyarrow.dataset as ds, pyarrow.fs as fs, pyarrow.compute as pc, pyarrow.parquet as pq
    out=f"{D}/ov_{typ}.parquet"
    if os.path.exists(out): return "have"
    s3=fs.S3FileSystem(anonymous=True,region="us-west-2",connect_timeout=30,request_timeout=120)
    d=ds.dataset(f"overturemaps-us-west-2/release/2026-12-16.0/theme={theme}/type={typ}",filesystem=s3,format="parquet")
    f=(pc.field("bbox","xmin")>BB[0])&(pc.field("bbox","xmax")<BB[2])&(pc.field("bbox","ymin")>BB[1])&(pc.field("bbox","ymax")<BB[3])
    if filt is not None: f=f&filt
    cols=[c for c in cols if c in d.schema.names]
    t=d.to_table(columns=cols,filter=f); pq.write_table(t,out); return t.num_rows
import pyarrow.compute as pc
tr(chn,"worldpop chn")
tr(lambda:overture("divisions","division",["names","subtype","class","population","country","geometry","bbox"]),"division")
tr(lambda:overture("base","infrastructure",["names","subtype","class","geometry","bbox"],pc.field("subtype").isin(["power","bridge","water","manhole","barrier"])|(pc.field("class").isin(["dam","weir","plant"]))),"infrastructure")
tr(lambda:overture("transportation","segment",["names","subtype","class","geometry","bbox"],pc.field("class").isin(["motorway","trunk","primary","secondary","tertiary"])),"segment")
print("DONE",flush=True)
