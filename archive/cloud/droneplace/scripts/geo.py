"""Terrain, sky, border and weather helpers. All data open, no login: Copernicus DEM (AWS), geoBoundaries, Open-Meteo, CelesTrak."""
import os, json, urllib.request, datetime, numpy as np, rasterio
from rasterio.merge import merge
from shapely.geometry import shape, Point
from shapely.ops import transform
from pyproj import Transformer
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.join(HERE,".."); CACHE=os.environ.get("DP_CACHE",os.path.join(ROOT,"cache")); os.makedirs(CACHE,exist_ok=True)
def get(u,t=200): return urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"research-script/1.0"}),timeout=t).read()
def cached(name,url):
    p=os.path.join(CACHE,name)
    if not os.path.exists(p) or os.path.getsize(p)==0: open(p,"wb").write(get(url))
    return p
_s=[]
for la,lo in [(27,85),(28,85),(27,86),(28,86),(28,84),(27,84)]:
    n=f"Copernicus_DSM_COG_10_N{la:02d}_00_E{lo:03d}_00_DEM"; _s.append(rasterio.open(cached(n+".tif",f"https://copernicus-dem-30m.s3.amazonaws.com/{n}/{n}.tif")))
dem,tr=merge(_s,bounds=(84.9,27.8,86.15,28.8)); dem=dem[0]
def rc(lat,lon): c,r=~tr*(lon,lat); return np.asarray(r).astype(int),np.asarray(c).astype(int)
def zat(lat,lon): r,c=rc(lat,lon); return dem[r,c].astype(float)
KY=110900.0
def horizon(lat,lon,h=2.0,rmax=40000,naz=180):
    z0=zat(lat,lon)+h; kx=111320*np.cos(np.radians(lat)); d=np.concatenate([np.arange(30,3000,30),np.arange(3000,rmax,90)]); out=np.zeros(naz)
    for i in range(naz):
        az=2*np.pi*i/naz; r,c=rc(lat+d*np.cos(az)/KY,lon+d*np.sin(az)/kx); ok=(r>=0)&(r<dem.shape[0])&(c>=0)&(c<dem.shape[1])
        out[i]=max(0,np.degrees(np.arctan2(dem[r[ok],c[ok]]-d[ok]**2/14653300-z0,d[ok]).max()))
    return out
def los(a,b,ha=2.0,hb=0.5):
    """clear line of sight between (lat,lon) a and b?"""
    kx=111320*np.cos(np.radians(a[0])); D=np.hypot((a[0]-b[0])*KY,(a[1]-b[1])*kx); n=max(3,int(D/25)); f=np.linspace(0,1,n)[1:-1]
    f=f[(f*D>60)&((1-f)*D>60)]
    if len(f)==0: return True,D
    z=zat(a[0]+f*(b[0]-a[0]),a[1]+f*(b[1]-a[1])); line=(zat(*a)+ha)*(1-f)+(zat(*b)+hb)*f
    return bool((z<line).all()),D
gy,gx=np.gradient(dem,abs(tr.e)*KY,tr.a*111320*np.cos(np.radians(28.3))); slope=np.degrees(np.arctan(np.hypot(gx,gy)))
UTM=Transformer.from_crs(4326,32645,always_xy=True).transform
_g=json.load(open(os.path.join(ROOT,"data","optical_scar_outline.geojson"))); scar=shape(_g["features"][0]["geometry"])
def border():
    j=json.loads(get("https://www.geoboundaries.org/api/current/gbOpen/NPL/ADM0/")) if not os.path.exists(os.path.join(CACHE,"npl.geojson")) else {"gjDownloadURL":""}
    return transform(UTM,shape(json.load(open(cached("npl.geojson",j["gjDownloadURL"])))["features"][0]["geometry"])).boundary
def scar_points(n,seed=7):
    rng=np.random.default_rng(seed); a,b,c,d=scar.bounds; P=[]
    while len(P)<n:
        x,y=rng.uniform(a,c),rng.uniform(b,d)
        if scar.contains(Point(x,y)): P.append((y,x))
    return P
MU=398600.4418; T0=datetime.datetime(2026,12,24)
def _site(lat,lon,h):
    a=6378.137;f=1/298.257223563;e2=f*(2-f);la,lo=np.radians(lat),np.radians(lon);N=a/np.sqrt(1-e2*np.sin(la)**2);k=h/1000
    return la,lo,np.array([(N+k)*np.cos(la)*np.cos(lo),(N+k)*np.cos(la)*np.sin(lo),(N*(1-e2)+k)*np.sin(la)])
def _azel(x,y,z,s):
    la,lo,r=s; dx,dy,dz=x-r[0],y-r[1],z-r[2]; E=-np.sin(lo)*dx+np.cos(lo)*dy; N=-np.sin(la)*np.cos(lo)*dx-np.sin(la)*np.sin(lo)*dy+np.cos(la)*dz; U=np.cos(la)*np.cos(lo)*dx+np.cos(la)*np.sin(lo)*dy+np.sin(la)*dz
    return np.degrees(np.arctan2(E,N))%360,np.degrees(np.arcsin(U/np.sqrt(E**2+N**2+U**2)))
def walker(inc,alt,planes,per,raan0=0):
    a=6378.137+alt; n=np.sqrt(MU/a**3); return np.array([(a,np.radians(inc),np.radians(raan0+360*i/planes),2*np.pi*(j/per+i/(planes*per)),n) for i in range(planes) for j in range(per)])
def azel_walker(W,lat,lon,h,sec):
    t=np.asarray(sec,float)[None,:]; a,i,O,u,n=[W[:,k][:,None] for k in range(5)]; O=O-7.2921159e-5*t; u=u+n*t
    return _azel(a*(np.cos(O)*np.cos(u)-np.sin(O)*np.sin(u)*np.cos(i)),a*(np.sin(O)*np.cos(u)+np.cos(O)*np.sin(u)*np.cos(i)),a*np.sin(u)*np.sin(i),_site(lat,lon,h))
def azel_tle(sats,lat,lon,h,sec):
    from sgp4.api import SatrecArray,jday
    j0,f0=jday(T0.year,T0.month,T0.day,0,0,0); fr=f0+np.asarray(sec,float)/86400; e,r,v=SatrecArray(sats).sgp4(np.full(len(fr),j0),fr)
    g=np.radians((280.46061837+360.98564736629*(j0-2451545.0+fr))%360); c,s=np.cos(g),np.sin(g)
    az,el=_azel(r[...,0]*c+r[...,1]*s,-r[...,0]*s+r[...,1]*c,r[...,2],_site(lat,lon,h)); el[e!=0]=-90; return az,el
def azel_geo(lon_sat,lat,lon,h): l=np.radians(lon_sat); a=42164.0; az,el=_azel(a*np.cos(l),a*np.sin(l),0.0,_site(lat,lon,h)); return float(az),float(el)
def above(az,el,hor,emin): return el>np.maximum(emin,hor[np.round(np.asarray(az)/360*len(hor)).astype(int)%len(hor)])
def tle(name):
    from sgp4.api import Satrec
    L=open(cached(name+".tle",f"https://celestrak.org/NORAD/elements/gp.php?GROUP={name}&FORMAT=tle")).read().splitlines(); return [Satrec.twoline2rv(L[i+1],L[i+2]) for i in range(0,len(L)-2,3)]
