"""Build the case table with outcomes from publications and mapped traces only. Reads NO height model."""
import pandas as pd, numpy as np, shapefile, openpyxl, re, warnings, sys, hashlib
warnings.filterwarnings('ignore')
P,D,O=sys.argv[1:4]          # packet dir, downloads dir, output dir
WHY={'Zhong2024':'large (>1 million m3 or >1 km long) or deadly rock/ice avalanches known in High Mountain Asia from literature and images; famous disasters over-represented',
 'USGS-seismic':'events that made a seismic signal and could be confirmed by images, papers or press; world-wide, mostly North America and Alps',
 'StElias':'systematic Landsat survey 1984-2019, every rock avalanche >0.1 km2 seen in 3700 km2','Chugach':'systematic Landsat survey 1984-2024 in 4600 km2',
 'GlacierBay':'systematic Landsat survey 1984-2016 in 5000 km2','AaronMcDougall2019':'45 well-described rock avalanches picked for runout modelling',
 'Schneider2011/Christen':'large rock-ice avalanches picked because they ran far or were well described (list seen only through Christen thesis)','collapses.csv':'mixed: glacier-failure list, seismic list, High Asia list'}
R=[]
def add(id,name,region,place,lat,lon,date,kind,V,A,lst,main,wide,grade,chk,flow,src,note='',disp='',other='',atype='source',reason=''):
    R.append(dict(case_id=id,name=name,region=region,place=place,lat=lat,lon=lon,date=date,kind=kind,kind_disputed=disp,volume_m3=V,area_m2=A,area_is=atype if A else '',list=lst,other_lists=other,why_listed=WHY[lst],
      outcome=main,outcome_wide=wide,grade=grade,checked_to_km=chk,flow_ran_km=flow,evidence=src,note=note,reason_left_out=reason))
