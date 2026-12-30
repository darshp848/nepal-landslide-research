"""Step 2: the new cases, their outcomes, and every candidate left out. No height data is used here.
usage: 11_cases.py downloads_dir first_run_cases.csv outdir"""
import sys, json, re, pandas as pd, openpyxl
DL, FIRST, OUT = sys.argv[1:4]
CAL='Canadian Landslide Database v15 10.5281/zenodo.24750942'; DFD='landslide-dam database 10.5281/zenodo.25033689'
G06='Geertsema 2006 10.1016/j.enggeo.2005.06.028 (table)'; M20='Mitchell 2020 10.3389/feart.2020.543937 (Table 2)'; A11='Allen 2011 10.1007/s10346-010-0222-z (Table 3)'
F12='Fischer 2012 10.5194/nhess-12-241-2012 (Table 1)'; C91='Costa & Schuster 1991 10.3133/ofr91239'
WHY={'dams':'list of landslides that dammed a river; taken because the river was reached, whatever happened below; here only dams that the list says never failed',
 'geert':'list of large rock slides in northern British Columbia, taken for size, not for run','mitch':'list of rock avalanches that met loose valley fill, taken because of mapped lobes (may favour mobile ones)',
 'allen':'list of rock avalanches of the central Southern Alps seen in the last 100 years, taken for size','fisch':'list of rock falls and rock avalanches above 2000 m in the Alps, taken for height and size','single':'single event, found by name; famous for its damage or its study'}
C=[]
def a(id,name,region,place,lat,lon,pg,pt,date,kind,vol,vs,lst,out,wide,gr,chk,ran,start,ev,asp=None,border='',area=None,note=''):
    C.append(dict(case_id=id,name=name,region=region,place=place,lat=lat,lon=lon,point_grade=pg,point_from=pt,date=date,kind=kind,volume_m3=None if vol is None else vol*1e6,volume_is=vs,area_m2=area,area_is='total' if area else '',list=lst,why_listed=WHY[lst],outcome=out,outcome_wide=wide,grade=gr,checked_to_km=chk,flow_ran_km=ran,start=start,evidence=ev,aspect=asp,borderline=border,note=note))
