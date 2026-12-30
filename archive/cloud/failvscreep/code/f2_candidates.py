"""Merge the packet list, three open inventories and literature additions into one candidate table. Positions/dates/types only; no radar values."""
import csv,json,re,openpyxl,sys
W='./work/fvc/work/'
C=[]
def add(id,name,country,lat,lon,date,typ,vol,area,src,eid=''): C.append(dict(id=id,name=name,country=country,lat=lat,lon=lon,date=date,material=typ,volume_m3=vol,source_area_m2=area,position_source=src,usgs_eid=eid))
f=lambda x: float(x) if x not in('',None,'None') else None
P=list(csv.DictReader(open('./work/packet2/failures.csv')))
for r in P: add(r['id'],r['name'],r['country'],f(r['lat']),f(r['lon']),r['failure_date'],'',f(r['volume_m3']),None,'packet failures.csv')
U={int(r['Eid']):r for r in csv.DictReader(open(W+'usgs_Events.csv',encoding='utf-8-sig')) if r['Eid'].isdigit()}
import geopandas as gpd
g=gpd.read_file(W+'usgs_gis/GIS_shapefiles/event_outlines/event_outlines_WGS84.shp'); a={}
for i,n,ar in zip(g.Event_id,g.Name,g.Area):
    if n and n.startswith('Area_source') and n in('Area_source','Area_source_best'): a[int(i)]=float(ar)
link={350:'tracy_arm_2025',349:'blatten_birch_2025',322:'dickson_fjord_2023',307:'brienz_2023',321:'fluchthorn_2023',287:'chaos_canyon_2022',151:'elliot_creek_2020',147:'joffre_peak_2019',152:'anak_krakatau_2018',274:'baige_2018',192:'piz_cengalo_2017',273:'xinmo_maoxian_2017',4:'karrat_nuugaatsiaq_2017',81:'lamplugh_2016',59:'taan_fiord_2015',111:'flat_creek_2015'}
skip=('snow','debris flow','lahar','iceberg','submarine','outburst','dam')
D={c['id']:c for c in C}
for e,r in U.items():
    y=r['StartTime'][:4]
    if y<'2015': continue
    v=f(r['Volume']); ar=a.get(e)
    if e in link: D[link[e]].update(lat=f(r['Latitude']),lon=f(r['Longitude']),position_source='USGS ESEC v4 (10.5066/P90VGCSK) event %d'%e,usgs_eid=e,source_area_m2=ar,date=r['StartTime'][:10]); D[link[e]]['volume_m3']=D[link[e]]['volume_m3'] or v; continue
    if r['Type'].startswith(skip): continue
    if (v or 0)>=5e5 or (ar or 0)>=5e4: add('usgs%d'%e,r['Name'],r['Country'],f(r['Latitude']),f(r['Longitude']),r['StartTime'][:10],r['Type'],v,ar,'USGS ESEC v4 (10.5066/P90VGCSK) event %d'%e,e)
for i,n,c,la,lo,d,t,v in [ # HMA inventory (Zenodo 10458200) and glacier database (Zenodo 19477908); events not already present
 ('hma4','Sakkyong','India',27.640378,88.290547,'2015-11','rock-ice avalanche',None),('hma5','Mo Chu headwaters','Bhutan',28.123849,89.578027,'2015-11','rock-ice avalanche',None),
 ('hma6','Upper Kameng 2021','India',27.925814,92.666814,'2021-10','rock-ice avalanche',None),('hma7','Upper Kameng 2020','India',27.932072,92.67647,'2020-08','rock avalanche',None),
 ('hma12','Yazong, ShangChayu','China',29.053125,96.994005,'2018-07','rock avalanche',None),('hma17','XiaChayu','China',28.40625,97.494504,'2020-08','rock avalanche',None),
 ('hma18','Dege','China',31.82763,99.038082,'2016-11','rock-ice avalanche',None),('hma29','Upper Naltar','Pakistan',36.220482,74.085186,'2021-07','rock avalanche',1.4e7),
 ('hma45','Peilong gully','China',30.091611,94.933781,'2015-08','rock avalanche',1e6),('hma46','Bomi','China',30.272549,94.086453,'2017-05','rock avalanche',None),
 ('hma49','Dzhuku','Kyrgyzstan',41.950232,77.858991,'2022-07-08','ice avalanche',2e6),
 ('gl_degilmoni2019','Degilmoni Poyon','Tajikistan',38.9816,70.6894,'2019-08-03','glacier detachment',8.6e6),('gl_shuraki2017','Shuraki Kapali 2017','Tajikistan',38.972455,70.853594,'2017-07-10','glacier detachment',8.8e6),
 ('gl_shaklysu2019','Shaklysu','Tajikistan',39.014638,70.993374,'2019-07','glacier detachment',None),('gl_amney2019','Amney Machen 2019','China',34.82,99.44,'2019-07','glacier detachment',None),
 ('gl_dehdal2025','Dehdal','Tajikistan',38.9896,70.7177,'2025-10-25','glacier detachment',2e6),('gl_bukadaban2022','Bukadaban East','China',35.966499,90.864576,'2022-11-01','glacier detachment',4e7),
 ('gl_zelongnong2020','Zelongnong','China',29.616,94.988,'2020-09','glacier detachment',1.14e6),('gl_langtang2015','Langtang','Nepal',28.237596,85.498829,'2015-04-25','rock-ice avalanche',1.44e7)]:
    add(i,n,c,la,lo,d,t,v,None,'Zhong et al. inventory, 10.5281/zenodo.10458200' if i.startswith('hma') else 'Bashkova et al. database, 10.5281/zenodo.19477908')
