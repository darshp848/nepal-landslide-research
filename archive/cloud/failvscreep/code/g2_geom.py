"""Terrain, glacier share, layover/shadow and sensitivity on the LiCSAR grid of a 40 x 40 km window about each case (no radar values). argv: ids or 'all'"""
import sys,os,json,datetime as dt; os.environ.setdefault('GDAL_CURL_CA_BUNDLE','/root/.ccr/ca-bundle.crt'); os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT='60',GDAL_HTTP_MAX_RETRY='4',GDAL_HTTP_RETRY_DELAY='2')
sys.path.insert(0,'./work/fvc/code'); from fv_lib import *
import rasterio,geopandas as gpd,requests; from rasterio.warp import reproject,Resampling,transform; from rasterio.transform import from_origin; from rasterio.features import rasterize; from shapely.geometry import shape
C={c['id']:c for c in json.load(open(F+'work/cand0.json'))}; PR=json.load(open(F+'work/pairs.json')); HIT=json.load(open(F+'work/hit.json'))
RG=[('01_alaska',(-180,51,-128,72)),('02_western_canada_usa',(-140,33,-105,66)),('06_iceland',(-25,63,-13,67)),('11_central_europe',(-6,42,20,48)),('12_caucasus_middle_east',(36,28,52,44)),('13_central_asia',(66,27,104,46)),('14_south_asia_west',(66,27,82,38)),('15_south_asia_east',(77,24,104,34)),('17_southern_andes',(-76,-56,-62,-20))]
def fdate(d): d=str(d); return dt.datetime.strptime(d+'-01' if len(d)==7 else d[:10],'%Y-%m-%d')
def counts(k,cut):
    q=[p for p in (PR[k] or []) if D(p[9:])<=cut and days(p)<=96]; return len(q),sum(D(p[9:])>cut-dt.timedelta(365) for p in q)
def s3(id,cut): return [k for k in HIT[id] if (lambda a:a[0]>=100 and a[1]>=20)(counts(k,cut))]
def dem_tile(la,lo):
    t=f"Copernicus_DSM_COG_10_{'N' if la>=0 else 'S'}{abs(la):02d}_00_{'E' if lo>=0 else 'W'}{abs(lo):03d}_00_DEM"; fn=f'{F}dem/{t}.tif'
    if not os.path.exists(fn):
        for i in range(4):
            r=requests.get(f'https://copernicus-dem-30m.s3.amazonaws.com/{t}/{t}.tif',timeout=180)
            if r.status_code==404: return None
            if r.ok: open(fn,'wb').write(r.content); break
    return fn if os.path.exists(fn) else None
