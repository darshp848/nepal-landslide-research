"""truthtest part B: windows, geometry and slope definitions. Geometry only: nothing here opens a radar pair."""
import os,sys,json,numpy as np; sys.path.insert(0,'./work/fc/code'); import mlcore as m
from scipy import ndimage as ndi
CA='/root/.ccr/ca-bundle.crt'; P='./work/fc/'
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif',GDAL_HTTP_MAX_RETRY='3',GDAL_HTTP_RETRY_DELAY='3',GDAL_HTTP_TIMEOUT='90',GDAL_CURL_CA_BUNDLE=CA,CURL_CA_BUNDLE=CA,GDAL_CACHEMAX='64',CPL_VSIL_CURL_CHUNK_SIZE='1048576')
import rasterio
from rasterio.windows import Window
B='https://gws-access.jasmin.ac.uk/public/nceo_geohazards/LiCSAR_products/'; HH,HW=110,140        # half window in pixels: about 24 x 22 km, so the inner 16 km has a full 1.5 km reference
def wcover(la0,lo0,ny,nx):
    """share of trees and of snow/ice/water per 0.001 degree cell (WorldCover 2021)"""
    out=[np.zeros((ny,nx),'f4') for _ in range(2)]; n=np.zeros((ny,nx),'f4')
    for ta in {int(np.floor(x/3)*3) for x in (la0,la0-ny*.001)}:
        for to in {int(np.floor(x/3)*3) for x in (lo0,lo0+nx*.001)}:
            u=f"/vsicurl/https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_{'N' if ta>=0 else 'S'}{abs(ta):02d}{'E' if to>=0 else 'W'}{abs(to):03d}_Map.tif"
            with rasterio.open(u) as d:
                t=d.transform; y0=max(0,int((t[5]-la0)/-t[4])); y1=min(d.height,int(np.ceil((t[5]-(la0-ny*.001))/-t[4]))); x0=max(0,int((lo0-t[2])/t[0])); x1=min(d.width,int(np.ceil((lo0+nx*.001-t[2])/t[0])))
                if y1<=y0 or x1<=x0: continue
                a=d.read(1,window=Window(x0,y0,x1-x0,y1-y0)); la=t[5]+(np.arange(y0,y1)+.5)*t[4]; lo=t[2]+(np.arange(x0,x1)+.5)*t[0]; iy=np.floor((la0-la)/.001).astype(int); ix=np.floor((lo-lo0)/.001).astype(int); Y,X=np.meshgrid(iy,ix,indexing='ij'); k=(Y>=0)&(Y<ny)&(X>=0)&(X<nx); I=(Y*nx+X)[k]; v=a[k]
                n+=np.bincount(I,minlength=ny*nx).reshape(ny,nx)
                for o,c in zip(out,((10,),(70,80))): o+=np.bincount(I,np.isin(v,c).astype('f4'),minlength=ny*nx).reshape(ny,nx)
    return [o/np.maximum(n,1) for o in out]
def geo(f,la,lo):
    """frame geometry in a window centred on la, lo; the formulas of fc_core.region"""
    c=f'{P}tt/geo/{f}_{la:.3f}_{lo:.3f}.npz'
    if os.path.exists(c): z=np.load(c); g={k:z[k] for k in z.files}
    else:
        g={}
        for k in ('E','N','U','hgt'):
            for n in range(4):
                try:
                    with rasterio.open(f'/vsicurl/{B}{int(f[:3])}/{f}/metadata/{f}.geo.{k}.tif') as d:
                        t=d.transform; r=int(round((la-t[5])/t[4]-.5))-HH; q=int(round((lo-t[2])/t[0]-.5))-HW; g[k]=np.nan_to_num(d.read(1,window=Window(q,r,2*HW,2*HH),boundless=True,fill_value=0)).astype('f4'); g['ref']=np.array([r,q,d.height,d.width]); g['ul']=np.array([t[5]+r*t[4],t[2]+q*t[0]]); break
                except Exception as e:
                    if '403' in str(e) or '429' in str(e): raise SystemExit('REFUSED '+str(e))
                    if '404' in str(e) or n==3: raise
        g['tree'],g['ice']=wcover(g['ul'][0],g['ul'][1],2*HH,2*HW); os.makedirs(P+'tt/geo',exist_ok=True); np.savez(c,**g)
    h,E,N,U=g['hgt'],g['E'],g['N'],g['U']; px=np.cos(np.radians(la))*111.32; py=110.9
    hs=m.G(h,1.0); gy,gx=np.gradient(hs); gx=gx/px; gy=-gy/py; mm=np.hypot(gx,gy)+1e-6; n=np.sqrt(1+mm*mm); dx,dy,dz=-gx/mm/n,-gy/mm/n,-mm/n; g['slope']=np.degrees(np.arctan(mm)); g['aspect']=np.degrees(np.arctan2(dx,dy))%360; g['sens']=E*dx+N*dy+U*dz; g['sg']=np.where(g['sens']>=0,1,-1).astype('f4')
    r=np.hypot(E,N)+1e-6; a=-(gx*E+gy*N)/r; inc=np.degrees(np.arccos(np.clip(U,-1,1))); al=np.degrees(np.arctan(a)); g['bad']=(al>inc)|(-al>90-inc); g['hp']=(h-m.G(h,15))/1000; g['cov']=(U!=0)&(h!=0); g['pix']=g['cov']&~g['bad']&(g['slope']>=5)&(abs(g['sens'])>=.3)&(g['ice']<=.3); g['px'],g['py']=px,py
    return g
def cell(g,la,lo): return np.floor((g['ul'][0]-np.asarray(la))/.001).astype(int),np.floor((np.asarray(lo)-g['ul'][1])/.001).astype(int)
def poly_mask(g,ring):
    """cells whose centre lies inside a ring of (lat, lon)"""
    from matplotlib.path import Path; ny,nx=g['hgt'].shape; Y,X=np.mgrid[:ny,:nx]; return Path([(b,a) for a,b in ring]).contains_points(np.c_[(g['ul'][1]+(X.ravel()+.5)*.001),(g['ul'][0]-(Y.ravel()+.5)*.001)]).reshape(ny,nx)
def circle(la,lo,r): t=np.linspace(0,2*np.pi,40); return [(la+r*np.sin(x)/110900,lo+r*np.cos(x)/(111320*np.cos(np.radians(la)))) for x in t]
