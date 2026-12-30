"""Step 8: Langtang with the coarse open maps (NASADEM Feb 2000, AW3D30 2006-2011, Copernicus GLO-30 2011-2015), from the Microsoft Planetary Computer, no login.
Written after the freeze; same alignment idea, same like-slope matching and same strength measure as the frozen method."""
from geo import *
from measure import nmad
from score import hscore,loo
from s03_controls import like_slopes
import pandas as pd
E_=32645; HALF=12000.
gj=json.load(open(PKT+'optical_scar_outline.geojson'))
print([(f['properties']['zone'],f['properties'].get('area_km2')) for f in gj['features']])
f=[f for f in gj['features'] if f['properties']['zone']=='scar'][0]; src=reproj(sg.shape(f['geometry']),4326,E_).buffer(0); c=src.centroid
cx,cy=round(c.x/30)*30,round(c.y/30)*30; n=int(2*HALF/G); tr=from_origin(cx-HALF,cy+HALF,G,G); sh=(n,n)
lo,la=c_ll=tf(E_,4326).transform(cx,cy); R=requests.Session()
def items(col):
    b=[lo-.13,la-.12,lo+.13,la+.12]; j=R.post('https://planetarycomputer.microsoft.com/api/stac/v1/search',json=dict(collections=[col],bbox=b,limit=20),timeout=60).json(); return j['features']
def get(col,asset):
    out=np.full(sh,np.nan,'f4'); ids=[]
    for it in items(col):
        a=it['assets'].get(asset) or it['assets'].get('data') or it['assets'].get('elevation'); href=R.get('https://planetarycomputer.microsoft.com/api/sas/v1/sign',params=dict(href=a['href']),timeout=60).json()['href']
        with rasterio.open('/vsicurl/'+href) as d:
            t=np.full(sh,-9999.,'f4'); reproject(rasterio.band(d,1),t,dst_transform=tr,dst_crs=f'EPSG:{E_}',resampling=Resampling.bilinear,dst_nodata=-9999.,src_nodata=d.nodata if d.nodata is not None else -9999.)
        m=np.isnan(out)&(t>-9000)&(t!=0); out[m]=t[m]; ids.append(it['id'])
    print(col,ids,'filled',np.isfinite(out).mean().round(3)); return out
os.environ['CPL_VSIL_CURL_ALLOWED_EXTENSIONS']=''; os.environ.pop('CPL_VSIL_CURL_ALLOWED_EXTENSIONS')
Z={'NASADEM 2000':get('nasadem','elevation'),'AW3D30 2006-11':get('alos-dem','data'),'Copernicus 2011-15':get('cop-dem-glo-30','data')}
z=Z['Copernicus 2011-15']; zs=ndi.gaussian_filter(np.nan_to_num(z,nan=float(np.nanmedian(z))),2.); gy,gx=np.gradient(zs,G); gy=-gy; slope=np.degrees(np.arctan(np.hypot(gx,gy)))
Zf=zipfile.ZipFile(WORK+'rgi62.zip'); gl=[]
for k in('15_rgi62_SouthAsiaEast.zip',):
    r,crs=shp(io.BytesIO(Zf.read(k)),enc='latin1')
    for s in r.iterShapes():
        if s.bbox[0]<lo+.2 and s.bbox[2]>lo-.2 and s.bbox[1]<la+.2 and s.bbox[3]>la-.2: gl.append(reproj(sg.shape(s.__geo_interface__).buffer(0),4326,E_))
