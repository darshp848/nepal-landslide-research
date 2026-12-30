from data import *
from search import hits
import re
rows=[]
def add(place,stream,year,kind,m3,doi,lic,reason,span='',step='',n='',dates='',source='',panel='excluded',sha=''):
 rows.append(dict(place=place,stream=stream,year=year,kind=kind,size_m3=m3,source_doi=doi,licence=lic,length_days=span,median_step_days=step,n=n,dates=dates,panel=panel,used_or_why_not=reason,source=source,sha256=sha))
def span(s):
 a=pd.to_datetime(s.dropna().index,format='mixed').sort_values()
 return [(a[-1]-a[0]).total_seconds()/86400,np.median(np.diff(a)/pd.Timedelta(days=1)) if len(a)>1 else '',len(a),str(a[0].date())+' to '+str(a[-1].date())]
def hashof(b):return hashlib.sha256(b).hexdigest()
cc='CC BY 4.0';unk='unverified';Z='10.5281/zenodo.';D=getall()
A=pd.read_csv(O/'scores.csv').query('level==6 and variant=="primary"').set_index('place')
def why(k):
 if k not in A.index:return {'short':'cannot judge, insufficient pre-event history','sparse':'cannot judge, nominal interval >30 days','unlinked':'ice failures elsewhere on glacier, no matched track'}.get(S.loc[k].panel,'no series')
 r=A.loc[k]
 if not r.decisions:return 'cannot judge, no valid decision'
 return 'used, '+r.panel+(' comparison' if r.panel not in ('new','control') else '')
z=zipfile.ZipFile(C/'52.zip')
for key in books():
 k=root(key);r=S.loc[k];d=load(key)
 for col in d:
  msg=why(k)
  if k=='Preonzo':msg='overlap, use packet crack pair'
  if k=='Veslemannen' and key!='Veslemannen_2019':msg='same source series repeated in 2019 workbook'
  if 'inclinometer' in key:msg='angle, no lever arm, same block'
  f='code/datasets/'+key+'/data.xlsx'
  add(k,key+'/'+str(col),r.event_or_end[:4] if r.event_or_end!='-' else d.index[-1].year,r.kind,r.m3,Z+'16400500',cc+' (deposit)',msg,*span(d[col]),'Lei & Sornette 52 / Table S1 '+r.origin,r.panel,hashof(z.read(f)))
# Separate compiled inventory of the larger preprint
U='10.1038/s43247-025-02369-z'
for k,r in S.iloc[:52].iterrows():
 if k in ['LaClapiere','Moosfluh','Runinon','Sechilienne']:continue
 add(k,'109 S1',r.event_or_end[:4],r.kind,r.m3,U,unk,'same failure as 52 archive, no separate vote',source='arXiv 2409.11455 S1')
add('Xinmo','109 S1','2017','rock','13000000',U,unk,'same 24 June collapse as Maoxian, no separate vote')
for i,(k,year,size) in enumerate(zip(['Amery','Eiger','Eiger','Grandes Jorasses','Grandes Jorasses','Gruben','Moench']+['Planpincieux']*6+['UK211','Weisshorn','Weisshorn','Weissmies'],[2019,2001,2016,2014,2020,1974,2003,2015,2016,2017,2017,2017,2019,2006,1972,2005,2017],['area 1636 km2',270000,15000,150000,20000,'?',600000,14000,25000,20000,54000,15000,22000,'area 2400 km2',500000,500000,250000])):
 add(k,'109 S3 '+str(i+1),year,'ice',size,U,unk,'no matched numeric break-off trace in companion archive, glacier-wide velocity cannot substitute',source='arXiv 2409.11455 S3')
for typ,names,yrs in [('rockburst',['Coal cut 4','Coal cut 5']+['Gold mine '+str(i) for i in range(1,9)]+['Platinum'],[2004]*2+[1997]*8+[2007]),('eruption','Adatara Asama Augustine Axial Bezymianny Etna Etna Hierro Kilauea Kilauea Kilauea Kujusan MaunaLoa Merapi Merapi Pinatubo Redoubt Redoubt Ruapehu Ruapehu Ruapehu Sakurajima SierraNegra SierraNegra StHelens StHelens StHelens StHelens Soufriere Tokachidake Unzen Yakedake'.split(),[1996,2004,2006,2011,1960,1989,2013,2011,1971,1972,1983,1995,1984,2006,2010,1991,1989,2009,1995,1996,2006,2017,2005,2018,1980,1981,1982,1985,1995,2004,1990,1995])]:
 for k,y in zip(names,yrs):add(k,'109 S2/S4',y,typ,'',U,unk,'outside slope and ice collapse scope')
