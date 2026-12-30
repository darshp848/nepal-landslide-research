
"""Step 1c. WorldPop China raster (whole file, then a window), country areas and buildings from Overture Maps."""
import os,sys,time,requests
D=sys.argv[1]; BB=(84.0,27.5,86.3,29.3)
import pyarrow.dataset as ds, pyarrow.fs as fs, pyarrow.compute as pc, pyarrow.parquet as pq
s3=fs.S3FileSystem(anonymous=True,region="us-west-2",connect_timeout=30,request_timeout=120)
def ov(theme,typ,cols,f,out):
    try:
        if not os.path.exists(out):
            t=ds.dataset(f"overturemaps-us-west-2/release/2026-12-16.0/theme={theme}/type={typ}",filesystem=s3,format="parquet").to_table(columns=cols,filter=f); pq.write_table(t,out)
        print("ok",out,pq.read_metadata(out).num_rows,flush=True)
    except Exception as e: print("FAIL",typ,repr(e)[:300],flush=True)
b=lambda k:pc.field("bbox",k)
ov("divisions","division_area",["names","subtype","class","country","geometry"],(pc.field("subtype")=="country")&(pc.field("country")=="NP"),D+"/ov_country_NP.parquet")
ov("buildings","building",["bbox"],(b("xmin")>BB[0])&(b("xmax")<BB[2])&(b("ymin")>BB[1])&(b("ymax")<BB[3]),D+"/ov_building.parquet")
out=D+"/chn.tif"; u="https://data.worldpop.org/GIS/Population/Global_2000_2020_Constrained/2020/BSGM/CHN/chn_ppp_2020_constrained.tif"
try:
    if not os.path.exists(D+"/worldpop_chn_win.tif"):
        with requests.get(u,stream=True,timeout=60,headers={"User-Agent":"flownet-research-study/1.0"}) as r:
            r.raise_for_status()
            with open(out,"wb") as f:
                for c in r.iter_content(1<<22): f.write(c)
        import rasterio; from rasterio.windows import from_bounds
        with rasterio.open(out) as s:
            w=from_bounds(BB[0],27.8,BB[2],BB[3],s.transform).round_offsets().round_lengths(); a=s.read(1,window=w)
            p=dict(driver="GTiff",width=a.shape[1],height=a.shape[0],count=1,dtype=a.dtype,crs=s.crs,transform=s.window_transform(w),nodata=s.nodata,compress="deflate")
            with rasterio.open(D+"/worldpop_chn_win.tif","w",**p) as d: d.write(a,1)
            print("ok chn",a.shape,float(a[a>0].sum()),flush=True)
        os.remove(out)
except Exception as e: print("FAIL chn",repr(e)[:300],flush=True)
print("DONE",flush=True)
