"""Fix the list of independently measured slopes. Uses surveys, papers and frame geometry only."""
import io,re,zipfile,json,pickle,hashlib,datetime as dt,pandas as pd; from tt_lib import *; from pyproj import Transformer
from matplotlib.path import Path
T03=Transformer.from_crs(21781,4326,always_xy=True); polys=json.load(open(P+'tt/polys.json')); PR=json.load(open(P+'tt/pairs_b.json'))
nd=lambda p:(pd.Timestamp(p[9:])-pd.Timestamp(p[:8])).days
NL={f:sum(72<=nd(p)<=96 for p in v if p[:4]>='2015') for f,v in PR.items()}
z=zipfile.ZipFile(P+'tt/src/permos.zip'); rd=lambda n:pd.read_csv(io.BytesIO(z.read(f'PERMOS-DOI-2025-01/Data/tgs_{n}_20250627.csv')),sep=None,engine='python'); si=rd('site').set_index('name'); da=rd('data'); da['t']=pd.to_datetime(da.survey_date); C=[]
# A. Swiss survey network: points measured at least 3 times over at least 3 years since mid 2014, speed vector by a straight line fit
for s,D in da[da.t>='2014-06-01'].groupby('site_name'):
    pts=[]
    for p,g in D.groupby('point_name'):
        g=g.sort_values('t'); T=(g.t-g.t.iloc[0]).dt.days.values/365.25
        if len(g)<3 or T[-1]<3: continue
        lo,la=T03.transform(g.e.mean(),g.n.mean()); pts.append((la,lo,*[np.polyfit(T,g[c]-g[c].iloc[0],1)[0]*100 for c in 'enh']))
    C.append(dict(name=si.alter_name[s].replace('_',' '),kind=si.morphology[s],method='repeated '+('GNSS' if si.method[s]=='dGPS' else 'total station')+' survey of marked points',source='PERMOS Database 2025, doi 10.13093/permos-2025-01, site '+s,period='2014-2024',pts=np.array(pts),la=float(np.mean([p[0] for p in pts])),lo=float(np.mean([p[1] for p in pts]))))
# B. permanent GNSS receivers of the Mattertal network; no outline published: circle of 0.04 km2, the smallest size the rules allow
gz=zipfile.ZipFile(P+'tt/src/pangaea/gnss_derived_data_products.zip')
def gn(st):
    g=pd.concat([pd.read_csv(gz.open(n)) for n in gz.namelist() if re.search(rf'/{st}_gps_differential__batch__daily_\d{{4}}\.csv',n)]); g['t']=pd.to_datetime(g['time'],utc=True); g=g.sort_values('t'); q=g[g.t>='2014-10-01']; g=q if len(q)>300 else g; g=g.dropna(subset=['e [m]','n [m]','h [m]']); T=(g.t-g.t.iloc[0]).dt.days.values/365.25; return [np.polyfit(T,g[c],1)[0]*100 for c in ('e [m]','n [m]','h [m]')],str(g.t.min())[:4]+'-'+str(g.t.max())[:4]
for nm,sts in {'Laengschnee slope':{'LS01':(629468,109279),'LS04':(629453,109178)},'Laengschnee ridge':{'RL01':(629497,109576)},'Gugla ridge':{'GU02':(629717,109034),'GU03':(629761,108991)},'Breithorn slope bottom':{'BH12':(629598,110119)},'Breithorn slope middle':{'BH07':(629788,110182)},'Breithorn slope top':{'BH09':(630158,110218)},'Wisse Schijen':{'WYS1':(624011.5,105068.6)},'Laengschnee south':{'LS12':(629053.7,109268.2)},'Randa Grossgufer':{'RA01':(625797.2,107096.7),'RA02':(625772.6,107086.7)}}.items():
    v=[gn(s) for s in sts]; e,n=np.mean(list(sts.values()),0); lo,la=T03.transform(e,n); C.append(dict(name=nm,kind='rock slope or landslide',method='permanent GNSS receiver '+' and '.join(sts),source='Beutel et al. 2022, doi 10.1594/PANGAEA.948334',period=v[0][1],vec=np.mean([x[0] for x in v],0),la=la,lo=lo,ring=circle(la,lo,113),note='no outline published: circle of 0.04 km2'))