for k in 'Agoyama Arvigo Galterengraben Grabengufer Hogarth Kagemori LaSaxe NevisBluff Ohto Preonzo RyanCall2 Vajont Veslemannen Weissmies'.split():
 r=S.loc[k] if k in S.index else None
 add(k,'TUM 14',r.event_or_end[:4] if r is not None else '2017' if k=='Weissmies' else '?',r.kind if r is not None else 'ice' if k=='Weissmies' else 'rock',r.m3 if r is not None else '', '10.14459/2023mp1688868',cc,'data server robots exclusion, overlap where recovered via 52',step='<=1')
for k,doi in [('CarmelKnoll','10.5066/P1QRRQ7J'),('JohnsonCreek','10.5066/P1QRRQ7J'),('ClevelandCorral','10.5066/P1P9DMFX'),('Yutang',Z+'21482916'),('Gradenbach',Z+'21033260'),('Njintout',Z+'21789456')]:
 for j,v in D[k].items():
  s=v['x'];r=S.loc[k]
  add(k,j,s.index[-1].year,r.kind,r.m3,doi,cc if not doi.startswith('10.5066') else 'USGS public domain or CC0',why(k),*span(s.iloc[:,0]),Z+'23403659' if doi.startswith('10.5066') else 'selected observations, before event if applicable',r.panel)
for j in [2,4,5]:
 d=pd.read_csv(C/'grad.csv',sep=';',skiprows=8,index_col=0,parse_dates=True)
 add('Gradenbach','reg'+str(j),'-','rock','',Z+'21033260',cc,'manual or other flags, overlap or sparse',*span(d[d.registration==j].distance))
z=zipfile.ZipFile(C/'pl.zip')
for f in z.namelist():
 if f.endswith('.csv'):
  a=pd.read_csv(z.open(f),index_col=0,parse_dates=True);s=Path(f).stem[3:];k=s.rsplit('_',1)[0] if s.startswith(('A_Neuve','Greuvettaz')) else s
  add(k,s,2024,'ice','',Z+'11349445',cc,why(k),*span(a.RawVel),'Troilo raw monthly velocity',S.loc[k].panel)
# All earlier packet rows, including its leads and overlapping clips
for r in R.itertuples():
 k=r.site;item=next((x for x in idx if x['id']==r.id),None)
 dates=r.dates_or_relative_days;year=next(iter(re.findall(r'(?<!\d)(?:19|20)\d{2}',r.id+' '+dates)),'?')
 n=r.rows;step='';length='';lic=unk;kind='rock';msg='earlier screen: '+r.reason;panel='excluded'
 code=re.search(r'10\.\d{4,9}/[\w./-]+',r.source)
 doi=code[0] if code else ''
 if item:
  lic=item['license_note'].split(';')[0][:85]
  if (P/r.stream).is_file():
   a=pd.read_csv(P/r.stream);step=np.median(np.diff(a.t_days));length=a.t_days.max()-a.t_days.min()
  elif ' to ' in dates:length=np.diff([float(x) for x in dates.split(' to ')])[0]
  if k=='Stampa':msg=why(k);panel='new'
  if k=='Veslemannen':msg='seasonal clip, replaced by full workbook'
  if k=='Vajont':msg='short velocity clip, longer displacements used'
  if k=='La Clapiere':msg='older approximate digitisation, use published 52 series separately'
 if 'rtklib' in r.stream:
  kind='rock/ice';lic=cc;step=1
  length=(pd.Timestamp(dates.split(' to ')[1])-pd.Timestamp(dates.split(' to ')[0])).days
  if k=='Grabengufer':msg='same landform, use longer hourly GG02 compilation only'
  elif k=='Laengenschnee' and r.id!='LS11':msg='not identified as the local failed block'
  elif k in D and any(s.startswith(r.id+'_') for s in D[k]):msg=why(k);panel=S.loc[k].panel
 if r.id in ('crack_1','crack_2'):msg=why(k);lic='CC BY-NC 4.0';panel='old';step=1;length=(pd.Timestamp('2012-05-14')-pd.Timestamp('2002-05-30')).days
 if k.startswith(('Aru','Planpincieux','Otztal','Aletsch')):kind='ice'
 if not doi:doi={'Jettan and Gamanjunni':'10.11582/2026.ESP7OMHG','Stampa long radar':'10.18710/GBDO4X','Otztal glacier programme':'10.1594/PANGAEA.928360','Cleveland Corral':'10.5066/P91G78VN','Mont de La Saxe':'10.5194/nhess-15-1639-2015','Brienz/Brinzauls, whole slope':'10.5194/nhess-23-3337-2023'}.get(k,'')
 add(k,r.id,year,kind,S.loc[k].m3 if k in S.index else '',doi,lic,msg,length,step,n,dates,'earlier/records.csv | '+r.source,panel,r.sha256)
