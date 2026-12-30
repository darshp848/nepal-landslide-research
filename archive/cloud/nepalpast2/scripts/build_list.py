"""List of published events near ice in Nepal, with the clear Landsat images that bracket each one. usage: build_list.py CACHE OUTCSV
Clear = scene (any month, any cloud cover) with >= 70 % of a 3 x 3 km window free of cloud, bright haze and gaps. Tier 2 scenes left out (some are misplaced by km)."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lslib import *
import pandas as pd,geopandas as gpd,io,zipfile
from concurrent.futures import ThreadPoolExecutor
from pyproj import CRS,Transformer
W,out=sys.argv[1:3]
ice=gpd.read_file(W+'/rgi/nepal.gpkg').to_crs(32645); iu=ice.union_all()
zf=W+'/lists/ne.zip'
if not os.path.exists(zf): r=requests.get('https://naciscdn.org/naturalearth/10m/cultural/ne_10m_admin_0_countries.zip',timeout=120); r.raise_for_status(); open(zf,'wb').write(r.content)
ne=gpd.read_file('zip://'+zf); ne=ne[ne.ADMIN.isin(['Nepal','China','India'])][['ADMIN','geometry']]
E=[('Seti, Annapurna IV west side',28.530416,84.051029,'2012-05-05','','rock-ice avalanche','sure','Zhong 2024 list, doi 10.5281/zenodo.14209995',False,'date from TASK.md and Byers 2019; month in list'),
('Saldim Peak above Langmale lake, Barun (point is the lake)',27.8131,87.1392,'2017-04-20','','rockfall that became a rock-ice avalanche, then a lake flood','unsure (deposit size not given)','Byers 2019, doi 10.1007/s10346-018-1079-9',False,'about 0.3 million m3 reported'),
('Nupchu valley, Kanchenjunga (point is the debris cone)',27.774328,87.941064,'2022-08-16/2022-08-21',0.6,'ice-debris avalanche','unsure (ice share not given)','Byers 2024, doi 10.5194/tc-18-711-2024',False,'area is total area covered; smaller pulses from 2020'),
('Langtang Lirung north face',28.288,85.527,'2026-08-26','','rock-ice avalanche','sure','TASK.md point; Carla 2026, doi 10.1007/s10346-026-02886-8',False,'about 100-120 million m3 reported'),
('Chamar (Budhi Gandaki)',28.534,84.935,'2026-10-10','','rock avalanche with some ice','sure','TASK.md point; Stimson Center report 2026',False,'10 Oct UTC = 11 Oct Nepal time; 15-30 million m3 reported'),
('Sakkyong, Sikkim, India (outside Nepal, inside the longitude range)',27.640,88.291,'2015-11','','listed as rock or ice avalanche','unsure','Zhong 2024 list, doi 10.5281/zenodo.14209995',False,'trigger given as heavy rain')]
C=['place','lat','lon','event_date','deposit_area_km2','type','how_sure','source','earthquake_triggered','note']; D=pd.DataFrame(E,columns=C)
z=pd.read_excel(W+'/lists/Paper2_Rock_ice_avalanches_in_HMA_Landslides.xlsx',header=None); z=z[pd.to_numeric(z[4],errors='coerce').notna()]; D.loc[5,['lat','lon']]=[float(z[z[3].astype(str).str.contains('Nov 2015')][5].iloc[0]),float(z[z[3].astype(str).str.contains('Nov 2015')][4].iloc[0])]
f=gpd.read_file(W+'/lists/roback/Roback_Nepal_final_files/Full20170209.shp').to_crs(32645); f['km2']=f.geometry.area/1e6; f=f[f.km2>=.1]; f=f[f.geometry.distance(iu)<=3000]
g=f.geometry.representative_point().to_crs(4326); zl=gpd.GeoSeries(gpd.points_from_xy([85.499152],[28.242592]),crs=4326).to_crs(32645).iloc[0]; hit=f.geometry.distance(zl); lang=hit.idxmin()
R=pd.DataFrame({'place':['Langtang village avalanche' if i==lang else f'2015 earthquake slide, map number {i}' for i in f.index],'lat':g.y.round(4),'lon':g.x.round(4),'event_date':'2015-04-25','deposit_area_km2':f.km2.round(3),
 'type':['rock-ice avalanche' if i==lang else 'slide, kind not stated' for i in f.index],'how_sure':['sure' if i==lang else 'unsure (kind not stated)' for i in f.index],
 'source':['Roback 2018 map, doi 10.1016/j.geomorph.2017.01.030'+('; Zhong 2024 list' if i==lang else '') for i in f.index],'earthquake_triggered':True,'note':['mapped outline = source + path + deposit; trigger given as '+t for t in f.Trigger]})
print('Langtang polygon',lang,'distance of Zhong point m',round(hit[lang])); D=pd.concat([D,R],ignore_index=True)
p=gpd.GeoDataFrame(D,geometry=gpd.points_from_xy(D.lon,D.lat),crs=4326); D['country']=gpd.sjoin(p,ne,how='left',predicate='within').groupby(level=0).ADMIN.first(); pu=p.to_crs(32645); D['km_to_ice']=(pu.distance(iu)/1000).round(2)
for n,(la,lo) in {'km_to_Langtang_Lirung_2026':(28.288,85.527),'km_to_Chamar_2026':(28.534,84.935)}.items(): q=gpd.GeoSeries(gpd.points_from_xy([lo],[la]),crs=4326).to_crs(32645).iloc[0]; D[n]=(pu.distance(q)/1000).round(2)
def rng(s):
    a=s.split('/'); 
    if len(s)==7: return pd.Timestamp(s+'-01'),pd.Timestamp(s+'-30')
    return pd.Timestamp(a[0]),pd.Timestamp(a[-1])
def clear(it,lon,lat):
    a=it['assets']; e=it['properties'].get('proj:epsg') or int(str(it['properties'].get('proj:code','EPSG:32645')).split(':')[-1]); e=32645 if lon>=84 else 32644; crs=CRS.from_epsg(e)
    X,Y=Transformer.from_crs(4326,crs,always_xy=True).transform(lon,lat); tr,h,w=grid((X-1500,Y-1500,X+1500,Y+1500))
    try: q=read(a['qa_pixel']['href'],crs,tr,h,w,nearest=True,fill=1); g_,n_,s_=[read(a[b]['href'],crs,tr,h,w).astype(np.float32)*2.75e-5-.2 for b in ('green','nir08','swir16')]
    except Exception: return 0.
    ok=(q&1)==0; nd=(g_-s_)/(g_+s_+1e-6); cl=((((q>>8)&3)==3)&(((q>>12)&3)!=3)&(n_>=.34))|((nd<.4)&(n_>.4)&(s_>.25)); return float((ok&~cl).mean())
def brk(k):
    r=D.loc[k]; a,b=rng(r.event_date); bb=[r.lon-.01,r.lat-.01,r.lon+.01,r.lat+.01]; res=[]
    for t0,t1,rev in ((a-pd.Timedelta(days=900),a-pd.Timedelta(days=1),True),(b+pd.Timedelta(days=1),b+pd.Timedelta(days=900),False)):
        f=[x for x in search('landsat-c2-l2',bb,f'{t0:%Y-%m-%d}/{t1:%Y-%m-%d}') if x['properties']['eo:cloud_cover']<=85 and x['id'].endswith('T1') and 'swir16' in x['assets']]; f.sort(key=lambda x:x['properties']['datetime'],reverse=rev); hit=''
        for x in f[:60]:
            if clear(x,r.lon,r.lat)>=.7: hit=x['properties']['datetime'][:10]; break
        res.append(hit)
    return res
with ThreadPoolExecutor(8) as ex: B=list(ex.map(brk,D.index))
D['last_clear_image_before']=[b[0] for b in B]; D['first_clear_image_after']=[b[1] for b in B]
cr=lambda r:'yes' if r.last_clear_image_before and r.first_clear_image_after and (pd.Timestamp(r.last_clear_image_before)<pd.Timestamp('2015-04-25')<pd.Timestamp(r.first_clear_image_after)) else 'no'
D['interval_crosses_April_2015']=[cr(r) for r in D.itertuples()]
D['interval_crosses_2007_2008']=['yes' if a and b and a<'2008-04-01'<=b else 'no' for a,b in zip(D.last_clear_image_before,D.first_clear_image_after)]
D.to_csv(out,index=False); print(D[['place','country','event_date','deposit_area_km2','km_to_ice','last_clear_image_before','first_clear_image_after','km_to_Langtang_Lirung_2026','km_to_Chamar_2026']].to_string())