# C. papers. hor = horizontal speed, motion taken as straight downslope
U='Munroe and Handwerger 2024, doi 10.1016/j.qsa.2024.100188'; r=lambda ha:np.sqrt(ha*1e4/np.pi)
for nm,la,lo,ha,v in (('La Sal RSC',38.446,-109.259,18.0,14.7),('La Sal MC',38.446,-109.253,13.5,18.5),('La Sal DC-A',38.459,-109.229,13.4,1.6),('La Sal DC-B',38.448,-109.220,8.0,6.4)): C.append(dict(name=nm,kind='rock glacier',method='repeated GNSS survey',source=U,period='2021-2023',hor=v,la=la,lo=lo,ring=circle(la,lo,r(ha)),note='circle of the published area'))
C.append(dict(name='Weissenkar',kind='rock glacier',method='yearly geodetic survey of 18 points',source='V. Kaufmann, TU Graz, staff.tugraz.at/viktor.kaufmann/Weissenkar_Rock_Glacier; size: Kellerer-Pirklbauer et al. 2025, doi 10.1016/j.geomorph.2025.110117',period='2014-2018',hor=11.0,la=46.9581,lo=12.7531,ring=circle(46.9581,12.7531,r(12.5)),note='circle of the published area'))
A0=(46.9492,10.7147); toll=lambda x,y:(A0[0]-(y-620)*5.06/110900,A0[1]+(x-220)*5.06/(111320*np.cos(np.radians(46.95)))); ring=[toll(x,y) for x,y in ((470,490),(540,485),(545,665),(520,655),(500,620),(480,590),(478,560),(455,530),(470,490))]
C.append(dict(name='Hochmais (Gepatsch)',kind='rockslide',method='triangulation, total station, levelling',source='Zangerl et al. 2010, Engineering Geology 112, 53-67',period='1966-2004',tot=2.8,la=float(np.mean([a for a,_ in ring[:-1]])),lo=float(np.mean([b for _,b in ring[:-1]])),ring=ring,note='outline read off the published map; measured before the radar years; partly wooded'))
C.append(dict(name='Patigno',kind='landslide',method='permanent GNSS station',source='Patigno landslide, Northern Apennines, abstract at researchgate.net/publication/349174646',period='2004-2020',vec=np.array([4.3/2**.5,-4.3/2**.5,-.65]),la=44.3525,lo=9.7639,ring=circle(44.3525,9.7639,200),note='place of the hamlet; circle of 0.13 km2, size not given; vegetated, inhabited'))
def inside(f,la,lo): v=polys.get(f); q=np.array(v[:len(v)//2*2]).reshape(-1,2) if v and len(v)>5 else None; from_=None; return q is not None and _hull(q).contains(_pt(lo,la))
from shapely.geometry import Polygon,MultiPoint as _MP,Point as _pt; _hull=lambda q:Polygon(q).convex_hull.buffer(.2)          # generous: the frame's own geometry decides (cells without radar view are never used)
out=[];SK=[]
for c in C:
    best=None; why=[]
    for f in polys:
        if not inside(f,c['la'],c['lo']): continue
        if f not in NL: print('no pair list for',f,'needed for',c['name'],flush=True); continue
        if NL[f]<30: why.append(f'{f[:4]} has {NL[f]} long pairs'); continue
        try: g=geo(f,round(c['la'],3),round(c['lo'],3))
        except Exception as e: why.append(f'{f}: {str(e)[:60]}'); continue
        ny,nx=g['hgt'].shape
        if 'pts' in c:                                                       # outline: hull of the surveyed points that move at least 1 cm/yr, plus half a cell (50 m); speed: median of their surveyed vectors put into the line of sight
            q=c['pts']; q=q[np.sqrt((q[:,2:]**2).sum(1))>=1]; k=np.cos(np.radians(c['la'])); h=_MP([(o,a/1) for a,o in zip(q[:,0]/k,q[:,1])]).convex_hull.buffer(50/(111320*k)); M=poly_mask(g,[(y*k,x) for x,y in h.exterior.coords])&g['pix']
            y,x=cell(g,q[:,0],q[:,1]); l=q[:,2]*g['E'][y,x]+q[:,3]*g['N'][y,x]+q[:,4]*g['U'][y,x]; pred=np.full((ny,nx),float(np.median(l)))*(np.sign(g['sg'][M].sum()) if M.any() else 1); c['npts']=len(q)
        else:
            M=poly_mask(g,c['ring'])&g['pix']; pred=np.zeros((ny,nx),'f4')
            if 'vec' in c: pred=(c['vec'][0]*g['E']+c['vec'][1]*g['N']+c['vec'][2]*g['U'])*g['sg']
            else: pred=abs(g['sens'])*(c['hor']/np.cos(np.radians(g['slope'])) if 'hor' in c else c['tot'])
        n=int(M.sum())
        if n<4: why.append(f'{f[:4]}: only {n} usable cells'); continue
        s=float(abs(g['sens'])[M].mean()); l=float(pred[M].mean())
        if not .95<=l<=8: why.append(f'{f[:4]}: {l:.1f} cm/yr in the line of sight'); continue
        if best is None or s>best['sens']: best=dict(frame=f,n=n,sens=s,los=l,along=l/max(s,.3),slope=float(g['slope'][M].mean()),aspect=float(np.degrees(np.arctan2(np.sin(np.radians(g['aspect'][M])).mean(),np.cos(np.radians(g['aspect'][M])).mean()))%360),elev=float(g['hgt'][M].mean()),tree=float(g['tree'][M].mean()),cells=[[int(a),int(b)] for a,b in np.argwhere(M)],long_pairs=NL[f])
    if best: out.append(dict(name=c['name'],kind=c['kind'],method=c['method'],source=c['source'],period=c['period'],note=c.get('note','outline = hull of the surveyed points that move at least 1 cm/yr, plus 50 m'),lat=round(c['la'],3),lon=round(c['lo'],3),**best))
    else: SK.append((c['name'],'; '.join(why) or 'no radar frame'))
D=pd.DataFrame(out); pd.set_option('display.width',250); print(D[['name','period','frame','n','sens','los','along','slope','aspect','elev','tree','long_pairs']].round(2).to_string()); print('left out:'); [print(' ',*x) for x in SK]
json.dump(dict(slopes=out,left_out=SK),open(P+'tt/slopes_list.json','w'),indent=1,default=float)