for s in ['23GP','24GP','25GP','26GP','28GP']:add('Hongyanzi',s,2022,'unknown','',Z+'13254357',cc,'201 values vs 206 dates, no row dates or units',205,'?',201,'2021-11-11 to 2022-06-04')
z=zipfile.ZipFile(C/'pb.zip')
for s in pd.read_csv(z.open(next(f for f in z.namelist() if f.endswith('registry.csv')))).station:
 add('Portuguese Bend',s,2025,'rock','',Z+'25418062',cc,'station validation windows and interferogram pairs, no continuous campaign track used',step='campaign')
z=zipfile.ZipFile(C/'burg.zip')
for f in z.namelist():
 if f.endswith('timeseries_clean.csv'):
  a=pd.read_csv(z.open(f));k=f.split('/')[-2]
  add(k,'normalised strain','?', 'unknown','',Z+'25292631',cc,'relative time without calendar anchor in file or duplicate, prefer labelled records',a.t.max()-a.t.min(),np.median(np.diff(a.t)),len(a))
for k in ['Baijiabao','Shuping']:add(k,'omitted by authors','?','soil','',Z+'25292631','restricted','access by agreement, not pursued')
for k in ['Arvan','Soya','Luscar','Mt Owen','Linthal','Cavallerizzo di Cerzeto','Chuquicamata','Asamushi','Manefay','Tessina','Liberty Pit','Betze-Post 1','Betze-Post 2','Betze-Post 3','Ooigawa','Saigo','Jiminsi','Daye','Stromboli talus','Atzeni sandstone quarry','HUNGR waste dump','Dick pit','Newcomen and Dick 2 slides','Osasan and Stacey 2 slides','Kothari and Momayez 22 slides','Intrieri and Gigli 14 slides','Venter 2 slides','undisclosed mine/slope examples']:
 add(k,'Intrieri Table 2','?','pit' if 'pit' in k.lower() or 'Betze' in k else 'unknown','','10.1016/j.earscirev.2019.03.019',unk,'review lead only, no reusable series in table')
for i in range(1,10):add('Undisclosed pit','Carlà case '+str(i),'2014-17','pit','','10.1016/j.enggeo.2017.08.007',unk,'study of 5 failures and 4 non-failures, only short cases 3–5 in 52')
for row in (O/'leads.tsv').read_text().splitlines():
 k,y,kind,doi,whyout=row.split('|');add(k,'lead',y,kind,'',doi,unk,whyout)
# Preserve the entire DOI screen, even irrelevant search hits, separately and append data leads.
seen=set();screen=[]
for f in sorted(list(C.glob('dc*'))+list(C.glob('oa*'))+[C/'cr1']):
 for doi,title,d in hits(f):
  doi=doi.replace('https://doi.org/','');lic=' / '.join(x.get('rights','') for x in d.get('rightsList',[])) or unk
  screen.append(dict(search=f.name,doi=doi,title=title,licence_or_access=lic))
  if not f.name.startswith('dc') or doi in seen or any(r['source_doi'].lower()==doi.lower() for r in rows):continue
  seen.add(doi)
  if re.search(r'slid|rockfall|slope|glacier|failure|kinematic|displac|Brienz|Blatten|Heifangtai|creep|GNSS',title,re.I):
   add(title,'catalogue hit',str(d.get('publicationYear',''))+' pub','unclassified','',doi,lic,'metadata only, no further distinct dated slope track verified, may be another version',source=f.name,panel='lead')
pd.DataFrame(screen).to_csv(O/'search_hits.csv',index=False)
a=pd.DataFrame(rows);a.to_csv(O/'records.csv',index=False,float_format='%.8g')
print(len(a),len(screen),a.groupby('panel').size())
