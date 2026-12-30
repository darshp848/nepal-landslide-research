"""Build the register and analysis from extracted observations. Run with Python 3.11+, scipy and numpy."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pathlib import Path
import datetime as dt,csv,re,collections,os,math,statistics
os.chdir(Path(__file__).resolve().parents[1])
def read(path):
 with open(path,encoding='utf8') as f:return list(csv.DictReader(f))
def save(path,rows):
 with open(path,'w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
U={x['key']:x['url'] for x in read('sources.csv')}
S={};E=[]
def slope(i,n,r,c,kind,how,basis,a,b,y,mode,obs,k,loc,note='',seed='',full='sections',use=''):
 assert i not in S and y>=2
 S[i]=dict(slope_id=i,name=n,region=r,country=c,group=kind,entry=how,entry_evidence=basis,start=a,stop=b,span_years=y,coverage=mode,rate_years=y if use else '',rate_frame=use,record=obs,evidence=note,catalogue_id=seed,source=U[k],locator=loc,read_status=full)
slow='slowed down';unknown='cannot tell';part='part fell';fast='still fast';fell='fell'
def ep(i,a,b,res,k,loc,note,peak='',unit='',usual='',cat='exceptional',rule='author',alarm='',evac='',road='',check='',trend='',duration='',full='',inc='yes',precision=''):
 s=S[i]
 E.append(dict(episode_id=i+'-'+str(1+sum(x['slope_id']==i for x in E)).zfill(2),slope_id=i,name=s['name'],region=s['region'],group=s['group'],entry=s['entry'],category=cat,criterion=rule,start=a,end=b,peak_speed=peak,usual_speed=usual,speed_unit=unit,peak_over_usual=round(peak/usual,3) if usual and peak else '',duration_days=duration,still_accelerating=trend,outcome=res,alarm=alarm,evacuation=evac,closure=road,action_result=check,notes=note,precision=precision,include=inc,source=U[k],locator=loc,read_status=full or s['read_status']))
# NGU repeated survey network. Use common window of one method per site, retain paired areas as published.
for row in """Gikling 1 & 2|2007|2011|GI-2 4.0 and GI-3 2.6 mm/y
Ivasnasen|2010|2012|
Vollan|2008|2011|
Oppstadhornet|2003|2011|significant
Børa|2003|2012|significant
Flatmark|2006|2011|
Middagstinden|2008|2011|significant
Svarttinden|2005|2010|
Kvitfjellet 1 & 2|2005|2011|
Skrednakken 1|2006|2012|
Fremste Blåhornet|2005|2009|
Herdalsnibba|2006|2012|
Nokkenibba 2|2006|2010|
Rindalseggene|2005|2012|
Haddalura|2005|2009|""".splitlines():
 n,a,b,z=row.split('|')
 slope('MR'+str(len(S)+1),n,'Western Norway','NO','rock','programme','NGU county reconnaissance and repeat measurement network, §11',a,b,int(b)-int(a),'campaigns','TLS' if n=='Ivasnasen' else 'dGNSS','ng14','Table 3, p.160 and §11'+(' and Fig.15' if n.startswith('Gik') else ''),z or 'Outside the four significant periodic sites in §11. No inference about short episodes.')
for j,row in enumerate("""Dusnjarga|2007|2012|§5.1|DUS-1 7 mm/y 3D
Gámanjunni 1|2007|2011|§6.2 Fig.71|GA-1, distinct from site 3
Hengfjellet 1|2009|2012|§6.5 Fig.72|no convincing motion
Kråketinden|2007|2012|§6.8|only small block KR-01 significant
Langsnøen|2003|2012|§6.10 Fig.73|no significant movement
Oksfjellet|2006|2012|§6.13 Fig.73|KA-2 roughly 3–4 mm/y
Revdalsfjellet 1|2006|2012|§6.16 Fig.74|new reference 2006, RE-1 to 4
Revdalsfjellet 2|2009|2012|§6.16 Fig.74|RE-5 and 6, 5.5 and 4.2 mm/y
Ruovddasvarri area 1|2007|2009|§6.18|no significant motion
Dorrisdalen|2008|2012|§8.1 Fig.75|7.2–9.2 mm/y
Humpen|2008|2011|§10.7 Fig.77|variable, possible measurement errors
Brosmebakktuva|2005|2011|Fig.78 and accompanying text|no significant GNSS movement on main block
Ragnhildurtind|2005|2011|Fig.79 and accompanying text|no significant motion""".splitlines()):
 n,a,b,l,z=row.split('|')
 slope('TR'+str(j+1),n,'Northern Norway','NO','rock','programme','NGU county mapping programme, Table 1 and site section',a,b,int(b)-int(a),'campaigns','repeat GNSS','ngt',l,z)
# NVE entire common reporting period. 105 complete weeks.
nve=['Gámanjunni','Jettan','Indre Nordnes','Mannen','Åknes','Hegguraksla','Joasetbergi','Tussafoten','Stiksmoen','Skutshorn']
for j,n in enumerate(nve):
 k='N'+str([5,8,12,7,4,11,6,9,13,10][j])
 slope('NO'+str(j),n+(' 3' if not j else ''),'Northern Norway' if j<3 else 'Southern inland Norway' if j==9 else 'Western Norway','NO','rock','programme','Continuous national high-risk roster '+U['nve2']+' • '+U[k],'2024-01-01','2026-01-04',round(735/365.25,6),'weekly','NVE weekly instrument tables and site assessments','N3','2024 W01 – 2026 W01, heading '+n+' • see evidence/weeks.csv','Common watch window only. Excludes adjacent debris, rock glacier and separate Veslemannen scar.',{0:'gamanjunni_3',1:'jettan_nordnes',3:'mannen_main',4:'aknes'}.get(j,''),'all weekly site texts screened','weekly')
for row in """0 2420 2423 melt
0 2520 2534 stronger seasonal front and GPS10, normal again
1 2420 2423 melt
1 2446 - since mid-September, normal autumn rise
1 2515 2516 extensometer 2
1 2524 2528 since mid-May, stronger melt signal on GPS3 block
2 2422 2429 melt
2 2449 ? GPS4 since late November only
2 2523 2529 June melt, record seasonal motion, easing after 21 June
3 2421 2423 melt
3 2447 - late autumn GPS
3 2520 - lower GPS melt
4 2416 2417 graben, recurrent April–May
4 2418 - lower shear zone KH-02-17, normal seasonal context, steady after increase
4 2448 - prism autumn
4 2510 ? slight increase in some boreholes
6 2404 - prisms 4 and 9
6 2421 2423 north component
6 2447 2515 autumn increase then small winter movement
7 2422 - upper slope, then scenario B early June
7 2445 ? local middle sector, 15 mm over month, some missing prisms
8 2422 2423 normal spring increase
9 2422 2423 May
9 2442 - mid-slope prisms, typical autumn rise
9 2520 ? some prisms, minor
9 2552 2601 autumn 2025 above prior year, then declining""".splitlines():
 j,a,b,d=row.split(' ',3)
 def wk(q):return '20'+q[:2]+'-W'+q[2:]
 name=nve[int(j)]
 start={'2446':'2024-09 mid','2449':'2024-11 late','2552':'2025 autumn','2524':'2025-05 mid','2523':'2025-06-07','2520':'2025 spring'}.get(a,wk(a))
 end=wk(b) if b.isdigit() else ''
 ep('NO'+j,start,end,slow if end else unknown,'w'+a,name+' • '+wk(a)+(' to '+end if end else ''),d,cat='uncertain' if b=='?' else 'seasonal',rule='operator reports increase',alarm='green',precision='report week or retrospective season, end = evidence of easing')
# Case material. Count only resolved measured time windows in the primary rate.
def dates(a,b):return round((dt.date.fromisoformat(b)-dt.date.fromisoformat(a)).days/365.25,5)
def case(i,n,r,c,h,basis,a,b,y,obs,k,l,note='',seed='',kind='rock',frame='',mode='published series',full='sections'):
 slope(i,n,r,c,kind,h,basis,a,b,y,mode,obs,k,l,note,seed,full,frame)
case('VES','Veslemannen','Western Norway','NO','survey','Detected when new radar surveyed Mannen in 2014, setting § and NVE fact sheet '+U['ve1'],'2014-10-06','2019-09-05',dates('2014-10-06','2019-09-05'),'GB InSAR','ve2','Figs 6, 7, 10–11, 18 and management discussion','Original scenario 120–180 thousand m³. Smaller scenario presented before failure, see NVE pp.1–3 Fig. 2. Changing red criteria and winter gaps. Sixteen reds are a separate action series.','veslemannen_2019',mode='alert-enriched')
# Separate alerts from demonstrated movement pulses. Max daily P1 digitized to ~1 cm/d, not instantaneous. 
alerts=[]
for y,heights in [(2014,[2]),(2015,[2]),(2016,[1]),(2017,[9,17]),(2018,[6,23,9,25,57,19]),(2019,[6,24,20,22,50])]:
 for no,v in enumerate(heights,1):
  alerts.append(dict(slope_id='VES',red_no=len(alerts)+1,year=y,within_year=no,approx_P1_max_daily_cm=v,evacuation='yes',major_event_during_warning='yes' if len(alerts)==15 else 'no',source=U['ve2'],locator='Fig. 18 and text below',note='Approximate cross centre, overlapping marks may swap order. Final red strongly underestimated.'))
save('evidence/veslemannen_alerts.csv',alerts)
for row in alerts[:11]:
 ep('VES','','',unknown,'ve2','Fig. 18, '+str(row['year'])+' red '+str(row['within_year']),'Reported red with a movement peak, unresolved pulse limits and possible minor falls. No assumption of return to baseline.',row['approx_P1_max_daily_cm'],'cm/day',cat='uncertain',rule='alert proxy only',alarm='red',evac='yes',check='no main failure during red',inc='no',precision='plot P1 daily maximum, approximate')
ep('VES','2018','late 2018',slow,'ve2','Fig. 6 and displacement results','Annual acceleration. About 9 m upper and 1.2 m toe in 2018, up from 1.9 and 0.26 m in 2017. Little winter motion. Rock falls, no main failure. Six reds nested within this phase, not six known independent returns.',alarm='six reds',evac='yes',check='no main failure in 2018',precision='annual, recovery seasonal')
ep('VES','2019-06-12/13','2019-W24',slow,'w1924','Veslemannen','Front 3 down to about 2 mm/d, upper data snow-affected.',3,'mm/day',cat='uncertain',alarm='yellow June 13',precision='front only')
ep('VES','2019-06-30','',unknown,'w1926','Veslemannen and Kristensen Fig. 18 red 13','Rain and movement, next report describes changing levels. Return to baseline unclear.',alarm='orange then red',evac='yes',check='no main failure',precision='alert date')
ep('VES','2019-07-07','2019-07-09',slow,'w1927','Veslemannen and '+U['w1928'],'Repeat red, melt and rockfall. Downgraded to yellow with declining motion.',cat='seasonal',alarm='red',evac='yes',check='no main failure',precision='alert dates')
ep('VES','2019-07-19','2019-07-21',slow,'w1929','Veslemannen and '+U['w1930'],'Upper part 800 down to 160, front 200 down to about 10. Rockfall activity. Red lifted July 22.',800,'mm/day',alarm='red',evac='yes',check='no main failure',precision='red date and report showing decline')
ep('VES','2019-08-23','2019-09-05',part,'ve2','Figs 7, 10–11 and 18, rock mass fall and hazard discussion','54,000 m³ vs original 120,000–180,000. Last reliable 1.5–1.8 m/day about 15:00, wrapping then lost coherence. No peak inferred.',alarm='orange Aug 28, red Aug 31',evac='yes',trend='yes',road='rail closed Sep 4',check='failure during warning',precision='approximate onset')
case('JP','Tanabe, site 7','Kii Peninsula','JP','survey','GSI screening of InSAR phase changes followed by field checks, §2','2010-05-05','2015-02',4.75,'ALOS and ALOS-2 line of sight','jp','§3.1.2 Figs 4–5 and Table 1','About 3 cm away May–Sep 2010 and 5 cm away Sep 2014–Feb 2015. Road replaced below. No comparable continuous series.',kind='mixed slope',mode='split epochs')
case('VA','Vajont / Monte Toc','Eastern Alps','IT','other','Reservoir filling brought creep to attention. Four measured benchmarks, §3.1, no indication of all-site sample.','1960','1963-10-09',3,'surface benchmarks','clap','§3, Fig. 2','Approximate span. Earlier cycles described in text.','vajont_1963')
ep('VA','1960','1960',part,'clap','§3 opening history','First fill, several small slides and decrease to <1 mm/day after drawdown.',40,'mm/day',road='reservoir lowered',precision='approximate')
ep('VA','1962','1962',slow,'clap','§3 opening history','Second controlled filling cycle and subsequent reversal.',10,'mm/day',precision='approximate')
ep('VA','1963-05','1963-10-09',fell,'clap','§3, Fig. 2','Recurrent increases from May, terminal 70-day acceleration from 5 to >200 mm/d. Entire benchmark block, ~0.3 km³. No seasonal baseline.',road='reservoir lowered Sep 26',check='did not arrest movement',trend='yes',duration=70,precision='duration for final phase only')
case('LC','La Clapière','Western Alps','FR','other','Long-known scarps, aerial photographs then monthly benchmark surveillance. Reason for installation unresolved.','1982','1996',14,'monthly distance measurements','clap','§4, Figs 6–9','Crisis dominates fitted series.','la_clapiere_1987')
ep('LC','1982','1987-10',slow,'clap','§4.1, Figs 7–10','Authors’ accelerating phase, strongest in 1986–87. Peak followed by restabilization in 1988, different rates among benchmarks.',90,'mm/day',precision='peak month, not end of recovery')
case('AK','Barry Arm A','Alaska','US','other','Artist spotted scarp in 2019. Retrospective measurements, introduction.','1999-07','2020',20.5,'optical tracking, DEM and InSAR','bc','Results, Figs 2c and 3','Sparse interval means. Last year approximate.','barry_arm')
ep('AK','2010-05','2017-03',slow,'bc','Fig. 2c and Results','Highest interval mean 26 ±3 through Sep 2013, then 10 ±2 during Mar 2014–Oct 2016, back to 1.3 in 2017. Reference Jul 1999–Jun 2008.',26,'m/year',1.3,rule='author, interval means',precision='broad intervals')
case('XM','Xinmo source area','Sichuan','CN','failure','Retrospective processing targeted catastrophic failures, Results.','2014-10-10','2017-06-20',dates('2014-10-10','2017-06-20'),'Sentinel-1 SqueeSAR','xmp','Results, Figs 2, 4c–d','Last scene four days before failure.','xinmo_maoxian_2017')
ep('XM','','2017-06-24',fell,'xmp','Figs 2 and 4, Failure predictability','Acceleration typically >1 month. Watched unit retrospectively defined by the collapsed source area, 125 radar targets. Last scene June 20.',trend='yes')
case('MC','Mud Creek','California','US','failure','Study reconstructed motion around catastrophic Highway 1 failure','2009-02','2017-05',8.25,'airborne and satellite InSAR','mudc','Figs 1–4, Results and Methods','Detailed temporal resolution only from March 2015.','mud_creek_2017')
ep('MC','WY2016 wet season','2016-04/05',slow,'mudc','Fig. 2 and WY2016 discussion','Rain response, peak April–May then dry-season decline.',cat='seasonal')
ep('MC','WY2017 early rains','2017-01',slow,'mudc','Figs 2–4','Exceptional early maximum, deceleration within wet season. Same hydrologic year as failure, no claim of full reset.',precision='end marks peak')
ep('MC','2017 late wet season','2017-05-20',fell,'mudc','Figs 2–3, Introduction','Renewed acceleration after decline, catastrophic loss of mapped failing slide across CA1. Extent relative to wider creeping terrain uncertain. Final acquisition May 13.',road='CA1 closed May 2017–July 2018',check='road destroyed',trend='yes')
case('MO','Moosfluh','Western Alps','CH','other','Already active DSGSD with ground points since 2013. First trigger unclear.','2013','2017',4,'ground points, Sentinel and camera','moos','Site description and comparison with ground measurements','Earlier ground history and specific 2017 comparisons, not continuous satellite coverage.','moosfluh_2016')
ep('MO','2016 late summer','2016-11/2017-03',slow,'moos','Site description and abstract','Maximum changed from 0.2 to ~80 cm/day. Prior maximum is not a seasonal norm. Continued elevated winter movement.',80,'cm/day',precision='approximate, winter deceleration')
ep('MO','2017 spring','2017-03 late',unknown,'moos','Discussion, Fig. 5','Upper p35 at melt. Seasonality uncertain, peak date. Separate sector from p75.',.012,'m/day',cat='uncertain',precision='approximate')
ep('MO','2017-03','2017-09 early',unknown,'moos','Discussion, Fig. 5','Lower p75 rose from about 0.04 m/day, not a seasonal norm. End indicates peak.',.25,'m/day',cat='uncertain',rule='author reports rise to peak',precision='approximate')
case('LS','Mont de La Saxe','Western Alps','IT','other','Threat to villages and E25. Continuous monitoring since 2009, §3.','2009','2014-04',5,'RTS and radar','sax','§3, Figs 3–4','Spring increases recur but individual earlier years not enumerated.','la_saxe_2013_2014')
ep('LS','','2013-04-21',part,'sax','Fig. 3 and §§3–4','Spring sector loss, less explicit initial acceleration than in 2014.',cat='uncertain',rule='spring regime and forecast event',inc='no')
ep('LS','2014-03 late','2014-04-21',part,'sax','§3 and Figs 3–4','One crisis. About 5,000 then 30,000 m³ on April 17 and 21 vs 8 million. Several cm/h exceeded, no exact maximum. Spring melt is recurrent, exceptional sector crisis.',precision='end = second failure')
case('RT','Rütan dei Sass','Central Alps','CH','other','Annual Val Canaria total station survey since 2013. Selection for radar comparison, §6.2.','2013','2024',11,'annual MTS and SAR','rock','§6.2 Fig. 13e–f','Pt 26, distinct from slow upper 25')
ep('RT','2021','',unknown,'rock','Fig. 8 discussion and Fig. 13e','Apparent LOS acceleration at pt 26. Separation from later rise uncertain.')
ep('RT','2023','2024',unknown,'rock','§6.2 Fig. 13e','Strong increase between annual measurements, satellite underestimated. End is observation limit.')
case('MM','Monte Mater deep rockslide','Central Alps','IT','other','Existing terrestrial monitoring selected for L-band validation. No initial trigger established.','2021','2024',3,'L-band and ground radar','rock','Figs 4 and 13a, §6.2','Lombardy, point 27. Excludes shallow debris.',mode='multi-year comparison')
ep('MM','2022','',unknown,'rock','Fig. 13a and §6.2','Multi-year acceleration in slow sector below 5 cm/year.')
case('VG','Vögelsberg','Eastern Alps','AT','other','Tyrol state geoinformation division installed ATS in 2016. Trigger unclear.','2016-05-04','2020-06-28',dates('2016-05-04','2020-06-28'),'hourly ATS, daily means smoothed over 32 d','vog','Figs 1–2 and 11, data section','Four author-marked windows. Rain and melt influences, not demonstrated to recur at fixed seasons.',frame='enumerated')
for j,(a,b,p) in enumerate([('2016-06','2016-09',11),('2017-07','2018-03',9),('2019-02','2019-05',7),('2019-11','2020-01',6)]):
 ep('VG',a,b,slow,'vog','Fig. 11 blue series #'+str(j+1),'First marked upswing to approximate crest before clear decline. #2 includes twin peaks. #4 still elevated at record end. Seasonal attribution uncertain.',p,'cm/year',precision='approximate month and speed from plot',cat='uncertain')
case('GU','Guobu, Laxiwa','Qinghai','CN','other','Known fast reservoir slope selected after earlier studies, study area.','2015-09','2019-12',4.25,'103 Sentinel-1 images, SBAS','gu','Fig. 6, Table 2 and feature point histories','Authors find stable annual movement. Periodic component, no individual accelerations dated.','guobu_laxiwa')
case('SP','Shuping','Three Gorges','CN','other','Reservoir monitoring, GPS set during first impoundment. Programme breadth not documented here.','2003-06','2016',12.5,'GPS','shup','§4.2 Figs 9–10','Annual drawdown jumps. Treatment completed June 2015.','shuping_three_gorges')
for y in [2007,*range(2009,2016)]:
 ep('SP',str(y)+' drawdown',str(y)+' low pool',slow,'shup','Figs 9–10, §4.2 and largest jumps discussion',{2007:'About 100 mm/month.',2009:'May ZG88 peak. Mean May–Jun jump 458 mm.',2012:'Mean May–Jun jump 479 mm.',2015:'Last cycle, treatment finished June. Flat thereafter.'}.get(y,'One of six annual cycles after 2009 per authors.'),{2007:100,2009:378.6}.get(y,''),'mm/month' if y in [2007,2009] else '',cat='seasonal',rule='author drawdown jumps',precision='annual cycle')
case('MI','Mindu','Jinsha','CN','survey','Regional image comparison after downstream hazard concerns, selected moving slope.','2015-11-13','2020-02',4.25,'Sentinel-2 offsets','mindu','Figs 2, 5–6, Tables 1–2','Only endpoint stability comparison before Nov 2018.','mindu_jinsha')
ep('MI','2018-11','2019-01',slow,'mindu','§3.3 Figs 5a–d and 6','Onset after stable 2015–18. Multiple locations moved 4–6 m, then <1 m/month.','',rule='author transition to significant movement',precision='image intervals')
ep('MI','2019-05','2019-09',unknown,'mindu','§3.3 Figs 5e–f and 6','Wet season >3 m/month in parts. End marks interval only.',cat='seasonal')
case('JU','Sunkoshi / Jure, residual upper area A','Himalaya','NP','failure','After 2014 failure the authors mapped the residual mass.','2014-09','2019-10',5.08,'ALOS-2 and Sentinel-1','nepal','Figs 8–9 and Methods','Only post-slide upper area. Earlier monsoon pattern lacks a dated lead-up to 2014.','jure_sunkoshi_2014')
ep('JU','2015-04-25 or later','2016 early',slow,'nepal','Fig. 9 and discussion of region A','Increased rate following Gorkha earthquake, gradual return to linear creep. Causation uncertain.')
for ix,(n,fig) in enumerate([('Ghulmet',8),('Mayoon',7),('Khai',9),('Humarri',10)]):
 i='HN'+str(ix)
 case(i,n,'Karakoram','PK','survey','Regional InSAR mapping selected deformation sites, results and discussion','2017-02','2019-08',2.5,'SBAS Sentinel-1','hu','Fig. '+str(fig)+' and earthquake discussion','Mixed deposits, not confirmed bedrock throughout.','humarri_hunza' if ix==3 else '',kind='mixed slope')
 if ix<2:
  for m in ('03','08'):ep(i,'2017-'+m,'',unknown,'hu','Figs 7c and 8c, discussion before §5','Authors report March and August for Ghulmet and Mayoon together. Site-to-month attribution ambiguous.',cat='uncertain',inc='no')
 if ix==3:ep(i,'2017-03 or later','',unknown,'hu','Fig. 10c and discussion before §5','Higher mean rate after earthquake, short baseline.',rule='author higher rate',cat='uncertain')
case('SE','Séchilienne, east front','Western Alps','FR','other','Cerema public hazard surveillance since 1985. Admission trigger not established.','1994-01-01','2015-03-31',21.24,'A13 extensometer','sech3','Preprint pp.4–5 and Fig. 2','Early seasonal variations not enumerated by year.','sechilienne')
ep('SE','2006','2012-12',slow,'sech3','p.5 and Fig. 2','General increase followed by decline, −85% June 2013–July 2015.',rule='author phase of increasing mean velocity')
case('TM','Turtle Mountain, ridge above Frank','Canadian Rockies','CA','other','AGS site-specific public safety monitoring in aftermath of historic Frank Slide.','2020-12-20','2023-12-20',3,'LiSAmobile GB-InSAR','tu23','§§1–2 and 4.2 Tables 1–8, plus 2021 and 2022 quarterly tables '+U['tu21']+' '+U['tu22'],'Analysed 12 quarters on ridge. Snowpack and debris signals excluded. Earlier radar from June 2014.','turtle_mountain',frame='enumerated',mode='quarterly reviews')
ep('TM','2021 Q30','',unknown,'tu21','§3.2.4 Tables 7–8','Minimal general increase from preceding reporting quarter. Specific peaks attributed to snow. No confirmed rock pulse.',cat='uncertain',inc='no')
case('BR','Brienz/Brinzauls, whole slope','Central Alps','CH','other','Geodetic monitoring developed to protect village and infrastructure.','2013','2023-06-15',10,'geodetic network, radar and ICEYE','br','pp.3833–35, Figs 1–2 and '+U['rock']+' Fig. 13d','Whole slope trend plus 2023 failing part. No isolated decade of Insel observations assumed.','brienz_2023')
ep('BR','2013','2023-06-15',part,'br','Introduction, pp.3834–35 and Fig. 2, also '+U['rock']+' Fig. 13d','Wider slope accelerated, subset failed. Accumulation about 1.2 million m³. June 15 maximum is local. Village GNSS does not represent Insel.',4,'m/day',evac='about 100 people May 13',check='failure after evacuation',trend='yes',precision='long trend, faster after 2019')
case('KA2','Karrat area 2','West Greenland','GL','failure','Post-disaster retrospective search around 2017 scar. Neighbour rather than failed mass.','2015-05','2018-10',3.42,'Sentinel-1 phase and coherence','kar','Methods and Fig. 5, area 2 discussion','Only short coherent measurements before widespread loss.','karrat_unstable_areas',mode='coherence history')
ep('KA2','2015-09','',unknown,'kar','Fig. 5b–d and area 2 discussion','Author-inferred acceleration from coherence loss, possible surface change. Earlier outer boundary ~1 mm/day.',cat='uncertain')
# Additional signal from the same slope, not new slope-years in the matched panel.
for yr in [2020,2022]:
 ep('NO1',str(yr),'',unknown,'jett','§3, Figs 6–7','BH-1 intensified spring slip. Annual rates '+('7 vs 5 mm/y' if yr==2020 else '21 vs 7 mm/y')+'. Subsurface, outside common panel. Not an independent slope.',cat='seasonal',inc='supplement')
# A quantitative case with real gaps. No interpolation or incident-day contamination.
from pre_speed import speeds,events
v=speeds(read('evidence/preonzo_daily.csv'))
case('PRE','Preonzo, Roscioro','Central Alps','CH','other','Instrumented crack network before the 2012 failure. Initiating decision not documented by the deposit.','2002-05-30','2012-05-14',dates('2002-05-30','2012-05-14'),'daily medians of hourly crack openings','pre','Loew 2024, crack aperture workbook first sheet G and I (1 and 2 relative), time A','First three years used for reference only. See pre_speed.py. No incident day data.','preonzo_2012',frame='weekly aperture',mode='daily, gaps',full='data processed')
S['PRE']['rate_years']=round(len(v)/365.25,6)
rows=[]
for d,(b,n,r) in v.items():rows.append(dict(date=d,rate1=round(b[0],6),reference1=round(n[0],6),rate2=round(b[1],6),reference2=round(n[1],6),min_ratio=round(r,6)))
save('evidence/preonzo_screen.csv',rows)
for a,b,p,m,n,down in events(v):
 final=b==max(v)
 note='Both cracks crossed. Peak date '+str(p)+'. '
 if final:note+='2012 failure. Kristensen, Comparison with other rockslides (210,000 m³) '+U['ve2']+' versus ~220,000 m³ instability in Moosfluh discussion near ref. 2 '+U['moos']+'. Assumes same body.'
 elif a.year==2010 and a.month==3:note+='May 2010 movement, possible loss. Opening rate fell, mass outcome unresolved.'
 else:note+='Decline means both speeds returned below threshold. Cannot rule out small losses.' if down else 'No resolved return on both channels within 14 d.'
 # only score a trend when the last two complete 7-day rates are within the episode
 trend=''
 if (b-a).days>=7:trend='yes' if v[b][0][1]>v[b-dt.timedelta(days=7)][0][1] else 'no'
 ep('PRE',str(a),str(b),fell if final else unknown if (a.year==2010 and a.month==3) or not down else slow,'pre','Aperture export G,I • '+str(a)+' to '+str(b),note,round(m,6),'mm/day',round(n,6),rule='3x seasonal both cracks',precision='trailing 7 d, crack 2 reported',duration=(b-a).days+1,trend=trend)
# Hanging and valley glaciers
case('WH','Whymper, Grandes Jorasses','Western Alps','IT','other','Frontal instability signs led to local authority monitoring, introduction.','2010','2014-09-29',4,'reflectors every 2 h when visible','wh','§§2.3, 4 and Figs 2–4','Approximate stake record. Monitoring project started 2009.','grandes_jorasses_2014','hanging glacier')
ep('WH','','2014-09-29',part,'wh','Figs 2–4, §4 and conclusion','Single accelerating front, two releases Sep 23 and 29 (~105,000 m³ combined). Stable sector retained. Last velocities ~0.5 and 1.2.',1.2,'m/day',alarm='forecast 10 days ahead',road='danger zone closed',check='two releases during closure',trend='yes',precision='second release, approximate')
case('PL','Planpincieux lower right lobe','Western Alps','IT','other','Historical avalanches prompted IRPI–FMS project in late 2013, introduction.','2014','2018',5,'seasonal hourly time-lapse and correlation','plan','Fig. 9 and Tables 4–6','Five observed warm seasons, never five full years of coverage.','planpincieux_2014_2018','glacier',mode='warm seasons')
for d,acc,v0,vol in [('2015-08-14',5.3,41,13500),('2015-10-15',6.1,30,1800),('2016-08-14',4,54,30000),('2016-09-14',4.1,54.2,4150),('2017-08-01',14.3,57.3,37700),('2017-08-19',6,40.3,0),('2017-08-29',11.1,67.3,54900),('2017-10-10',13.4,47.5,19300),('2018-09-30',3.3,32.8,12500),('2018-10-23',5.4,32.8,15000)]:
 ep('PL','',d,part if vol else unknown,'plan','Table 6 by date, Fig. 9 and Table 5 • '+U['p6'],f'5-day fit {acc} cm/d², initial {v0} cm/d. '+(f'Local break-off ~{vol} m³.' if vol else 'Chunk leaned on bedrock without falling. Table says 19th, prose 18th. No confirmed cessation.'),cat='seasonal',rule='author active phase',precision='tabulated event date')
for j,date in enumerate(['2016-07-17','2016-09-21'],1):
 i='AR'+str(j)
 case(i,'Aru-'+str(j)+' detachment zone','Tibet','CN','failure','Retrospective reconstruction after twin collapses','2011',date,5,'DEM changes, inverted sliding and Sentinel-2','aru','Figs 3, 7–9 and §4','Observed geometry, multiyear speed inferred by model. No direct continuous velocity series.','aru'+str(j)+'_2016','glacier',mode='inversion')
 ep(i,'',date,fell,'aru','Figs 7–9 and discussion','Detachment footprint defined by actual release. '+('Significant multi-year modelled acceleration.' if j==1 else 'Very little acceleration, ambiguous precursor.'),rule='author inversion',cat='exceptional' if j==1 else 'uncertain')
case('SH','Shisper','Karakoram','PK','other','Known surge history and recent surge selected for study, §3.1.','2013','2019-09',6,'Landsat and Sentinel offsets','shi','Figs 4–5 pp.3132–34','Annual timestamps approximate.','', 'glacier')
for y,p in [(2015,1),(2016,2),(2017,3)]:
 ep('SH',str(y)+' spring','',slow if y<2017 else unknown,'shi','Figs 4–5','Main trunk seasonal peak, quiescent average not a spring norm.',p,'m/day',cat='seasonal',precision='approximate')
ep('SH','2017-11','2018 late summer',slow,'shi','Fig. 5, p.3134','Main-trunk onset and phase 1. Peak late May/June, then velocity declined but remained high lower down.',13,'m/day',precision='approximate')
ep('SH','2018-11','2018-12',unknown,'shi','Fig. 5, p.3134 phase 2','Renewed velocity increase near lake formation. End is reported interval.')
ep('SH','2019 spring','2019-06-23',slow,'shi','Fig. 5, p.3134 phase 3','Peak early May. Lake drainage approximately coincides with termination, poor correlations.',12,'m/day',precision='approximate')
case('KL','Klutlan','St Elias','US/CA','survey','Regional GoLIVE velocity survey identified propagating surges','2013','2018',5,'Landsat velocity stack','als','Figs 9–12 and B1–B2','Regional time limits, varying density.','','glacier')
ep('KL','2016 summer','',unknown,'als','Figs 11–12','Main trunk then tributary. Bulk ~4 m/day, not peak.')
case('CHT','Chitina tributary, Fig. C1','St Elias','US/CA','survey','High velocity variability in regional GoLIVE screen','2013','2018',5,'Landsat velocity stack','als','Appendix C Fig. C1 and Fig. 13','Tributary, not entire Chitina. Regional window.','','glacier')
ep('CHT','2015','2016',unknown,'als','Fig. C1','Reported surge interval. No inference about mass loss.')
# Regional inventory, not case-selected. No velocity profiles for E2–4 and W1.
for prefix,nums in [('E',[1,*range(5,16)]),('W',range(2,14))]:
 for no in nums:
  n=prefix+str(no);i='KM'+n
  fig='5' if n in ['W2','W3','W10','W11'] else '6' if n in ['E5','E6','E8','E14','E15','W4','W7'] else '9' if n=='W5' else '8'
  case(i,'Kingata '+n,'Eastern Pamir','CN','survey','Regional size screen (>5 km²) before surge classification, §3','1999','2016',17,'Landsat and ASTER annual profiles','king','Table 1 '+n+', Fig. '+fig+' and §§4.1–4.3','Focus epochs 1999–2003 and 2013–16, selective intervening observations. Span only. Composite as published.','','glacier',mode='split epochs')
  if fig=='5':ep(i,'','',unknown,'king','§4.1 Fig. 5','2013–16 faster than 1999–2002. Timing within gap unknown, lower reaches +'+('30–50' if n=='W11' else 'about 30')+' m/year.')
for n,a,b,z,p in [('E1','1999','2003',slow,100),('E1','2013','2016',slow,70),('E7','2013','',fast,150),('E9','2007','',unknown,''),('E10','2007','before 2010',slow,''),('E11','1999','2002',slow,''),('E11','2013','2016',slow,''),('E12','2007','',fast,''),('E13','after 2005','2007',slow,''),('W6','2013','',unknown,''),('W8','1993','2002',slow,''),('W9','2007','2008',slow,''),('W12','2001','2007',slow,''),('W13','2008','2010',slow,''),('W13','2013','',unknown,''),('W5','2010s','',unknown,'')]:
 d={'E9':'Table extends past 2016, prose suggests recovery by 2013. Keep as unresolved.','W6':'Accumulation zone acceleration, older pre-1989 surge outside window.','W5':'Tongue trend during quiescence, not historical surge.','W8':'Left censored. Only recession in window.','W13':'First branch surge, later acceleration in lower trunk. Branch names conflict between text and table.','E7':'Quiescent ~15 m/y, Table 2 continues past 2016 despite prose on 3–4 year duration.'}.get(n,'Published surge end treated as slowdown, not necessarily a full return.' if b else 'Front still present through 2016.')
 ep('KM'+n,a,b,z,'king','Table 2 '+n+' and §4.3 Figs 7–9',d,p,'m/year' if p else '',rule='author surge or acceleration',precision='years, approximate peaks',inc='supplement' if n=='W8' else 'yes')
# Annual stake data
pan=read('evidence/otztal.csv')
for j,(n,id) in enumerate([('Gepatschferner','Gepatschferner'),('Taschachferner E','Taschachferner_E'),('Hintereisferner','HEF'),('Kesselwandferner','KWF')]):
 d=[r for r in pan if r['site']==id];yrs=set(r['year'] for r in d)
 case('AT'+str(j),n,'Eastern Alps','AT','programme','Ötztal annual velocity series, repeat stakes or survey lines. Fixed published panel, original glacier selection unknown.','2017/18','2024/25',8,'annual horizontal velocity','pan','Annual files '+id+' in evidence/otztal.csv, row DOIs','Missing 2021/22 at KWF. Count only annual values at markers with at least five valid years.','','glacier','annual','annual intervals','data processed')
 S['AT'+str(j)]['rate_years']=len(yrs)
 for y in yrs:
  ok=False
  for m in {r['marker'] for r in d}:
   z={r['year']:float(r['speed']) for r in d if r['marker']==m}
   if len(z)<5 or y not in z:continue
   ref=statistics.median(w for q,w in z.items() if q!=y)
   if ref<=0:continue
   ok=True
   assert z[y]<3*ref,(n,m,y,z[y],ref)
  assert ok,(id,y)
# Survey of moving ice, consolidate panels by inventory identifier.
mb=read('evidence/montblanc.csv')
rgis='00721 00722 00688 00745 00778 00688 00773 00695 00691 00751 00664 00688 00673 00693 00703 00708 00707 00674 00757 00688 00749 00674 00713 00703 00704 00716 00701 00774 00753 00698'.split()
screen=[]
for j,id in enumerate(rgis,1):
 data=[r for r in mb if r['panel']==str(j)]
 q={r['month']:int(r['LOWESS_m_per_year']) for r in data}
 assert len(q)==94
 i='MB%02d'%j
 if id=='00703' or id in rgis[:j-1]:continue
 other=[str(m) for m,val in enumerate(rgis,1) if id==val and m!=j]
 loc='Table 1, Fig. 6 panel '+str(j)+' • RGI2000-v7.0-G-11-'+id
 case(i,data[0]['glacier'],'Western Alps',('CH' if j in [1,2] else 'FR' if j in [4,5,7,10,11,19,21,23,28,29] else 'IT'),'survey','Massif-wide RGI screen for size, shadows and trackable features, §3.3','2016-02','2023-11',round(len(q)/12,7),'monthly LOWESS velocity digitized from Sentinel-2 study','mb',loc,'Sampled mid-month, approximate. First listed panel per published RGI code.'+(' Also plotted but not counted: '+','.join(other) if other else ''),'','glacier','monthly LOWESS','smoothed plot','sections and figure')
 runs=[];refs={}
 for t,speed in q.items():
  ref=statistics.median(a for m,a in q.items() if m!=t and m[-2:]==t[-2:])
  alt=statistics.median(a for m,a in q.items() if m[-2:]==t[-2:])
  assert ref>0 and alt>0
  refs[t]=ref
  screen.append(dict(slope_id=i,month=t,speed=speed,usual=ref,ratio=round(speed/ref,4),ratio_including_year=round(speed/alt,4)))
  if speed>=3*ref:
   if not runs or list(q).index(t)-list(q).index(runs[-1][-1])!=1:runs.append([])
   runs[-1].append(t)
 for run in runs:
  peak=max(run,key=q.get);yr=peak[:4]
  assert j==10
  loss=yr=='2018'
  ep(i,run[0],run[-1],unknown if loss else slow,'mb',loc+', §4.2 and p.3904','Unusually high summer speed per authors. '+('Ice avalanche ~45,000 ±15,000 m³ same year, share and exact linkage unknown.' if loss else 'Clear decline on trace, minor calving possible.'),q[peak],'m/year',refs[peak],rule='3x same month and author',precision='approximate LOWESS plot, peak '+peak)
 if j==25:
  for y in [2016,2017,2019,2020,2021,2022,2023]:
   ep(i,str(y)+' summer','',unknown if y==2020 else slow,'mb',loc+', §4.2 and p.3904','Annual peak except 2018. '+('Ice avalanche same year, linkage uncertain.' if y==2020 else 'Peak followed by decrease on figure. Small ice falls possible.'),cat='seasonal',rule='author regular speedup')
save('evidence/montblanc_screen.csv',screen)
for e in E:
 i=e['slope_id']
 if i=='PRE' and (e['end']=='2012-05-14' or e['start'].startswith('2010-03')):
  e['notes']+=' Additional event/action evidence from supplied catalogue preonzo_2012, volume_note and evacuation citing 10.1007/s10346-015-0605-2, indirect.'
  if e['end']=='2012-05-14':
   e.update(evacuation='factories May 6 and again May 12',closure='road May 6',action_result='first measures lifted after May 8, failure May 15 after second evacuation')
 if i=='VES' and e['outcome']==part:
  e.update(outcome=fell,peak_speed=5,speed_unit='m/day',precision='approximate onset and operator peak, radar limit lower',locator=e['locator']+' and NVE pp.1–3, Fig.2 '+U['ve1'])
  e['notes']=e['notes'].replace('No peak inferred.', 'NVE reports 54,400 m³, most of the smaller scenario presented before failure. Operator peak per NVE, not from wrapped radar.')
  e['notes']+=' Paper gives red Aug 31, operator W35 says Friday (Aug 30) '+U['w1935']+'. Operator estimated ~20 cm/h last hour, '+U['w1936']
 if i=='NO1' and e['start']=='2025-05 mid':
  e['notes']+=' GPS3 block distinct. Same spring BH1 accelerated then decelerated and BH3 accelerated later, Aspaas & Renard Fig. 7 and discussion '+U['jett']
 if i=='MI' and e['category']=='exceptional':e['category']='uncertain'
 if i=='WH':
  e['outcome']=unknown
  e['notes']+=' Fraction of monitored ice not established.'
 if i=='VA' and e['closure']:e['notes']+=' Intervention: '+e['closure']+'.';e['closure']=''
 if i=='AK':e['notes']+=' Interval ratio only, season matching unavailable.'
 if i=='VES' and e['start']=='2019-06-30':e['locator']='Veslemannen and Kristensen Fig. 18, 2019'
 if i=='NO0' and e['start']=='2025 spring':e['start']='2025-W20'
 e['read_in_full']='data' if e['read_status']=='data processed' else 'no'
 e['season_matched_ratio']=e['peak_over_usual'] if i!='AK' else ''
 e['action_source']='catalogue preonzo_2012 (indirect)' if i=='PRE' and e['evacuation'] else e['source'] if any(e[k] for k in ['alarm','evacuation','closure']) else ''
 if i=='VES' and e['evacuation']:e['action_source']=U['ve2']+' Fig. 18 and adjacent text, '+e['source']
 if e['read_status']=='all weekly site texts screened':e['read_status']='weekly site section'
A=[e for e in E if e['include']=='yes']
X=[e for e in A if e['category']=='exceptional']
for i,s in S.items():
 s['read_in_full']='data' if s['read_status']=='data processed' else 'no'
 s['new_to_catalogue']='no' if s['catalogue_id'] else 'yes'
 for cat in ['exceptional','seasonal','uncertain']:
  n=sum(e['category']==cat and e['slope_id']==i for e in A)
  s[cat+'_documented']=n if n or s['rate_frame'] else ''
 s['screened_zero_exceptional']=('yes' if s['exceptional_documented']==0 else 'no') if s['rate_frame'] else ''
save('slopes.csv',list(S.values()))
save('episodes.csv',[e for e in E if e['include']!='no'])
save('evidence/candidates.csv',[e for e in E if e['include']=='no'])
print(len(S),sum(not s['catalogue_id'] for s in S.values()),len(A),len(X),collections.Counter(e['outcome'] for e in X))
from scipy.stats import beta,chi2,norm
def div(a,b):
 return round(a/b,6) if b else ''
def poisson(n,y):
 return (div(chi2.ppf(.025,2*n)*.5,y) if n else 0,div(chi2.ppf(.975,2*n+2)*.5,y))
def exact(n,N):
 if not N:return ('','')
 return (round(beta.ppf(.025,n,N-n+1),6) if n else 0,round(beta.ppf(.975,n+1,N-n),6) if n!=N else 1)
def summarise(cohort,frame,grp,sites,cats=('exceptional',)):
 ids={s['slope_id'] for s in sites}
 eps=[e for e in A if e['slope_id'] in ids and e['category'] in cats]
 n=len(eps)
 c=collections.Counter(e['outcome'] for e in eps)
 f,p,d,u,g=[c[k] for k in [fell,part,slow,unknown,fast]]
 known=f+p+d
 assert n==known+u+g
 y=sum((s['rate_years'] or s['span_years']) for s in sites)
 lo,hi=poisson(n,y);sl,sh=poisson(d,y);fl,fh=exact(f,known);dl,dh=exact(d,known)
 return dict(cohort=cohort,frame=frame,group=grp,category='+'.join(cats),slopes=len(sites),with_episode=len(set(e['slope_id'] for e in eps)),years=round(y,5),episodes=n,fell=f,part_fell=p,slowed=d,still_fast=g,cannot_tell=u,
  per_year=div(n,y),low95=lo,high95=hi,slowed_per_year=div(d,y),slowed_rate_low95=sl,slowed_rate_high95=sh,
  resolved=known,fell_resolved=div(f,known),fell_low95=fl,fell_high95=fh,fell_min=div(f,n),fell_max=div(f+u+g,n),
  slowed_resolved=div(d,known),slowed_low95=dl,slowed_high95=dh,slowed_min=div(d,n),slowed_max=div(d+u+g,n),any_loss_resolved=div(f+p,known))
rates=[];sens=[]
for name,sites in [('programme+survey',[s for s in S.values() if s['entry'] in ['programme','survey']]),('all',list(S.values()))]:
 good=[s for s in sites if s['rate_frame']]
 for label,sel in [('screened',good),('register yield',sites)]+[(h,[s for s in good if s['rate_frame']==h]) for h in sorted(set(s['rate_frame'] for s in good))]:
  for group in ['pooled','rock','glacier','hanging glacier','mixed slope']:
   sub=[s for s in sel if group=='pooled' or s['group']==group]
   if not sub:continue
   rates.append(summarise(name,label,group,sub))
  for cats in [('seasonal',),('uncertain',),('exceptional','uncertain')]:sens.append(summarise(name,label,'pooled',sel,cats))
  if label in ['screened','register yield']:
   for lab,fn in [('no Preonzo',lambda s:s['slope_id']!='PRE'),('no inversion',lambda s:s['coverage']!='inversion'),('no failure selection',lambda s:s['entry']!='failure'),('programme only',lambda s:s['entry']=='programme'),('survey only',lambda s:s['entry']=='survey'),('excluding mixed slopes',lambda s:s['group']!='mixed slope')]:
    sens.append(summarise(name,label,lab,[s for s in sel if fn(s)]))
save('rates.csv',rates)
for label,sites in [('screened',[s for s in S.values() if s['rate_frame']]),('register yield',list(S.values()))]:
 final_pre=next(e for e in X if e['episode_id']=='PRE-27')
 final_pre['outcome']=unknown
 sens.append(summarise('all',label,'Preonzo fraction unknown',sites))
 final_pre['outcome']=fell
ves_end=next(e for e in X if e['slope_id']=='VES' and e['outcome']==fell)
ves_end['outcome']=part
for name,sites in [('programme+survey',[s for s in S.values() if s['entry'] in ['programme','survey']]),('all',list(S.values()))]:
 sens.append(summarise(name,'register yield','Veslemannen original volume',sites))
ves_end['outcome']=fell
save('sensitivity.csv',sens)
# Fixed direction, AUC estimated with all pairs weighted equally across sites.
def scores(rows,feature,result):
 bysite=collections.defaultdict(list)
 for e in rows:
  if e['outcome']==result and e[feature]!='':
   val=e[feature]
   bysite[e['slope_id']].append((1 if val=='yes' else 0) if feature=='still_accelerating' else float(val))
 return bysite
def info(rows,feature,prefix):
 f,d=[scores(rows,feature,r) for r in (fell,slow)]
 z={}
 for k,vv in [('fell',f),('slowed',d)]:
  z[k+'_n']=sum(map(len,vv.values()))
  z[k+'_sites']=len(vv)
  z[k+'_site_median']=statistics.median(statistics.median(a) for a in vv.values()) if vv else ''
 pairs=[statistics.mean(1 if x>y else .5 if x==y else 0 for x in a for y in b) for i,a in f.items() for j,b in d.items() if i!=j]
 z['auc']=round(statistics.mean(pairs),4) if pairs else ''
 return {prefix+k:val for k,val in z.items()}
folds=[]
for feature in ['season_matched_ratio','duration_days','still_accelerating']:
 for reg in ['none']+sorted(set(s['region'] for s in S.values())):
  train=info([e for e in X if e['region']!=reg],feature,'remaining_')
  test=info([e for e in X if e['region']==reg],feature,'held_')
  folds.append(dict(feature=feature,region_out=reg,**train,**test,comparable='yes' if train['remaining_auc']!='' and test['held_auc']!='' else 'no'))
save('region_checks.csv',folds)
print('required per arm',math.ceil(2*((norm.ppf(1-.05/6)+norm.ppf(.8))/.5)**2))
print('reference sensitivity',sum(x['ratio_including_year']>=3 for x in screen))
print('Preonzo multi-date',sum(a!=b for a,b,*_ in events(v)))
print(collections.Counter(e['category'] for e in A))
assert all(e['source'] and e['locator'] and e['slope_id'] in S for e in E)
assert len({e['episode_id'] for e in E})==len(E)
assert len(set((r['slope_id'],r['week']) for r in read('evidence/weeks.csv')))==1050
assert {s['catalogue_id'] for s in S.values() if s['catalogue_id']}=={r['id'] for r in read('catalogue_audit.csv') if r['slope_id']}
assert all(s['span_years']>=2 and s['entry_evidence'] and s['source'] and s['locator'] for s in S.values())
assert all(e['include']!='yes' or e['outcome'] in [fell,part,slow,unknown,fast] for e in E)
