"""Survey polygons -> table with date interval; match detector objects to them (overlap + dates)."""
import json,numpy as np,pandas as pd,geopandas as gpd,re
from rasterio.features import rasterize
import rasterio
def glba(C):
    g=gpd.read_file(C+'/lists/glba/GLBA_RAinventory_1984-2020.geojson')
    def f(s):
        s=str(s).replace('Pre ','').strip()
        return pd.to_datetime(s,dayfirst=True) if re.match(r'\d\d-\d\d-\d{4}',s) else pd.to_datetime(s,errors='coerce')
    g['t0']=g.Not_visibl.map(f); g['t1']=g.Visible.map(f); g['area']=g.Area_km2.astype(float); g['id']='GLBA_%s'%'' + g.OBJECTID.astype(str)
    return g[['id','area','t0','t1','geometry']]
def ste(C):
    g=gpd.read_file(C+'/lists/ste/StEliasRockAvalanches/StEliasRockAvalanches.shp')
    def f(s,k):
        p=re.findall(r'(\d+)/(\d+)/(\d+)',str(s)); 
        if not p: return pd.NaT
        m,d,y=map(int,p[0 if k==0 else -1]); y+= 0 if y>100 else (1900 if y>50 else 2000)
        try: return pd.Timestamp(y,m,d)
        except ValueError: return pd.NaT
    g['t0']=g.EventDate.map(lambda s:f(s,0)); g['t1']=g.EventDate.map(lambda s:f(s,1)); g['area']=g.Area.astype(float); g['id']='STE_'+g.RA.astype(str); g['iy']=g.ImageYear.astype(int); g['raw']=g.EventDate
    return g[['id','area','t0','t1','iy','raw','geometry']]
def season(t): return t.year if t.month<=9 else t.year+1      # first summer in which it can be seen
def match(g,R,d,pad=1):
    """pairs (event, object): overlap >= 20 % of either one, object's first image no earlier than 30 d before the last clean
    image of the survey, and object's last clean image no later than the end of the first summer after the event (a winter or
    spring deposit can be snowed over and come out again in summer)."""
    m=json.load(open(d+'/meta.json')); tr=rasterio.Affine(*m['transform']); sh=(m['h'],m['w']); g=g.to_crs(m['epsg']).reset_index(drop=True); out=[]; L={}
    byY=dict(tuple(R.groupby('y')))
    for k,e in g.iterrows():
        P=rasterize([(e.geometry,1)],sh,transform=tr,dtype=np.uint8,all_touched=True)>0; n=P.sum()
        if n==0: continue
        r,c=np.nonzero(P); a=np.s_[r.min():r.max()+1,c.min():c.max()+1]; Pa=P[a]
        for y in range(season(e.t1)-1,season(e.t1)+pad+1):
            if y not in byY: continue
            if y not in L: L[y]=dict(np.load(f'{d}/labels/{y}.npz'))
            for ch in 'AHB':
                l=L[y][ch][a][Pa]; u,ct=np.unique(l[l>0],return_counts=True)
                for q,cc in zip(u,ct):
                    o=byY[y]; o=o[(o.ch==ch)&(o.lab==q)]
                    if len(o)==0: continue
                    o=o.iloc[0]
                    if (cc>=.2*n or cc>=.5*o.px) and o['first']>=e.t0-pd.Timedelta(days=30) and o['last']<=pd.Timestamp(season(e.t1),12,31): out.append((k,e.id,e.area,o.name,ch,y,cc/n,cc/o.px))
    return g,pd.DataFrame(out,columns=['k','id','area','obj','ch','y','fe','fo'])