Y,N='yes','no'
# --- long
a('NL1','Steinsholt (Innstihaus) 1967','Iceland','Steinsholt',63.66139,-19.57032,'c','middle of Innstihaus, Icelandic place-name map (gis.lmi.is), whose note names the 1967 fall; north face','1967-01-15','rock',15,'R','single',Y,Y,'A',35,35,'lake wave','Kjartansson 1967 (Jokull 17); 10.33799/jokull1983.33.119 (wave still 2000 m3/s at the Markarfljot bridge); 10.5194/egusphere-egu23-14220',0)
a('NL2','Vajont 1963','Alps','Vajont',46.24083,12.33750,'c','summit of Monte Toc, GeoNames; slide on its north slope','1963-10-09','rock',270,'R','single',Y,Y,'A',20,20,'lake wave','Orzes, thesis Univ. Padova (flood 4000-5600 m3/s at Ponte nelle Alpi; peak at Belluno about midnight)',0,note='flow length read from the towns named: guessed about 20 km')
a('NL3','Salkantay 2020','Andes','Salkantay',-13.33287,-72.54617,'c','summit of Nevado Salkantay, GeoNames; source on its south-west slope','2020-02-23','rock+ice',1.5,'R (1-2)','single',Y,Y,'A',38,38,'lake wave','10.5194/egusphere-egu21-13584; INGEMMET A7063 (about 38 km); 10.1007/s10346-021-01670-0 (not read in full)',225)
a('NL4','Casita 1998','Central America','Casita',12.68921,-86.95761,'c','Volcan Casita, GeoNames; scar on the upper south slope near the summit','1998-10-30','rock',1.6,'R','single',Y,Y,'A',20,20,'direct','USGS OFR 01-468 (debris flow about 10 km from source, floods 10 km more); 10.1002/esp.1127 (abstract)',180)
a('NL5','Pida Lake 2024','Himalaya','Pida',27.9292,88.0660,'c','south end of the lake on the map of the paper; its longitude labels are 15 minutes too low, put right with 4 named places in GeoNames','2024-12-16','rock',2.86,'R','single',Y,Y,'A',140,140,'lake wave','10.5194/tc-20-7741-2026',290)
# --- short: British Columbia, Yukon, Alberta
W='W Canada-W USA'; P='headscarp, '+CAL
a('NS01','Zymoetz 2002',W,'Zymoetz',54.44900,-128.30170,'a',P,'2002-06-08','rock',1.6,'R','geert',N,N,'A',4.3,None,'',G06+'; '+M20+' (1.2 + 2.8 km); dam overtopped at once')
a('NS02','Harold Price 2002',W,'Harold Price',55.0789,-126.959,'a',P,'2002-06-23','rock',1.6,'R','geert',N,N,'A',7.5,None,'',G06+' (4 km, then 3.5 km of thin flow); '+M20)
a('NS03','Howson II 1999',W,'Howson',54.5267,-127.788,'a',P,'1999-09-11','rock',1.5,'R','geert',N,N,'A',2.7,None,'',G06+' (lakes behind it persist)')
a('NS04','Pink Mountain 2002',W,'Pink Mountain',57.04354,-122.8821,'a',P,'2002-07-01','rock',1.0,'R','geert',N,N,'A',2.0,None,'',G06+'; '+M20)
a('NS05','Mount Munday 1997',W,'Munday',51.32099,-125.2208,'a',P,'1997-07-01','rock',3.2,'R','single',N,N,'A',4.7,None,'','10.1007/s10346-013-0456-7 (on a glacier; abstract and database only)')
a('NS06','Little Salmon Lake 2008','Alaska-Yukon','Little Salmon',62.155,-134.6493,'a',P,'2008-08-01','rock',2.0,'R','mitch',N,N,'B',2.0,None,'',M20+' (1.6 + 0.4 km)')
a('NS07','Hope 1965',W,'Hope',49.30811,-121.2363,'a',P,'1965-01-09','rock',47.5,'R','mitch',N,N,'A',4.2,None,'',M20+' (2.6 + 1.6 km)')
a('NS08','Frank 1903',W,'Frank',49.58068,-114.4129,'a',P,'1903-04-29','rock',33.5,'R (30-37)','mitch',N,N,'A',3.5,None,'',M20+' (3.1 + 0.4 km); '+C91+' (river cut through after 1.5 days)')
a('NS09','McAuley Creek 2002',W,'McAuley',50.11759,-118.9184,'a',P,'2002-06-01','rock',7.4,'R','mitch',N,N,'B',1.9,None,'',M20+' (1.6 + 0.3 km)')
a('NS10','Pandemonium Creek 1959',W,'Pandemonium',51.9897,-125.7988,'a',P,'1959-07-01','rock',5.0,'R','single',N,N,'A',9.0,None,'','10.1139/t89-056 (9.0 km; stopped on a fan and in Knot Lakes)')
a('NS11','Rubble Creek 1855-56',W,'Rubble Creek',49.94441,-123.0825,'a',P,'1856-01-01','rock',25,'R','single',N,N,'A',4.6,None,'','10.1139/e78-112 (as much as 4.6 km)')
c=lambda d,m:round(d+m/60,4)
Q='rounded to 1 minute, '+G06
a('NS12','Mosque Mountain 1990s',W,'Mosque',c(56,27),-c(127,21),'c',Q,'1995-01-01','rock',5,'R','geert',N,N,'A',1.4,None,'',G06+'; '+M20)
a('NS13','Turnoff Creek 1992',W,'Turnoff',c(57,1),-c(123,17),'c',Q,'1992-01-01','rock',4,'R','geert',N,N,'A',2.0,None,'',G06+' (lake persists)')
a('NS14','North Creek 1986',W,'North Creek',c(58,57),-c(130,15),'c',Q,'1986-01-01','rock',1.5,'R (1-2)','geert',N,N,'A',2.8,None,'',G06)
a('NS15','Kshwan Glacier 1992-93',W,'Kshwan',c(55,47),-c(129,42),'c',Q,'1992-12-31','rock',3.2,'R','geert',N,N,'A',2.3,None,'',G06+' (on a glacier)')
a('NS16','Tetsa 1988',W,'Tetsa',c(58,41),-c(124,18),'c',Q,'1988-01-01','rock',2,'R','geert',N,N,'A',2.0,None,'',G06)
a('NS17','Chisca 1990s',W,'Chisca',c(58,31),-c(123,57),'c',Q,'1995-01-01','rock',1,'R','geert',N,N,'A',1.5,None,'',G06)
a('NS18','Verney 2003',W,'Verney',c(53,30),-c(128,52),'c',Q,'2003-01-01','rock',.6,'R','geert',N,N,'A',.63,None,'',G06)
a('NS19','Madison Canyon 1959',W,'Madison',44.82889,-111.4275,'b',DFD,'1959-08-17','rock',20,'R','mitch',N,N,'A',1.6,None,'',M20+'; '+C91+' (dam did not fail)')
a('NS20','Little Tahoma 1963',W,'Little Tahoma',46.84955,-121.71232,'c','summit, GeoNames; fell from its north face','1963-12-14','rock',10.7,'R (14 million cubic yards)','single',N,N,'A',6.9,None,'','10.3133/b1221a (4.3 miles, came to rest above the campground)',0)
# --- Alps
s='detachment zone, '+F12
a('NS21','Brenva 1920','Alps','Brenva',45.82733,6.88136,'a',s,'1920-11-14','rock+ice',1.0,'R (class over 1 million)','fisch',N,N,'B',5,None,'','Recent Brenva rock avalanches, 2001 (abstract: over 5 km, on the glacier and at its foot)',note='end stated as "exceeding 5 km" only')
a('NS22','Brenva 1997','Alps','Brenva',45.83554,6.88462,'a',s,'1997-01-18','rock+ice',1.0,'R (class over 1 million)','fisch',N,N,'B',5,None,'','as Brenva 1920',note='end stated as "exceeding 5 km" only')
a('NS23','Val Pola 1987','Alps','Val Pola',46.37711,10.33272,'a',s,'1987-07-28','rock',35,'R','fisch',N,N,'A',3.0,None,'',M20+' (3.0 km); '+C91+' (dam did not fail; drained by pumps and tunnels)')
a('NS24','Goldau 1806','Alps','Goldau',47.08176,8.56315,'c','Gnipen on the Rossberg, GeoNames; slid south','1806-09-02','rock',38,'R','mitch',N,N,'A',6.6,None,'',M20+' (4.9 + 1.7 km)',180)
# --- New Zealand
z='summit, GeoNames; face from '+A11; NZ='New Zealand'
a('NS25','Mount Cook 1991',NZ,'Mount Cook',-43.59513,170.14216,'c',z,'1991-12-14','rock+ice',11.8,'R','allen',N,N,'A',7.5,None,'','10.1130/reg15-p35 (7.5 km)',90)
a('NS26','Mount Fletcher 1992',NZ,'Mount Fletcher',-43.45,170.5,'c',z,'1992-05-02','rock+ice',None,'','allen',N,N,'B',4,None,'',A11+' (mapped area 2.2 km2); 10.1130/reg15-p35',112,area=2.22e6)
a('NS27','La Perouse 1994-95',NZ,'La Perouse',-43.6,170.11667,'c',z,'1995-01-01','rock',None,'','allen',N,N,'B',None,None,'',A11+' (mapped area 0.37 km2)',315,area=.37e6)
a('NS28','Mount Thomson 1996',NZ,'Mount Thomson',-43.7,170.0,'c',z,'1996-02-22','rock',None,'','allen',N,N,'B',None,None,'',A11+' (mapped area 0.30 km2)',90,area=.30e6)
a('NS29','Mount Thomson 2002-04',NZ,'Mount Thomson',-43.7,170.0,'c',z,'2003-06-30','rock',None,'','allen',N,N,'B',None,None,'',A11+' (mapped area 0.17 km2)',90,area=.17e6)
# --- Andes
a('NS30','Lake Rasac 2023','Andes','Rasac',-10.2655,-76.9275,'a','release zone drawn in Fig. 4 of the paper, set off from the stated lake point','2023-02-12','rock+ice',1.3,'R (1.1-1.5)','single',N,N,'A',3.5,None,'lake wave','10.5194/nhess-25-1207-2025 (stopped in Lake Gochacotan, 3.5 km from the ridge)',247)
# --- Japan
d='dam point, '+DFD; J='Japan'
a('NS31','Ontake 1984',J,'Ontake',35.79843,137.48382,'b',d,'1984-09-14','rock',34,'R','single',N,N,'B',13,None,'','USGS OFR 2015-1142 (12-13 km in all, about 4 km beyond the main deposit); dam did not fail, '+DFD,border='yes')
a('NS32','Garagara 1891',J,'Garagara',36.71,137.79,'b',d,'1891-06-16','rock',3.2,'R','dams',N,N,'B',None,None,'',C91+' (rock slide/avalanche; dam did not fail)')
a('NS33','Oya 1707',J,'Oya',35.27751,138.33227,'b',d,'1707-10-28','rock',4,'R','dams',N,N,'B',None,None,'',DFD+' (sandstone and slate; dam did not fail)')
a('NS34','Shiratani 1965',J,'Shiratani',35.70959,136.51917,'b',d,'1965-09-13','rock',1.4,'R','dams',N,N,'B',None,None,'',C91+' (block glide; dam did not fail)')
a('NS35','Yubama 2008',J,'Yubama',38.90442,140.74461,'b',d,'2008-06-14','rock',2.2,'R','dams',N,N,'B',None,None,'',DFD+' (volcanic rocks; dam did not fail)')
# --- China, Taiwan
a('NS36','Laoyingyan 2008','SE Tibet-Hengduan','Laoyingyan',31.62778,104.15,'b',d,'2008-05-12','rock',4.7,'R','dams',N,N,'B',None,None,'',DFD+' (dam still there after 20 years)',note='rock taken from the name of the list, not stated in the row')
a('NS37','Tangjiawan 2008','SE Tibet-Hengduan','Tangjiawan',31.90417,104.56917,'b',d,'2008-05-12','rock',4.0,'R','dams',N,N,'B',None,None,'',DFD+' (dam still there after 10-20 years)',note='rock taken from the name of the list, not stated in the row')
a('NS38','Tsaoling 1999','Taiwan','Tsaoling',23.57639,120.67194,'b',d,'1999-09-21','rock',125,'R','single',N,N,'A',2.5,None,'','10.1016/j.enggeo.2014.08.008 (2.5 km); lake filled up by 2004, 10.5194/egusphere-egu21-5799')
# --- islands
I='Philippines-Indonesia-New Guinea'
a('NS39','Guinsaugon 2006',I,'Guinsaugon',10.33670,125.09747,'b','middle of the landslide area, OpenStreetMap','2006-02-17','rock',15,'R','single',N,N,'A',3.8,None,'','10.5194/nhess-7-89-2007 (3.8 km)')
a('NS40','Bawakaraeng 2004',I,'Bawakaraeng',-5.3173,119.944,'c','summit, GeoNames; caldera wall falling to the Jeneberang river','2004-03-26','rock',232,'R','single',N,N,'B',7,None,'','Sediment related-disaster ... Mt. Bawakaraeng caldera, 2004 (abstract: 7 km down the Jeneberang)',270)
a('NS41','Bairaman north-east headwaters 1985',I,'Bairaman NE',-5.58056,151.21389,'b',d,'1985-05-11','rock',25,'R (150 in Costa & Schuster)','dams',N,N,'B',None,None,'',C91+' (rock slide/avalanche; dam did not fail)')
C=pd.DataFrame(C)  # checked_to_km empty = the source gives a dam or a mapped area as the end, not a length
assert C.case_id.is_unique
F=pd.read_csv(FIRST); F=F[F.outcome.isin([Y,N])]
import numpy as np
for r in C.itertuples():
    k=np.hypot((F.lat-r.lat)*111.2,(F.lon-r.lon)*111.2*np.cos(np.radians(r.lat)))
    if k.min()<12: print('near first-run case:',r.name,'|',F.loc[k.idxmin(),'name'],round(k.min(),1),'km')