ice=rasterize([(g,1) for g in gl],sh,transform=tr,fill=0,dtype='uint8')==1
wu=[f'/vsicurl/https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N27E084_Map.tif']
wc=np.zeros(sh,'uint8')
with rasterio.open(wu[0]) as d: reproject(rasterio.band(d,1),wc,dst_transform=tr,dst_crs=f'EPSG:{E_}',resampling=Resampling.nearest)
T=dict(z=z,slope=slope.astype('f4'),gx=gx.astype('f4'),gy=gy.astype('f4'),ice=ice|(wc==70),water=wc==80,tree=wc==10,tr=tr,k=1.,half=HALF,cx=cx,cy=cy)
m0=mask(src,tr,sh); st=fstats(T,m0); print('scar',{k:round(v,2) for k,v in st.items()})
excl=mask(src.buffer(400),tr,sh); L=like_slopes(T,src,st,excl,sg.box(cx-HALF+100,cy-HALF+100,cx+HALF-100,cy+HALF-100),np.random.default_rng(3)); print('like slopes',len(L),'level',max(l for _,_,l in L))
polys=[src]+[g for g,_,_ in L]; M=[mask(g,tr,sh) for g in polys]; rows=[]; allr=[]
def sh2(a,dx,dy): return cv2.warpAffine(np.nan_to_num(a,nan=-9999),np.float32([[1,0,-dx/G],[0,1,dy/G]]),(n,n),flags=cv2.INTER_LINEAR,borderValue=-9999)
for a,b,yrs in(('NASADEM 2000','Copernicus 2011-15',13),('NASADEM 2000','AW3D30 2006-11',9),('AW3D30 2006-11','Copernicus 2011-15',5)):
    A,B=Z[a],Z[b]; g1,g0=np.gradient(ndi.gaussian_filter(np.nan_to_num(A,nan=float(np.nanmedian(A))),1.5),G); g1=-g1
    base=~T['ice']&~T['water']&~excl&(slope>=8)&(slope<=45)&np.isfinite(A); base[::1,::1]&=(np.add.outer(np.arange(n),np.arange(n))%3==0); tot=np.zeros(2)
    for it in range(12):
        B2=sh2(B,*tot); d=B2-A; m=base&(B2>-9000)&(abs(d)<150); med=np.median(d[m]); m&=abs(d-med)<3*nmad(d[m]); X=np.c_[-g0[m],-g1[m],np.ones(m.sum())]; s=np.linalg.lstsq(X,d[m],rcond=None)[0]; tot+=s[:2]
        if np.hypot(*s[:2])<.1: break
    B2=sh2(B,*tot); d=np.where(B2>-9000,B2-A,np.nan); m=base&np.isfinite(d)&(abs(d)<150); c0=np.median(d[m]); d-=c0; sp=nmad(d[m]); steep=~T['ice']&~excl&(slope>=30)&np.isfinite(d); d[abs(d)>150]=np.nan
    U,W_=[],[]
    for mm in M:
        q=z[mm]; t1,t2=np.percentile(q,[33.33,66.67]); x=d[mm]; U.append(np.nanmean(x[q>=t2])); W_.append(np.nanmean(x[q<=t1]))
    U,W_=np.array(U),np.array(W_); S=hscore(U,W_); p=loo(S); s1=S[1:]
    rec={}
    for h in(1,2,5,10,15,20,30,40,60,80):
        k=0
        for i in range(1,len(U)):
            u,w=U[1:].copy(),W_[1:].copy(); u[i-1]-=h; w[i-1]+=h; q=hscore(u,w); k+=(loo(q)[i-1]<=.05 and q[i-1]>0)
        rec[h]=k/(len(U)-1)
    h50=next((h for h in rec if rec[h]>=.5),None); h90=next((h for h in rec if rec[h]>=.9),None)
    rows.append(dict(first=a,second=b,years_apart=yrs,shift_x_m=tot[0],shift_y_m=tot[1],offset_m=c0,spread_all_stable_m=sp,spread_steep_stable_m=nmad(d[steep&np.isfinite(d)]),like_slopes=len(U)-1,scar_upper_m=U[0],scar_lower_m=W_[0],scar_strength_m=S[0],scar_p=p[0],like_upper_nmad_m=nmad(U[1:]),like_lower_nmad_m=nmad(W_[1:]),like_strength_95th_m=np.percentile(s1,95),**{f'found_{h}m':v for h,v in rec.items()},half_found_at_m=h50,nine_in_ten_found_at_m=h90))
D=pd.DataFrame(rows).round(2); D.to_csv(RES+'tables/langtang_coarse.csv',index=False); print(D.T.to_string()); print('DONE')