def base_url(f): return f'https://gws-access.jasmin.ac.uk/public/nceo_geohazards/LiCSAR_products.public/{int(f[:3])}/{f}/metadata/{f}.geo.'
def main(id,o):
    lon,lat=o['lon'],o['lat']; cut=fdate(C[id]['date'])-dt.timedelta(14); fr=s3(id,cut); H=360; W=int(round(40.2/(111.32*np.cos(np.radians(lat))*.001))); fm={}
    for f in list(fr):
        try:
            v={}
            for k in 'ENU':
                with rasterio.open('/vsicurl/'+base_url(f)+k+'.tif') as d:
                    if k=='E': T=d.transform; shp=d.shape; res=T.a; col=(lon-T.c)/T.a; row=(lat-T.f)/T.e; win=(int(round(col-W/2)),int(round(row-H/2)))
                    a=d.read(1,window=rasterio.windows.Window(int(col)-5,int(row)-5,11,11),boundless=True,fill_value=0); a=a[a!=0]; v[k]=float(np.median(a)) if a.size else 0.
            fm[f]=dict(win=win,shape=shp,T=list(T)[:6],**v)
        except Exception as e: print(id,f,'NO METADATA',str(e)[:80])
    if not fm: json.dump(dict(id=id,frames={},note='no usable frame metadata'),open(f'{F}geom/{id}.json','w')); print(id,'none'); return
    f0=next(iter(fm)); T=fm[f0]['T']; T0=from_origin(T[2]+fm[f0]['win'][0]*T[0],T[5]+fm[f0]['win'][1]*T[4],T[0],-T[4])
    for f,m in fm.items(): # same ground cells for every frame (nearest whole pixel)
        a=(T0.c-m['T'][2])/m['T'][0]; b=(T0.f-m['T'][5])/m['T'][4]; m['win']=(int(round(a)),int(round(b))); m['misfit']=(round(a-round(a),2),round(b-round(b),2))
    ep=(32600 if lat>=0 else 32700)+int((lon+180)//6)+1; S_=30; N=1734; x,y=transform('EPSG:4326',f'EPSG:{ep}',[lon],[lat]); tr=from_origin(x[0]-N*15,y[0]+N*15,S_,S_); dem=np.full((N,N),np.nan,'f4')
    dx=.27/np.cos(np.radians(lat))
    for la in range(int(np.floor(lat-.27)),int(np.floor(lat+.27))+1):
        for lo in range(int(np.floor(lon-dx)),int(np.floor(lon+dx))+1):
            t=dem_tile(la,lo)
            if t:
                with rasterio.open(t) as d: a=np.full((N,N),np.nan,'f4'); reproject(rasterio.band(d,1),a,dst_transform=tr,dst_crs=f'EPSG:{ep}',dst_nodata=np.nan,resampling=Resampling.bilinear); dem=np.where(np.isfinite(a),a,dem)
    dem=np.nan_to_num(dem,nan=0.); sm=gaussian_filter(dem,1.7); gy,gx=np.gradient(sm,S_); gy=-gy; slope=np.degrees(np.arctan(np.hypot(gx,gy))); s_=np.radians(slope); a_=np.arctan2(-gx,-gy); dv=np.stack([np.cos(s_)*np.sin(a_),np.cos(s_)*np.cos(a_),-np.sin(s_)]).astype('f4')
    def grid(a): q=np.full((H,W),np.nan,'f4'); reproject(a.astype('f4'),q,src_transform=tr,src_crs=f'EPSG:{ep}',dst_transform=T0,dst_crs='EPSG:4326',resampling=Resampling.average,dst_nodata=np.nan); return q
    p=gpd.GeoSeries([shape(o['geom'])],crs=4326).to_crs(ep); src=grid(rasterize(p,(N,N),transform=tr).astype('f4'))
    b=(T0.c,T0.f-H*T0.a,T0.c+W*T0.a,T0.f); gl=np.zeros((H,W),bool)
    for n,q in RG:
        if q[0]<=lon<=q[2] and q[1]<=lat<=q[3]:
            r=gpd.read_file(f'zip://{F}rgi/{n}.zip',bbox=b)
            if len(r): gl|=rasterize(r.geometry,(H,W),transform=T0).astype(bool)
    G=dict(dem=grid(dem),slope=grid(slope),E=grid(dv[0]),N=grid(dv[1]),src=src,glac=gl); ssrc=np.nan_to_num(src)>=.5
    if ssrc.sum()<4: ssrc=np.nan_to_num(src)>=np.sort(np.nan_to_num(src).ravel())[-4]
    G['mask']=ssrc; row=[]; best=np.zeros((H,W),bool)
    for f,m in fm.items():
        U=max(-1,min(1,m['U'])); inc=np.arccos(U); h=np.hypot(m['E'],m['N'])
        if h<.1: m['s5']=0; continue
        l,s=layshadow(dem,S_,inc,m['E']/h,m['N']/h); ss=grid(dv[0]*m['E']+dv[1]*m['N']+dv[2]*m['U']); cl=(grid(l)<.5)&(grid(s)<.5); G['cl_'+f]=cl; G['ss_'+f]=ss; g=cl&(abs(ss)>=.3); best|=g
        m.update(inc=round(float(np.degrees(inc)),1),layover=round(float(grid(l)[ssrc].mean()),2),shadow=round(float(grid(s)[ssrc].mean()),2),sens=round(float(np.median(ss[ssrc])),2),s5=round(float(g[ssrc].mean()),2),pairs=counts(f,cut))
    np.savez_compressed(f'{F}geom/{id}.npz',T0=np.array(T0)[:6],**G); m=ssrc
    J=dict(id=id,frames=fm,cut=f'{cut:%Y-%m-%d}',px_e=111.32*np.cos(np.radians(lat))*T[0]*1000,px_n=-110.8*T[4]*1000,npx=int(m.sum()),slope=float(np.nanmean(G['slope'][m])),aspect=float(np.degrees(np.arctan2(np.nansum(G['E'][m]),np.nansum(G['N'][m])))%360),elev=float(np.nanmean(G['dem'][m])),glac=float(gl[m].mean()),s5_pass=[f for f in fm if fm[f]['s5']>=.25],s5_any=round(float(best[m].mean()),2))
    json.dump(J,open(f'{F}geom/{id}.json','w'),indent=0); print(id,J['npx'],'px slope %.0f asp %.0f elev %.0f gl %.2f'%(J['slope'],J['aspect'],J['elev'],J['glac']),' '.join(f"{f[:4]}:{v['s5']}(s{v.get('sens')},L{v.get('layover')},S{v.get('shadow')},{v.get('pairs')},{v['misfit']})" for f,v in fm.items()),flush=True)
if __name__=='__main__':
    O=json.load(open(F+'work/outlines.json')); L=list(O) if sys.argv[1]=='all' else sys.argv[1:]
    for i in L:
        if os.path.exists(f'{F}geom/{i}.json'): continue
        try: main(i,O[i])
        except Exception as e: import traceback; print(i,'ERR',repr(e)[:200]); traceback.print_exc()