M=1e6; HI,TI,KP,CA,AL,AK,WN,AN,TW,NZ='Himalaya','SE Tibet-Hengduan','Karakoram-Pamir-Tien Shan','Caucasus','Alps','Alaska-Yukon','W Canada-W USA','Andes','Taiwan','New Zealand'
Z='Zhong2024'; U='USGS-seismic'; S='Schneider2011/Christen'; Am='AaronMcDougall2019'; zs='Zhong 2024 inventory, trace mapped on images (10.5281/zenodo.14209995)'; us='USGS seismogenic landslide database v4, mapped on images (ScienceBase 68221c34d4be02673d76ba1d)'
# ---------------- LONG ----------------
add('L01','Chamoli (Ronti)',HI,'Ronti',30.376542,79.732471,'2021-02-07','rock+ice',27*M,285434,Z,'yes','yes','A',None,54.7,'Shugar 2021 10.1126/science.abh4455; Zhong 2024 trace 55 km',other='Wang 2024; collapses.csv')
add('L02','Seti Khola',HI,'Seti',28.530416,84.051029,'2012-05-05','rock+ice',10*M,260000,Z,'yes','yes','A',None,40,'Fischer 2023 10.1002/esp.5539 (damage for more than 40 km); Zhong trace 48 km',other='collapses.csv; Christen')
add('L03','Upper Kameng, October 2021',HI,'Kameng',27.925814,92.666814,'2021-10-28','rock+ice',None,410000,Z,'yes','yes','B',None,28,zs+'; AGU Landslide Blog 19 Nov 2021',other='collapses.csv')
add('L04','Kolka-Karmadon 2002',CA,'Kolka',42.7397,44.4733,'2002-09-20','rock+ice',100*M,None,Am,'yes','yes','A',None,15,'Huggel 2005 10.5194/nhess-5-173-2005 (mudflow 15 km beyond the Karmadon deposit)',disp='collapses.csv: glacier detachment (ice)',other='Schneider/Christen; collapses.csv',note='start point is the glacier, not the rock wall above it')
add('L05','Shovi (Tbilisa Glacier)',CA,'Shovi',42.7495,43.7694,'2023-08-03','rock+ice',1.2*M,41000,U,'yes','yes','B',None,15.9,us+': avalanche 1.8 km, then debris flow 15.9 km',other='collapses.csv')
add('L06','Huascaran 1970',AN,'Huascaran',-9.0996,-77.624,'1970-05-31','rock+ice',7.5*M,None,Am,'yes','yes','A',None,160,'Evans 2009 10.1016/j.enggeo.2009.06.020 (debris flood to the Pacific, 180 km)',other='Schneider/Christen',note='collapses.csv has the slope but not this date; its point for 1962 is used')
add('L07','Huascaran 1962',AN,'Huascaran',-9.0996,-77.624,'1962-01-10','rock+ice',3*M,None,S,'yes','yes','C',None,100,'Evans 2009 (went on down the Rio Santa as a debris flood; distance not given); press: bodies carried to the Pacific',disp='collapses.csv: ice avalanche; Mergili 2018: 1 of 3 million m3 was rock',other='collapses.csv',note='WEAK: distance rests on press only')
add('L08','Parraguirre 1987',AN,'Parraguirre',-33.3236,-70.0027,'1987-11-29','rock+ice',17*M,None,S,'yes','yes','A',None,50,'Furst 2025 10.5194/nhess-25-3559-2025 (about 50 km)')
add('L09','Villa Santa Lucia 2017',AN,'Santa Lucia',-43.3599,-72.43125,'2017-12-16','rock',7.2*M,350000,U,'yes','yes','C',None,10,'Somos-Valenzuela 2020 10.5194/nhess-20-2319-2020 (mudflow about 10 km); Duhart 2019: 12 km in all; Chubb 2020: 14 km in all',other='collapses.csv',note='BORDERLINE: 10 km to within the error of the sources; start point of the USGS list lies about 8 km from the place given in the papers, replaced by -43.413,-72.367? see fix below')
add('L10','Mount Meager 2010',WN,'Meager',50.631077,-123.503866,'2010-08-06','rock',48.5*M,900000,Am,'yes','yes','A',None,65,'Guthrie 2012 10.5194/nhess-12-1277-2012 (12.7 km debris flow; dam failed after about 19 h, flood wave gauged at Pemberton, 65 km)',other='Schneider/Christen; USGS; collapses.csv')
add('L11','Elliot Creek 2020',WN,'Elliot',50.9782,-124.6117,'2020-11-28','rock',18.6*M,130000,U,'yes','yes','A',None,10,'Geertsema 2022 (10 km channel scoured below the lake, flood water on to the fjord) 10.1029/2021GL096716',other='collapses.csv')
add('L12','Ecstall River 2022',WN,'Ecstall',53.975,-129.326,'2022-09-01','rock+ice',10*M,260000,U,'yes','yes','B',None,17,us+': 20 km (17-21) from the source, lake flood',other='collapses.csv')
add('L13','Chehalis Lake 2007',WN,'Chehalis',49.470843,-122.016139,'2007-12-04','rock',3*M,46000,Am,'yes','yes','A',None,15,'Roberts 2013 10.1007/978-3-642-31319-6_19 (damage more than 15 km down the river below the lake)',disp='USGS: debris avalanche',other='USGS; collapses.csv')
add('L14','Mount St Helens 1980',WN,'St Helens',46.1905,-122.1896,'1980-05-18','rock',2500*M,None,U,'yes','yes','A',None,100,'Cummans 1981 10.3133/cir850b (mudflow out of the avalanche deposit hours later, down the Toutle and Cowlitz)',other='collapses.csv',note='volcanic eruption at the same time; flow length given only as far as the Cowlitz, about 100 km (guessed)')
add('L15','Cowee Creek 2016',AK,'Cowee',58.6611,-134.7677,'2016-12-30','rock',542000,18000,U,'yes','yes','B',None,13,'AGU Landslide Blog 12 Feb 2018, reporting US Forest Service: wave almost 2 m high 13 km downstream',other='collapses.csv')
add('L16','Hsiaolin 2009',TW,'Hsiaolin',23.162,120.644,'2009-08-08','rock',25*M,None,U,'yes','yes','A',None,30,'Wu 2013 10.1007/s10346-013-0394-4 (dam failed after about 2 h, flood gauged at Jiaxian and Shanlin); Tsou 2010 10.1016/j.geomorph.2010.12.013 (began as a rockslide)',disp='collapses.csv: earth',other='collapses.csv; Christen',note='distance to the Shanlin gauge about 30 km (guessed from map knowledge)')
# ---------------- WIDE ONLY / CANNOT TELL ----------------
def cant(*a,reason,wide='cannot tell',**k): add(*a,'cannot tell',wide,'',None,None,k.pop('src',''),reason=reason,**k)
cant('W01','Yigong 2000',TI,'Yigong',30.2031,94.9675,'2000-04-09','rock',91*M,670000,Z,reason='flood came when the dam failed 62 days later (wide count only)',wide='yes',src='Delaney and Evans 2015; Zhong 2024',other='USGS')
cant('W02','Baige 2018',TI,'Baige',31.0828,98.6982,'2018-10-10','rock',24.5*M,None,U,reason='dam overtopped about 2 days later, long flood (wide count only)',wide='yes',src='Gao 2021 10.1007/s11442-021-1918-9')
cant('W03','Sedongpu October 2018',TI,'Sedongpu',29.818611,94.951749,'2018-10-17','rock+ice',130*M,440000,Z,reason='river blocked about 56-60 h, then flood (wide count only)',wide='yes',src='Yang 2023 10.5194/nhess-23-3015-2023; Chen 2022',disp='collapses.csv: glacier detachment')
cant('W04',"Matai'an 2025",TW,"Matai'an",23.7263,121.2875,'2025-07-21','rock',308*M,2685000,U,reason='dam failed two months later (wide count only)',wide='yes',src=us,atype='total')
cant('W05','Hunza (Ghammessar), 19th century',KP,'Hunza',36.2,74.8,'1858-01-01','rock',None,250000,Z,reason='outburst of a landslide-dammed lake months later (wide count only)',wide='yes',src='Evans and Delaney 2011 in Zhong 2024')
cant('W06','Yazong 2018',TI,'Yazong',29.053125,96.994005,'2018-07-01','rock',None,210000,Z,reason='trace of 58 km, but river was dammed first and no source I could open says when the dam failed (wide count only)',wide='yes',src=zs)
for i,(n,la,lo,d,V,A,r) in enumerate([('Tianmo 2007/2010',29.955521,95.290302,'2007-09-04',1*M,230000,'trace ends in the river it blocked; nothing found on what went on below'),
 ('Guxiang 1953',29.97261,95.471208,'1953-09-29',11*M,1000000,'blocked the river; nothing found on the flood below'),
 ('Sedongpu 2017',29.818611,94.951749,'2017-10-22',50*M,270000,'blocked the river; nothing found on the flood below'),
 ('Sedongpu March 2021',29.818611,94.951749,'2021-03-22',50*M,830000,'blocked the river; nothing found on the flood below'),
 ('Peilong 1983',30.083017,94.935556,'1983-07-29',1*M,730000,'partly blocked the river; nothing found below'),
 ('Peilong 1984',30.084797,94.935411,'1984-07-27',None,300000,'dam breach caused floods; neither delay nor distance found'),
 ('Peilong 1985-1989, 2015',30.091611,94.933781,'1985-06-18',None,730000,'dam breach caused floods; neither delay nor distance found')]):
    cant(f'C{i+1:02d}',n,TI,n.split()[0],la,lo,d,'rock+ice',V,A,Z,reason=r,src=zs)
