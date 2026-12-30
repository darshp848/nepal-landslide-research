
"""Step 1d. River centre lines (Overture Maps, from OpenStreetMap), used to carve gorges the 30 m DEM cannot resolve."""
import sys, pyarrow.dataset as ds, pyarrow.fs as fs, pyarrow.compute as pc, pyarrow.parquet as pq
D=sys.argv[1]; s3=fs.S3FileSystem(anonymous=True,region="us-west-2",connect_timeout=30,request_timeout=120); b=lambda k:pc.field("bbox",k)
for n,B in {"main":(83.7,27.5,86.4,29.4),"chamoli":(79.4,30.2,80.0,30.7),"lhonak":(88.0,27.4,88.9,28.2)}.items():
    f=(b("xmin")<B[2])&(b("xmax")>B[0])&(b("ymin")<B[3])&(b("ymax")>B[1])&(pc.field("class").isin(["river","stream"]))
    t=ds.dataset("overturemaps-us-west-2/release/2026-12-16.0/theme=base/type=water",filesystem=s3,format="parquet").to_table(columns=["names","subtype","class","geometry","bbox"],filter=f)
    pq.write_table(t,f"{D}/ov_water_{n}.parquet"); print(n,t.num_rows,flush=True)