for i,n,c,la,lo,d,t,v in [ # literature additions, provisional positions (checked later)
 ('bureya_2018','Bureya reservoir landslide','Russia',50.56,131.47,'2018-12-11','rock slide',2.45e7),('naga_2018','Naga (Tina-an), Cebu','Philippines',10.225,123.745,'2018-09-20','rock slide',2.7e7),
 ('yambali_2024','Yambali, Enga','Papua New Guinea',-5.38,143.36,'2024-05-24','rock avalanche',None),('pusa_2017','Pusa, Nayong','China',26.635,105.447,'2017-08-28','rock avalanche',6e5),
 ('kotropi_2017','Kotropi','India',31.91,76.89,'2017-08-13','debris slide',None),('alausi_2023','Alausi (Casual)','Ecuador',-2.207,-78.845,'2023-03-26','soil/debris slide',None),
 ('hapuku_2016','Hapuku River (Kaikoura earthquake)','New Zealand',-42.25,173.68,'2016-11-14','rock avalanche',1.7e7)]:
    add(i,n,c,la,lo,d,t,v,None,'provisional')
for i,la,lo in (('achoma_2020',-15.655,-71.785),('shuicheng_jichang_2019',26.27,104.67)):   # provisional
    D[i].update(lat=la,lon=lo,position_source='provisional')
json.dump(C,open(W+'cand0.json','w'),indent=0,default=str); print(len(C))
from shapely.geometry import Polygon,Point
F=json.load(open(W+'frames_all.json')); PO={k:Polygon(v) for k,v in F.items() if isinstance(v,list) and len(v)>=3}
import requests; from concurrent.futures import ThreadPoolExecutor
B='https://gws-access.jasmin.ac.uk/public/nceo_geohazards/LiCSAR_products'
hit={c['id']:[k for k,p in PO.items() if p.buffer(0).contains(Point(c['lon'],c['lat']))] if c['lat'] is not None else [] for c in C}
fr=sorted({k for v in hit.values() for k in v}); print('frames',len(fr))
def pairs(k):
    for _ in range(4):
        try: return k,sorted(set(re.findall(r'href="(\d{8}_\d{8})/?"',requests.get(f'{B}/{int(k[:3])}/{k}/interferograms/',timeout=90).text)))
        except Exception: pass
    return k,None
with ThreadPoolExecutor(6) as ex: PR=dict(ex.map(pairs,fr))
json.dump(PR,open(W+'pairs.json','w')); json.dump(hit,open(W+'hit.json','w'))
import datetime as dt
D_=lambda e:dt.datetime.strptime(e,'%Y%m%d')
for c in C:
    d=str(c['date']); d0=dt.datetime.strptime((d+'-01-01')[:10] if len(d)==4 else (d+'-01')[:10] if len(d)==7 else d[:10],'%Y-%m-%d'); cut=d0-dt.timedelta(14); s=[]
    for k in hit[c['id']]:
        q=[p for p in (PR[k] or []) if D_(p[9:])<=cut and (D_(p[9:])-D_(p[:8])).days<=96]; q1=[p for p in q if D_(p[9:])>cut-dt.timedelta(365)]; s.append(f'{k[:10]}:{len(q)}/{len(q1)}')
    print(c['id'][:24],d,c['volume_m3'],c['source_area_m2'],' '.join(s) or 'NO FRAME')