cant('C08','Shuraki Kapali August 2016',KP,'Shuraki Kapali',38.972455,70.853594,'2016-08-28','rock+ice',None,110000,Z,reason='debris flow of 19.4 km, but Kaab 2021 says it probably picked up the deposit of the July avalanche; no collapse of its own shown',src='Kaab 2021 10.5194/tc-15-1751-2021; Zhong 2024')
cant('C09','Butangbunasi 2009',TW,'Butangbunasi',23.2281,120.7517,'2009-08-10','rock',83.8*M,3500000,U,reason='formed a dam during a typhoon flood; what ran below cannot be separated',src=us)
cant('C10','Fluchthorn 2023',AL,'Fluchthorn',46.8908,10.2275,'2023-06-11','rock',1*M,52000,U,reason='flood below the deposit is reported, distance not found',src=us)
cant('C11','Nisqually 2011',WN,'Nisqually',46.843,-121.75,'2011-06-25','rock+ice',37000,50000,U,reason='end of run not given',src=us)
cant('C12','Kleine Gaisl 2016',AL,'Kleine Gaisl',46.6425,12.1388,'2016-08-19','rock',650000,None,U,reason='end of run not given',src=us)
cant('C13','Pedersen Lagoon 2024',AK,'Pedersen',59.9038,-149.8246,'2024-08-07','rock',4.6*M,450000,U,reason='wave crossed the lagoon; nothing found on the outlet river',src=us,atype='total')
# ---------------- SHORT, Zhong ----------------
zsh=[('Langtang 2015',HI,28.242592,85.499152,'2015-04-25','rock+ice',8*M,957440,6.8,''),('Upper Kameng 2020',HI,27.932072,92.67647,'2020-08-01','rock',None,160000,5.03,''),
('Azha 2014',TI,29.167579,96.775744,'2014-09-01','rock',None,250000,3.08,''),('Yulong 2004',TI,27.090639,100.18447,'2004-03-12','rock+ice',2*M,70000,4.86,''),
('Bomi County 2017',TI,30.272549,94.086453,'2017-05-01','rock',None,180000,7.08,''),('Amney Machen 2004',TI,34.82,99.44,'2004-01-26','rock+ice',20*M,720000,6.28,'collapses.csv: glacier detachment'),
('Gayari 2012',KP,35.222935,76.812211,'2012-04-07','rock+ice',3.8*M,70000,2.18,'collapses.csv has both ice and rock-ice'),('Bualtar 1986',KP,36.159354,74.718805,'1986-07-29','rock',20*M,120000,6.55,''),
('Bualtar 1890',KP,36.16583,74.728767,'1890-07-01','rock',None,150000,4.06,''),('Hunza Nagar 2009',KP,36.2983,74.7849,'2009-04-18','rock',None,250000,3.57,'collapses.csv: ice avalanche'),
('Siachen 2010',KP,35.4088,77.1718,'2010-09-12','rock',109*M,1690000,3.34,''),('Naltar 2021',KP,36.220482,74.085186,'2021-07-05','rock',14*M,80000,4.14,''),
('Chillinji 1991',KP,36.749109,74.091974,'1991-07-01','rock',2*M,130000,5.99,''),('North Terong 2000',KP,35.356675,77.341067,'2000-04-15','rock',7.6*M,660000,6.2,''),
('Shuraki Kapali 2017',KP,38.972455,70.853594,'2017-07-10','rock+ice',8*M,180000,10,'collapses.csv and Kaab 2021: glacier detachment'),('Degilmoni Poyon 2019',KP,38.9816051,70.6894068,'2019-08-03','rock+ice',8.6*M,90000,7.07,'collapses.csv: glacier detachment'),
('Miyar 2009',HI,33.15545,76.754722,'2009-10-01','rock',1*M,220000,3.93,''),('Dzhuku Pass 2022',KP,41.950232,77.858991,'2022-07-08','rock+ice',2*M,40000,2.33,'collapses.csv: ice avalanche')]
for i,(n,r,la,lo,d,k,V,A,L,dis) in enumerate(zsh): add(f'S{i+1:02d}',n,r,re.sub(r' \d.*','',n),la,lo,d,k,V,A,Z,'no','no','B',L,None,zs,disp=dis,other='collapses.csv')
R[-4]['evidence']='Kaab 2021 10.5194/tc-15-1751-2021: ice traces 8 km, mudflow about 2 km more'
add('S19','Usoi 1911',KP,'Usoi',38.307344,72.616046,'1911-02-18','rock',2200*M,1070000,Z,'no','no','A',5.4,None,'Schuster and Alford 2004: dam still stands, no flood since 1911 (via Zhong 2024)',other='collapses.csv',note='listed twice by Zhong (Usoi and Sarez): one event; the point that lies on Lake Sarez river is used')
add('S20','Attabad 2010',KP,'Attabad',36.3179,74.823,'2010-01-04','rock',45*M,None,U,'no','no','A',3,None,'Petley 2011 in USGS database: mudflows 1.5 and 3 km along the valley; dam held until a spillway was cut',other='collapses.csv')
# ---------------- SHORT, USGS ----------------
ush=[(7,'Mount Adams 1997',WN,'rock+ice','B'),(8,'Mount Adams 2008',WN,'rock+ice','B'),(237,'Thurwieser 2004',AL,'rock','A'),(57,'Lateral Glacier, Iliamna 2004',AK,'rock+ice','B'),(51,'South Twin 2005',AK,'rock','B'),(23,'Mount Steller 2005',AK,'rock+ice','A'),
(22,'Mount Steele July 2007',AK,'rock+ice','A'),(74,'Ahwiyah Point 2009',WN,'rock','B'),(34,'Nile Valley east 2009',WN,'rock','B'),(188,'Sheemahant 2010',WN,'rock','B'),(207,'Piz Cengalo 2011',AL,'rock','A'),
(277,'Mount Haast 2013',NZ,'rock','A'),(186,'Wrangell Mountains 2013',AK,'rock','B'),(117,'Mount Sulzer / Flat Creek 2013',AK,'rock+ice','B'),(111,'Mount Sulzer / Flat Creek 2015',AK,'rock+ice','B'),(13,'West Salt Creek 2014',WN,'rock','A'),
(50,'Iliamna 2014',AK,'rock+ice','B'),(306,'Antelao 2014',AL,'rock','B'),(98,'Redoubt 2015',AK,'rock+ice','B'),(43,'Mount Steele 2015',AK,'rock','B'),(75,'Red Glacier, Iliamna 2016',AK,'rock+ice','A'),(65,'Mount Baker 2016',WN,'rock+ice','B'),
(134,'Takhinsha 2016',AK,'rock','B'),(273,'Xinmo 2017',TI,'rock','A'),(192,'Piz Cengalo 2017',AL,'rock+ice','A'),(161,'Umbrella Glacier, Iliamna 2019',AK,'rock','B'),(147,'Joffre Peak 13 May 2019',WN,'rock','A'),(148,'Joffre Peak 16 May 2019',WN,'rock','A'),
(149,'Red Glacier, Iliamna 2019',AK,'rock+ice','A'),(150,'Taku River 2020',AK,'rock','B'),(286,'Lamplugh 2022',AK,'rock','B'),(294,'Ellsworth 2022',AK,'rock','B'),(352,'Red Glacier, Iliamna 2023',AK,'rock+ice','B'),(324,'Gwalpeten 2023',AL,'rock','B'),
(325,'Peters Dome 2023',AK,'rock+ice','A'),(349,'Blatten 2025',AL,'rock+ice','A'),(130,'Johns Hopkins 2013',AK,'rock','B'),(131,'East Crillon 2010',AK,'rock','B'),(19,'Lituya Mountain 2012',AK,'rock+ice','A'),(18,'La Perouse 2014',AK,'rock+ice','A'),(81,'Lamplugh 2016 main',AK,'rock','A'),(336,'Lamplugh 2016 second',AK,'rock','A'),(187,'Hubbard 2012',AK,'rock','B'),(127,'Lucia 2017',AK,'rock','B'),(59,'Taan 2015',AK,'rock','A'),(166,'Barry Arm (south) 2020',AK,'rock','B'),(283,'Barry Arm October 2020',AK,'rock+ice','B'),(190,'Barry Arm 2021',AK,'rock+ice','B')]
import sqlite3
db=sqlite3.connect(D+'/seis/lsseis.db');db.row_factory=sqlite3.Row
for q,n,r,k,g in ush:
    e=db.execute('select * from events where Eid=?',(q,)).fetchone()
    la,lo=(e['Crown_lat'],e['Crown_lon']) if e['Crown_lat'] else (e['Latitude'],e['Longitude'])
    if q==81: la,lo=58.731735,-136.89472
    A=e['Area_source'] or e['Area_total']; L=(e['L_high'] or e['L'] or np.nan)/1000
    chk={192:6.5,147:9,148:9,59:np.nan}.get(q,L)
    add(f'U{q:03d}',n,r,re.sub(r' (\d|May|July|October).*','',n),la,lo,str(e['StartTime'])[:10],k,e['Volume'],A,U,'no','no',g,chk,None,us+{192:'; Walter 2020: debris flows to Bondo',147:'; Friele 2020 10.1007/s10346-019-01332-2: surge faded, 3 km below the fan only a bankfull mark',148:'; Friele 2020 10.1007/s10346-019-01332-2: surge faded, 3 km below the fan only a bankfull mark',273:'; Fan 2017',349:'; Kang 2026: river dammed, drained slowly by 31 May',117:'; Loso: about 11 km from source, nothing beyond',111:'; Loso: about 11 km from source, nothing beyond'}.get(q,''),
        other='collapses.csv',atype='source' if e['Area_source'] else 'total',disp='other papers: glacier detachment (ice)' if q in(117,111) else '')
