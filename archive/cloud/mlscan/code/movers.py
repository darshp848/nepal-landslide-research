"""Published moving-slope inventories -> pixel footprints (testing only). usage: movers.py WORK OUT REGION[,REGION]"""
import os,sys,re,glob,json,pickle,sqlite3,shapefile,rasterio,shapely,numpy as np
from shapely import wkb,unary_union
from shapely.geometry import shape,box
from rasterio.features import rasterize,shapes
from rasterio.transform import from_origin
from pyproj import Transformer
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import mlcore as m
W=sys.argv[1]; RG=json.load(open(os.path.dirname(os.path.abspath(__file__))+'/regions.json'))
def gpkg(p):
    c=sqlite3.connect(p); c.row_factory=sqlite3.Row; t=c.execute("select table_name from gpkg_contents where data_type='features'").fetchone()[0]; gc=c.execute("select column_name,srs_id from gpkg_geometry_columns where table_name=?",(t,)).fetchone(); o=[]
    for r in c.execute(f'select * from "{t}"'):
        d=dict(r); b=d.pop(gc[0])
        if b: d['geom']=shapely.force_2d(wkb.loads(b[8+[0,32,48,48,64][(b[3]>>1)&7]:])); o.append(d)
    if gc[1]!=4326:
        T=Transformer.from_crs(gc[1],4326,always_xy=True)
        for d in o: d['geom']=shapely.transform(d['geom'],lambda a:np.column_stack(T.transform(a[:,0],a[:,1])))
    return o
def objs(name,polys):
    Rg=m.Region(f'{W}/lic/{name}',want_u=False); b=Rg.bb; T=from_origin(b[0],b[3],2e-4,2e-4); u=unary_union([p.buffer(0) for p in polys]); u=list(getattr(u,'geoms',[u])); o=[]
    for g in u:
        if g.is_empty or not g.intersects(box(*b)): continue
        a=rasterize([g],out_shape=(2000,2000),transform=T).reshape(400,5,400,5).mean((1,3))>=.5; a&=Rg.ok
        if a.sum()>=3: ys,xs=np.where(a); Y=slice(int(ys.min()),int(ys.max())+1); X=slice(int(xs.min()),int(xs.max())+1); o.append(((Y,X),a[Y,X]))
    return o
def raw(name):
    n=name.split('_')[0]; x,y=RG[name]['c']; b=box(x-.2,y-.2,x+.2,y+.2); I=W+'/inv/'
    cci=lambda a:[r['geom'] for r in gpkg(glob.glob(f'{I}15467203/x/*/*SINGLE*/AREA_{a}*/*_MA_*.gpkg')[0]) if str(r['VelClass']) not in('0','1','None')]
    if n=='ALPF': return [r['geom'] for r in gpkg(glob.glob(I+'18929451/*.gpkg')[0]) if r['insar_class']=='moving_area' and str(r['vel_class']) not in('0','1')]
    if n=='TURK': return [r['geom'] for r in gpkg(glob.glob(I+'18335207/*.gpkg')[0]) if r['class']!='Stabilized']
    if n=='CALI':
        sf=shapefile.Reader(glob.glob(I+'usgs/x/**/*.shp',recursive=True)[0]); return [shape(s.__geo_interface__) for s,r in zip(sf.shapes(),sf.records()) if s.shapeTypeName!='NULL' and len(s.points)>3 and r[2]!='4']
    if n in('ANDE','TIEN','NZSA'): return cci({'ANDE':'15','TIEN':'13','NZSA':'16'}[n])
    if n in('PAMR','TIBE','HENG','KUNL'):
        o=[]
        for f in glob.glob(I+'15847163/x/TPRoGI_velocity_field/*.tif'):
            q=re.findall(r'RGU(\d+)N(\d+)E',f)[0]; X,Y=int(q[1])/1e4,int(q[0])/1e4
            if not(b.bounds[0]-.02<X<b.bounds[2]+.02 and b.bounds[1]-.02<Y<b.bounds[3]+.02): continue
            with rasterio.open(f) as z: a=(np.nan_to_num(z.read(1))>=5).astype('u1'); o+=[shape(g).buffer(1e-4) for g,v in shapes(a,transform=z.transform) if v]
        return o
    return []
MV={n:objs(n,raw(n)) for n in sys.argv[3].split(',')}; pickle.dump(MV,open(sys.argv[2],'wb')); print({n:(len(v),np.percentile([a[1].sum() for a in v] or [0],[10,50,90]).tolist()) for n,v in MV.items()})