C.to_csv(OUT+'/cases_frozen.csv',index=False)
C[['case_id','aspect']].dropna().to_csv(OUT+'/aspect.csv',index=False)

# ---------- left out, with a reason each
L=[]
def lo(n,region,date,src,why): L.append(dict(name=n,region=region,date=str(date),source=src,reason=why))
S='single'; NP='no published source point good to 1 arc minute'; NE_='no statement seen of where it stopped'
for t in [
('Balikabok 2026 (would be long)','Philippines','2026-08-30','10.5281/zenodo.22803826',NP+': two gazetteers put the summit 5 km apart'),
('Huascaran 1962 (would be long)','Andes','1962-01-10','10.1016/j.enggeo.2009.06.020','start point, width and size were already measured in the first run, so not unseen; distance rests on press'),
('Kolka 1902','Caucasus','1902-07','10.5194/nhess-5-173-2005','same start as the first-run case Kolka 2002, width already seen; ice rather than rock'),
('Barun / Langmale 2017','Himalaya','2017-04-20','literature search','no published volume of the rock fall'),
('Baisari, Kali Gandaki 2015','Himalaya','2015-05-24','literature search','about 0.3 million m3: too small; broke after 15 h'),
('El Altar 2000','Andes','2000-10','literature search','0.36 million m3: too small'),
('Lake 513 / Hualcan 2010','Andes','2010-04-11','literature search','under 0.5 million m3'),
('Dharbang 1988','Himalaya','1988','10.5281/zenodo.25033689','dam broke within hours; no distance of the flood seen: cannot tell'),
('Sunkoshi 1984','Himalaya','1984-08-16','10.5281/zenodo.25033689','no point, no distance'),
('Labubesi, Budhi Gandaki 1968','Himalaya','1968-08','literature search','dam held over a day; no distance seen'),
('Totsugawa dams 1889 (Shiono, Ui, Hayashi, Kubotani, others)','Japan','1889-08-20','Tabata 2001 table','broke within hours to days; no flood distance for a single dam: cannot tell'),
('Ohata, Nishi River 1889','Japan','1889-08-20','10.3133/ofr91239','dam still stands, but the only point in hand belongs to another dam of the same village'),
('Makio, Aizu River 1889','Japan','1889-08-20','10.5281/zenodo.25033689','dams broke within hours; no distance seen: cannot tell'),
('Nonoo 2005','Japan','2005-09-06','10.5281/zenodo.25033689','dam broke after 0.2 day; no distance seen: cannot tell'),
('Papandayan 2002','Indonesia','2002-11','literature search','no volume or distance seen'),
('Aobamba 1998','Andes','1998-02-27','literature search','loose glacial ground, not shown to be a rock collapse'),
('Sacsara / Santa Teresa 1998','Andes','1998-01-13','literature search','loose glacial ground, not shown to be a rock collapse'),
('Jinwuco 2020','SE Tibet','2020-06-25','literature search','moraine slope, not rock'),
('South Lhonak 2023','Himalaya','2023-10-03','literature search','frozen moraine, not rock'),
('Suku River 2018','Papua New Guinea','2018-02','literature search','dam held about 3 days; distance not seen'),
('Santa Cruz, Argentina 2005','Andes','2005-01','literature search','size and source not seen'),
('Bairaman main dam 1985','Papua New Guinea','1985-05-11','10.1144/gsl.qjeg.1989.022.04.02','rock, 39 km debris flow, but the dam held 16 months: wide count only; no source point'),
('Hattian Bala 2005','Himalaya','2005-10-08','10.1007/s10346-011-0280-x','dam broke years later; no source point in hand'),
('Mount Adams (NZ) 1999','New Zealand','1999-10-06','10.1007/s10346-010-0222-z','dam broke after 6 days; distance not seen'),
('Mayunmarca 1974','Andes','1974-04-25','10.3133/ofr91239','dam broke after 42 days: wide count only; source point not in hand'),
('La Josefina 1993','Andes','1993-03-29','10.5281/zenodo.25033689','dam broke after 33 days: wide count only; only a dam point'),
('Tsatichhu 2003','Himalaya','2003-09-10','10.1007/s10346-005-0032-x','rock, flood over 35 km, but the dam held 10 months: wide count only; no point'),
('Kaiapit 1988','Papua New Guinea','1988-09','literature search','dams broke within months; distance not seen'),
('Devastation Creek 1931','W Canada','1931-10','10.5194/nhess-12-1277-2012','debris flow of 3 million m3; distance not seen'),
('Devastation Creek 1947','W Canada','1947','10.5194/nhess-12-1277-2012',NE_),
('Devastation Glacier 1975','W Canada','1975-07-22','10.5194/nhess-12-1277-2012',NE_+' in a source I could open'),
('Capricorn Creek 1998','W Canada','1998-07-29','10.1139/e00-042','debris flow that dammed Meager Creek; what became of the dam not seen'),
('Mombacho 1570','Central America','1570','USGS OFR 01-455','no volume'),
('Donghekou 2008','SE Tibet-Hengduan','2008-05-12','10.5194/nhess-14-1195-2014','stopped after 2.45 km, but its dam broke after 10 days; distance of that flood not seen: cannot tell'),
('Jiufengershan 1999','Taiwan','1999-09-21','10.1016/j.geomorph.2005.02.004','dammed two streams; what became of them not seen'),
('Jiweishan 2009','China','2009-06-05','10.5194/nhess-13-2851-2013','stopped after 2.2 km, but '+NP),
('Guanling 2010','China','2010-06-28','10.3389/feart.2020.543937','stopped after 1.5 km, but '+NP),
('Nayong 2017','China','2017-08-28','10.3389/feart.2020.543937','stopped after 0.8 km, but '+NP),
('Touzhaigou 1991','China','1991-09-23','10.5281/zenodo.25033689',NE_),
('Khait 1949','Tajikistan','1949-07-10','10.1016/j.enggeo.2009.08.007','point of the buried town only, not of the source'),
('Devdorak 2014','Caucasus','2014-05-17','10.15201/hungeobull.68.1.2','ended 10.2 km out at the Terek, but only the glacier has a point, not the source'),
('Laguna Safuna Alta 2002','Andes','2002-04-22','10.1002/esp.1198','only the lake has a point, not the source'),
('Yate 1965','Andes','1965-02-19','literature search','no source seen that gives the run'),
('Grijalva 2007','Mexico','2007-11-04','10.18268/bsgm2011v63n1a2','channel dug through the dam; '+NP),
('Aratozawa 2008','Japan','2008-06-14','10.1007/s10346-010-0226-8',NP),
('Kii slides 2011 (Akatani, Nagatono, Shimizu, Kitamata)','Japan','2011-09-04','10.5194/esurf-7-439-2019',NP+' in the text'),
('Nishiyoshino 1982','Japan','1982-08-04','10.3133/ofr91239',NP),
('Mahavel 1965','Reunion','1965-05-06','10.1029/2022jf006944',NP),
('Wayanad 2024','India','2024-07-30','literature search','mostly soil; bodies were carried far down the Chaliyar: cannot tell'),
('Bureya 2018','Russia','2018-12-11','10.21046/2070-7401-2019-16-2-273-277','fell straight into a reservoir; '+NP),
('Askja 2014','Iceland','2014-07-21','10.1038/s41467-022-28296-7','ended in a lake without an outlet; '+NP),
('Morsarjokull 2007','Iceland','2007-03-20','literature search','point of the glacier only'),
('Hitardalur 2018','Iceland','2018-07-07','10.3390/app10175848',NP+' for the source'),
('Etache 2020','Alps','2020-06-18','10.1002/esp.5881','under 0.5 million m3 or size not seen'),
('Crammont 2008','Alps','2008-12-24','10.1007/978-3-642-31337-0_52','stopped after 3 km; size not seen'),
('Elm 1881','Alps','1881-09-11','literature search',NP),
('Derborence 1749','Alps','1749-07-23','10.3133/ofr91239','lake still exists; only the lake has a point'),
('Antrona 1642','Alps','1642-07-27','10.3133/ofr91239','dam did not fail; only the lake has a point'),
('Slide Lake, Otatso Creek 1910','W USA','1910','10.3133/ofr91239','lakes still exist; only the lake has a point'),
('Tsar Mountain 2001','W Canada','2001','10.1002/esp.2037','stopped after 2.2 km; two gazetteers put the mountain 7 km apart'),
('Tahoma Glacier 1910-27','W USA','1919','USGS SIR 2007-5276',NP),
('Avalanche Gorge, Mount Baker 1890-91','W USA','1891','10.3133/pp1630',NP),
('Carbon Glacier 1916','W USA','1916','10.3133/pp1630','end given only as more than 6 km: cannot tell'),
('Matakitaki 1929','New Zealand','1929-06-17','10.3389/feart.2020.543937',NP),
('Falling Mountain 1929','New Zealand','1929-03-09','literature search',NE_+' in a source I could open'),
('Mount Spurr 2019','Alaska','2019-07-15','10.5281/zenodo.19477908',NE_),
('Iliamna 1994, 2003','Alaska','2003-07-25','10.5281/zenodo.19477908','mostly ice, or not known whether rock failed'),
('North Nahanni 1985','W Canada','1985-10-05','10.1016/j.enggeo.2018.10.015',NE_+' (paper not open)'),
('Todagin Creek 2006','W Canada','2006-10-03','10.1007/s10346-011-0273-9',NE_+' (paper not open)'),
('Mount Cayley 1984','W Canada','1984-06','10.1139/t92-069',NP),
('Sutherland 2005','W Canada','2005','10.3389/feart.2020.543937',NP),
('Nomash 1999','W Canada','1999-04-26','10.3389/feart.2020.543937','rock source about 0.3 million m3: too small'),
('Frobisher I and II, Tweedsmuir, Jarvis, Towagh','W Canada','various','10.1016/j.enggeo.2005.06.028','run length missing in the copy of the table I could read'),
('Mitchell list: prehistoric cases (Cheam, Flims, Round Top)','various','prehistoric','10.3389/feart.2020.543937','not in the historical record'),
('Mitchell list: Eagle Pass, Preonzo, Su Village','various','various','10.3389/feart.2020.543937','under 0.5 million m3'),
('Mitchell list: Meager 2010, Joffre 2019 (2), Xinmo, Bondo, Santa Lucia, Baige (2), West Salt Creek','various','various','10.3389/feart.2020.543937','already in the first run'),
('Kharismalatri list (188 landslides)','various','various','supplement of the paper','list not seen: publisher answered 503 twice'),
('Alpine rock slope failures, a century (Zurich)','Alps','various','10.5167/uzh-435616','list not seen: server closed the connection'),
('Langtang Lirung 2026; Chamar 2026','Himalaya','2026','TASK.md','kept out of the count by the task; reported last')]: lo(*t)
# rows of the lists
D=[dict(zip(json.load(open(DL+'/dfd.json'))[0],r)) for r in json.load(open(DL+'/dfd.json'))[1:]]
used={'78','103','986','1109','849','1010','678','869','101','332','313','128'}
f=lambda x:float(x) if re.fullmatch(r'-?\d+(\.\d+)?',str(x)) else None
for r in D:
    v=f(r['Landslide dam volume (million m3)']); y=re.search(r'(1[5-9]\d\d|20\d\d)',str(r['Date of formation']))
    if r['No'] in used or not v or v<.5 or not y: continue
    lat=f(r['Latitude']); lon_=str(r['Longevity (day)']); st=str(r['Stability'])
    if lat is None: w='no point in the list'
    elif st=='Stable' or 'NF' in str(r['Failure mechanism']): w='dam did not fail, but the row does not show a rock collapse (volcanic mudflow, or in the first run already)'
    elif lon_ in('-','None'): w='dam failed or was cut; when and how far the flood ran is not given: cannot tell'
    else: w=f'dam failed or was cut after "{lon_}" (days unless said); flood distance not given: cannot tell'
    lo('dam row '+r['No']+': '+str(r['Landslide Dam Name']),r['Coun.'],r['Date of formation'],'10.5281/zenodo.25033689',w)