add('U307','Brienz 2023',AL,'Brienz',46.6758,9.5936,'2023-06-15','rock',2*M,None,U,'no','no','A',1,None,'Loew 2025 in USGS database: stopped just above the village',other='collapses.csv')
# ---------------- Alaskan surveys ----------------
s=shapefile.Reader(D+'/5ec349de82ce476925e8a155/StEliasRockAvalanches/StEliasRockAvalanches',encoding='utf8')
f=[x[0] for x in s.fields[1:]]
mon={m:i+1 for i,m in enumerate('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split())}
def ustr(x):
    m=re.findall(r'(\d+)/(\d+)/(\d+)',str(x)); 
    if not m: return None
    a,b,y=m[-1]; y=int(y); y=y if y>100 else (1900+y if y>50 else 2000+y); return f'{y}-{int(a):02d}-{int(b):02d}'
for r in s.records():
    r=dict(zip(f,r)); add(f"STE{r['RA']:03d}",f"St Elias survey {r['RA']}",AK,f"STE{r['RA']}",r['Lat_hs'],r['Long_hs'],ustr(r['EventDate']) or f"{r['ImageYear']}-07-01",'rock',None,r['Area']*1e6,'StElias','no','no','B',r['TravelDist']/1000,None,'Bessette-Kirton 2020 10.5066/P97JTGDH, end of deposit mapped on Landsat',atype='total',other='collapses.csv')
s=shapefile.Reader(D+'/66a26931d34ec831f2c2ce0c/RockAvalanches/RockAvalanches',encoding='latin1'); f=[x[0] for x in s.fields[1:]]
for i,r in enumerate(s.records()):
    r=dict(zip(f,r)); d=r['Date_of_Ev'] or r['Earliest_O']
    ok=r['Presence_C']!='C'
    add(f"CHU{i:03d}",f"Chugach survey {i}",AK,f"CHU{i}",r['Latitude'],r['Longitude'],str(d),'rock',None,r['Affected_A']*1e6,'Chugach','no' if ok else 'cannot tell','no' if ok else 'cannot tell','B' if ok else '',r['Length_m']/1000,None,'USGS 10.5066/P14MQPGO, end of deposit mapped on Landsat',atype='total',other='collapses.csv',reason='' if ok else 'survey itself is unsure that it happened')
ws=openpyxl.load_workbook(D+'/57c9ad65e4b0f2f0cec1923b/GlacierBayRockAvalanches.xlsx',data_only=True).active
rows=list(ws.iter_rows(values_only=True)); h=rows[0]
def dms(t):
    q=re.findall(r'''(\d+)°\s*(\d+)'\s*([\d.]+)"?\s*([NW])''',t); v=[(int(a)+int(b)/60+float(c)/3600)*(-1 if z=='W' else 1) for a,b,c,z in q]; return v
gb_ids=[]
for r in rows[1:]:
    if r[0] is None: continue
    la,lo=dms(str(r[21])); add(f"GLB{int(r[20]):03d}",f"Glacier Bay survey {r[20]}",AK,f"GLB{r[20]}",la,lo,ustr(r[3]) or f'{r[1]}-07-01','rock',None,float(r[6])*1e6,'GlacierBay','no','no','B',float(r[14])/1000,None,'Bessette-Kirton and Coe 2016, ScienceBase 57c9ad65e4b0f2f0cec1923b, end of deposit mapped on Landsat',atype='total',other='collapses.csv')
T=pd.DataFrame(R)
# fix: Villa Santa Lucia source point
i=T.index[T.case_id=='L09'][0]; T.loc[i,'note']='BORDERLINE: 10 km to within the error of the sources'
# duplicates: USGS-seismic Alaskan events that a survey also has (same year, within 4 km)
def km(a,b,c,d): return np.hypot((a-c)*111.2,(b-d)*111.2*np.cos(np.radians(a)))
T['year']=T.date.str[:4].astype(int); T['month']=T.date.str[5:7].astype(int)
sv=T[T.list.isin(['StElias','Chugach','GlacierBay'])]
for i,r in T[(T.list==U)&(T.region==AK)].iterrows():
    d=km(r.lat,r.lon,sv.lat,sv.lon); m=sv[(d<4)&(abs(sv.year-r.year)<=0)&(sv.area_m2>r.area_m2*0.3 if r.area_m2 else True)]
    if len(m): 
        T.loc[i,['outcome','outcome_wide','reason_left_out']]=['duplicate','duplicate','same event as '+m.case_id.iloc[0]]
dup=T.reason_left_out.str.startswith('same event')
print('duplicates',T[dup][['case_id','name','reason_left_out']].to_string(index=False))
# size
sz=(T.volume_m3.fillna(0)>=5e5)|(T.area_m2.fillna(0)>=1e5)
for i in T.index[~sz&T.outcome.isin(['yes','no'])]: T.loc[i,['outcome','outcome_wide','reason_left_out']]=['too small']*2+['below 0.5 million m3 and 0.1 km2']
T.to_csv(O+'/cases_frozen.csv',index=False)
print(pd.crosstab(T.list,T.outcome,margins=True)); print(pd.crosstab(T.region,T.outcome)); print('wide',T.outcome_wide.value_counts().to_dict())
print('month from mid of window in surveys; year range',T.year.min(),T.year.max())
