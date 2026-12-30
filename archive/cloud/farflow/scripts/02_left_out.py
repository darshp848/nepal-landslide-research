"""Every row of collapses.csv and every named case of the open lists: used as which case, or why not."""
import pandas as pd, numpy as np, sys
P,O=sys.argv[1:3]
T=pd.read_csv(O+'/cases_frozen.csv'); c=pd.read_csv(P+'/collapses.csv',dtype=str)
c['v']=pd.to_numeric(c.volume_m3,errors='coerce'); c['a']=pd.to_numeric(c.area_m2,errors='coerce')
c['la']=c.lat.astype(float); c['lo']=c.lon.astype(float); c['y']=pd.to_numeric(c.date_earliest.str[:4],errors='coerce')
sea={'usgs-348','usgs-4','usgs-322','usgs-350','usgs-152','usgs-285','usgs-338','usgs-272'}
mine={'usgs-20','usgs-21','usgs-153'}
out=[]
for i,r in c.iterrows():
    d=np.hypot((T.lat-r.la)*111.2,(T.lon-r.lo)*111.2*np.cos(np.radians(r.la)))
    m=T[(d<3.5)&(abs(T.year-r.y)<=1)]; use=''
    if 'project-event' in r.sources or r.id=='comcat-us7000tc90': why='2026 Nepal event: kept out, reported last'
    elif r.what!='collapse': why='not a collapse (false warning)'
    elif len(m): use=m.assign(d=d[m.index]).sort_values('d').case_id.iloc[0]; why='in the case table'
    elif r.kind=='ice': why='ice, not rock'
    elif r.kind in('earth','-'): why='soil, moraine or not a slope failure'
    elif r.id in sea: why='falls into the sea or a crater lake: no river'
    elif r.id in mine: why='open-pit mine wall, not a natural slope'
    elif np.isnan(r.v) and np.isnan(r.a): why='size not known'
    elif not((r.v>=5e5)or(r.a>=1e5)): why='below 0.5 million m3 and 0.1 km2'
    elif r.kind=='?': why='kind of material not known'
    else: why='nothing found on where the run ended'
    man={'hma-46':('S19','in the case table'),'gf-as-33':('S07','in the case table'),'usgs-81':('GLB020','in the case table'),'glacierbay-9':('GLB018','in the case table'),'usgs-347':('','moraine, not rock'),'usgs-312':('','failed in an old landslide deposit, not rock'),'usgs-340':('','terrace sediments, not rock (guessed)')}
    if r.id in man: use,why=man[r.id]
    out.append((r.id,r['name'],r.country,r.date_earliest,r.kind,r.volume_m3,r.area_m2,use,why))
L=pd.DataFrame(out,columns='id name country date kind volume_m3 area_m2 used_as reason'.split()); L.insert(0,'list','collapses.csv')
am='Zymoetz 2002;Crammont 2008;Six des Eaux Froides 1946;Nomash River 1999;Sherman Glacier 1964;Thurwieser 2004=U237;McAuley Creek 2002;Val Pola 1987;Avalanche Lake;Goldau 1806;Mystery Creek;Turnoff Creek 1992;Madison Canyon 1959;Chisca;Hope 1965;West Salt Creek 2014=U013;Frank 1903;Guinsaugon 2006;Bingham Canyon 2013 (two);Sentinel;Daubensee;Rinderhorn;Rautispitz;Platten;Chehalis 2007=L13;Martin River (seven, 1964);Steller, Bering (1964);Becca di Luseney 1952;Eperon de la Brenva 1997;Black Rapids east and west 2002;Iliamna Red Glacier;Mount Munday 1997;Huascaran 1970=L06;Kolka 2002=L04;Mount Meager 2010=L10;Mount Steele 2007=U022'
pre={'Avalanche Lake','Mystery Creek','Chisca','Sentinel','Daubensee','Rinderhorn','Rautispitz','Platten'}
rows=[]
for x in am.split(';'):
    n,_,u=x.partition('='); rows.append(('AaronMcDougall2019','',n,'','','rock','','',u,'in the case table' if u else 'prehistoric' if n in pre else 'open-pit mine wall' if 'Bingham' in n else 'source point not given in anything I could open (supplement and case papers closed)'))
ch='Harold Price 2002;Howson II 1999;Devastation Glacier 1975;North Creek 1986;Kshwan 1992;Tsar Mountain 2000;Black Rapids middle 2002;West Fork Glacier 2002 (two);McGinnis Peak 2002 (two);Mount Miller 2008;Mount Steller North 2008 (two);Hitchcock Hills 1983;Lyell Glacier 1975;Mount Cook 1991;Mount Cook 2014;Mount Fletcher 1992 (two);Mount Adams NZ 1999;Wanganui River 2013;Beelzebub 1984;Vanch valley 2002;Tatsunokuchi 2011;Tinguiririca 2007;Iliamna Red Glacier 1980-2008 (five)'
for n in ch.split(';'): rows.append(('Schneider2011/Christen','',n,'','','','','','','too small' if 'Tatsu' in n else 'glacier detachment, ice' if 'Tinguir' in n else 'source point not given in anything I could open'))
z={'Sakkyong 2015':'size not known; source below 0.1 km2','Mo Chu 2015':'size not known; source below 0.1 km2','Luanshibao':'prehistoric','Xiachayu 2020':'too small','Dege 2016':'too small','Hailuogou':'ice, not rock','Nyixoi Chongco':'prehistoric','Barpu (two)':'prehistoric','Aru (two)':'ice, not rock','Kunlun (four)':'ice, not rock','Tagarma':'undated','Shikorchi (two rows)':'too small or size not known','Shaklysu':'too small or size not known','Komansu':'prehistoric','Iymek':'prehistoric','Shugnan':'undated','Usoi and Sarez':'one event listed twice; used once as S19','Zhamunong 1900':'size not known','Zelongnong 1950':'size not known','Toktogul':'prehistoric','Aktara':'prehistoric'}
for n,w in z.items(): rows.append(('Zhong2024','',n,'','','','','','',w))
rows.append(('Kharismalatri2025','','188 landslides, Table S1','','','','','','','the publisher server was down (HTTP 503) all through the work, so the table was never seen'))
K=pd.concat([L,pd.DataFrame(rows,columns=L.columns)]); K.to_csv(O+'/left_out.csv',index=False)
print(L.reason.value_counts()); print(L[(L.reason=='nothing found on where the run ended')|((L.reason=='kind of material not known')&(L.volume_m3!='?'))][['id','name','date','kind','volume_m3','area_m2','reason']].to_string())
