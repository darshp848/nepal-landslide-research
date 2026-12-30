"""The failures used, their outlines and the image frames that see them best."""
from pipeline import *
from collections import Counter
PK=os.environ.get('OP_PACKET','./work/packet'); CJ=json.load(open(PK+'/cases.json'))
G=json.load(open(PK+'/optical_scar_outline.geojson'))['features']
GEOM={k:shapely.geometry.shape(v['geometry']) for k,v in CJ.items() if (v.get('volume_m3') or 0)>=5e6}
GEOM['langtang_2026']=shapely.geometry.shape([f for f in G if f['properties']['zone']=='scar'][0]['geometry'])
FAIL={k:v['failure_utc'][:10].replace('-','') for k,v in CJ.items() if k in GEOM}; FAIL['langtang_2026']='20260826'
VOL={k:v['volume_m3'] for k,v in CJ.items() if k in GEOM}; VOL['langtang_2026']=1e8
RUN_OUT={'langtang_2026':[shapely.geometry.shape(f['geometry']) for f in G if f['properties']['zone']!='scar']}
def setup(s):
    g=GEOM[s]; lon,lat=g.centroid.x,g.centroid.y; pr=pathrows(lon,lat); P,R,edge,epsg,_=pr[0]
    if s=='langtang_2026': P,R,edge,epsg,_=[q for q in pr if q[:2]==[141,40]][0]
    T=pyproj.Transformer.from_crs(4326,epsg,always_xy=True); tr=lambda q:shapely.transform(q,lambda c:np.c_[T.transform(c[:,0],c[:,1])])
    u=tr(g); cx,cy=round(u.centroid.x/60)*60,round(u.centroid.y/60)*60; half=61200 if s=='langtang_2026' else 25200
    return dict(site=s,lon=lon,lat=lat,path=P,row=R,edge=edge,epsg=epsg,cx=cx,cy=cy,half=half,poly=u,extra=[tr(q) for q in RUN_OUT.get(s,[])],prs=pr)
def slope_stats(ter,pts):
    e,n=np.nanmean(ter_at(ter,'de',pts)),np.nanmean(ter_at(ter,'dn',pts)); h=np.hypot(e,n)
    return dict(slope=float(np.nanmean(ter_at(ter,'slope',pts))),H=float(np.nanmean(ter_at(ter,'H',pts))),ice=float(np.nanmean(ter_at(ter,'ice',pts))),aspect=float(np.degrees(np.arctan2(e,n))%360),coh=float(h/np.nanmean(np.hypot(ter_at(ter,'de',pts),ter_at(ter,'dn',pts)))),de=float(e/h),dn=float(n/h))
if __name__=='__main__':
    for s in GEOM:
        z=setup(s); ter=terrain(s,z['cx'],z['cy'],z['epsg'],z['half']+900); p=poly_points(z['poly']); st=slope_stats(ter,p); s2=s2_list(z['lon'],z['lat'])
        x=[(q['tile'],q['orbit']) for q in s2 if int(q['date'])<int(FAIL[s])]; mr=z['poly'].minimum_rotated_rectangle; b=list(mr.exterior.coords); wd=min(math.dist(b[0],b[1]),math.dist(b[1],b[2]))
        print(s,FAIL[s],'PR',[(q[0],q[1],round(q[2])) for q in z['prs']],'epsg',z['epsg'],'area %.2f width %.0f chips %d'%(z['poly'].area/1e6,wd,len(p)),{k:round(v,2) for k,v in st.items()},'S2',len(x),Counter(x).most_common(3),min([q['date'] for q in s2]) if s2 else None,flush=True)