for r in json.load(open(DL+'/costa91.json')):
    if re.search(r'rock',r['typ'],re.I) and re.search(r'1[5-9]\d\d',r['date']):
        nf='not fail' in r['fail']; lo('Costa & Schuster: '+r['river'],r['country'],r['date'],'10.3133/ofr91239','list gives no point; '+('dam did not fail' if nf else 'time to failure "'+r['fail'][:20]+'"; flood distance not given')+' (used only where another list gives the point)')
for l in open(DL+'/fischer2012.txt'):
    m=re.match(r'\s+(\d+)\s{2,}(\S.*?)\s{2,}(.*?)\s{2,}\d{3} \d{3}\s+\d{2,3} \d{3}\s+(.*?)\s{2,}',l)
    if m and m[2] not in('Brenva I','Brenva II','Val Pola'): lo('Fischer list '+m[1]+': '+m[2],'Alps',m[3],'10.5194/nhess-12-241-2012',NE_+' for this row' if '> 106' in m[4] else 'under 1 million m3 by class, size not given')
for n,w in [('Mt Isobel I and II','arc-minute point in the gazetteer could be one of two mountains of that name'),('Mt Vancouver 1974-75','no area or reach'),('Murchison Glacier 1975','no named source point'),('Beelzebub Glacier 1980-84','no named source point'),('Vampire Peak 2003 and 2008','not in the gazetteer'),('Mt Beatrice 2004','not in the gazetteer'),('Anzac Peaks 2007-08','no area'),('Douglas Peak 2008, Mt Spencer 2008','too small'),('Mt Haast 2013','in the first run already')]: lo('Allen list: '+n,'New Zealand','','10.1007/s10346-010-0222-z',w)
for r in __import__('csv').DictReader(open(DL+'/cald.csv',encoding='utf-8-sig')):
    if r['Type'] in('Rock avalanche','Rock slide undifferentiated','Rock translational slide') and re.search(r'(18|19|20)\d\d',r['Timing'] or '') and not any(abs(float(r['Latitude'])-q.lat)<.03 and abs(float(r['Longitude'])-q.lon)<.05 for q in C.itertuples()):
        lo('Canadian database '+r['LS_ID']+': '+r['Name'],'W Canada',r['Timing'],'10.5281/zenodo.24750942','database gives no run length, and mostly no size')
L=pd.DataFrame(L).drop_duplicates(); L.to_csv(OUT+'/left_out.csv',index=False)
print(len(C),'cases'); print(C.groupby(['outcome','region']).size()); print(C.groupby(['outcome','point_grade']).size()); print(len(L),'left out'); print(L.reason.str.slice(0,60).value_counts().head(12))
