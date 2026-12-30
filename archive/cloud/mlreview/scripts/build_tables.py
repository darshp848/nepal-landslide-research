import csv,json
R=json.load(open('./work/work/ver1.json')); 
for k,v in json.load(open('./work/work/ver2.json')).items():
    if v.get('title') or k not in R: R[k]=v
M={ # metadata from arXiv / DataCite records for DOIs that Crossref does not hold
'10.48550/arxiv.2612.24040':('Ashutosh Tiwari',2026,'InFORM: InSAR Foundation Model for Observation and Risk Monitoring','arXiv'),
'10.48550/arxiv.2512.23906':('Wendong Yao',2025,'A multimodal Transformer for InSAR-based ground deformation forecasting with cross-site generalization across Europe','arXiv'),
'10.48550/arxiv.2511.04474':('Wenwen Li',2025,'Landslide Hazard Mapping with Geospatial Foundation Models','arXiv'),
'10.48550/arxiv.2606.14081':('Huong Binh Vu',2026,'Clay-CNN Hybrids: Leveraging Geospatial Foundation Models as Auxiliary Context for Landslide Detection','arXiv'),
'10.48550/arxiv.2603.01576':('Saurabh Kaushik',2026,'Cryo-Bench: Benchmarking Foundation Models for Cryosphere Mapping','arXiv'),
'10.48550/arxiv.2608.16614':('Nils Lehmann',2026,'Beyond Accuracy: Assessing Calibration of Geospatial Foundation Models','arXiv'),
'10.48550/arxiv.2608.12422':('Matthew Kahn',2026,'Which Site, and When: A Free-Satellite-Data Test of Himalayan Glacial Lake Bursts, Landslides, and Ice Floods','arXiv'),
'10.31223/x5rb93':('Yifan Du',2026,'Post-event information in annual satellite embeddings inflates landslide susceptibility models','EarthArXiv'),
'10.6084/m9.figshare.34005156':('Sirui Zhang',2026,'Precursors of the 2026 Nepal rock-ice avalanche: differentiated deformation','Figshare'),
'10.1016/j.rse.2020.111983':('(author not retrieved)',2020,'InSAR-based detection method for mapping and monitoring slow-moving landslides ... An application to Nepal','Remote Sensing of Environment'),
'10.5281/zenodo.24216450':('Zhen Li',2026,'Data for: Progressive and accelerating bedrock failure preceding the 2026 Langtang Lirung ice-rock avalanche','Zenodo'),
'10.5281/zenodo.10458200':('Yan Zhong',2024,'Supplementary data to: Large rock and ice avalanches frequently produce cascading processes in High Mountain Asia','Zenodo'),
'10.5281/zenodo.17899662':('Cristina Reyes-Carmona',2025,'MIRAGE dataset of DInSAR wrapped phase signals','Zenodo'),
'10.5281/zenodo.21374499':('Aurore Benoit',2026,'ISSLIDE 2025 extension','Zenodo'),
'10.5281/zenodo.17182591':('Francesco Poggi',2025,'A database of landslides investigated using satellite DInSAR','Zenodo'),
'10.5281/zenodo.13612636':('Chengyong Fang',2024,'GDCLD: globally distributed coseismic landslide dataset','Zenodo'),
'10.5281/zenodo.18335207':('Ashok Dahal',2026,'Slow Moving Landslide Inventory','Zenodo'),
'10.5281/zenodo.22541071':('Ajay Kumar Sah',2026,'Code and data for Sentinel-1/2 detection-limit studies, Langtang Lirung and Ronti Peak','Zenodo'),
'10.5281/zenodo.22717026':('Jing Ming',2026,'Data and code for: Optical and radar signals before the 2026 Gyirong cascade','Zenodo'),
'10.5281/zenodo.17465745':('Li Yongfa',2025,'Dataset for automatic identification of landslide anomaly areas based on InSAR deformation','Zenodo'),
'10.5061/dryad.41ns1rnjf':('Vrinda D. Desai',2023,'Data from: Forecasting landslides using community detection on geophysical satellite data','Dryad'),
'10.5281/zenodo.7866962':('Pascal Lacroix',2023,'Time-of-failure prediction of the Achoma landslide from PlanetScope','Zenodo'),
'10.5281/zenodo.18929451':('Diego Cusicanqui',2026,'Moving areas inventory based on InSAR wrapped interferograms','Zenodo'),
'10.5281/zenodo.25378765':('Semih Eski',2026,'Reliability and transferability of Sentinel-1 coherence and wrapped-phase indicators','Zenodo')}
full="""10.1038/s43247-023-00909-z 10.5194/nhess-21-339-2021 10.1029/2024jf008208 10.1007/s10346-020-01609-x 10.1109/tgrs.2025.3635271 10.3390/rs13183735 10.5194/nhess-26-863-2026 10.1007/s10346-024-02380-z 10.1007/s10346-015-0605-2 10.5194/nhess-22-3309-2022 10.5194/nhess-26-2579-2026 10.1785/0320230044 10.1029/2025gl115911 10.1029/2025jf008577 10.1029/2025gl121175 10.1109/tgrs.2026.3685947 10.1029/2021jb022957 10.5194/nhess-26-2921-2026 10.48550/arxiv.2511.04474 10.48550/arxiv.2612.24040 10.31223/x51b7t 10.31223/x58j72 10.31223/x5qj8g 10.31223/x56f8s 10.21203/rs.3.rs-11708481/v1 10.5194/egusphere-2026-5462 10.1038/s41597-026-08432-4 10.31223/x5v82p 10.31223/x5rb93 10.48550/arxiv.2608.12422 10.48550/arxiv.2512.23906 10.5194/nhess-23-3015-2023""".split()
topic={}
def T(t,s):
    for d in s.split(): topic[d]=t
T('a wide-area detection',"10.3389/fenvs.2022.963322 10.31223/x51b7t 10.1038/s41597-026-08432-4 10.1109/tgrs.2026.3685947 10.1016/j.jag.2021.102448 10.1109/tgrs.2025.3635271 10.1109/jstars.2026.3682384 10.1109/tgrs.2022.3169455 10.48550/arxiv.2612.24040 10.48550/arxiv.2512.23906 10.1109/igarss60577.2026.11730605 10.5194/egusphere-2026-5462 10.22541/essoar.15005040/v1 10.5194/nhess-26-2579-2026 10.31223/x5v82p 10.1016/j.jag.2022.102829 10.1109/lgrs.2026.3718283 10.1016/j.rse.2020.111983")
T('b forecasting',"10.1109/compsac69091.2026.00373 10.1007/s10346-024-02293-x 10.1007/s10346-024-02237-5 10.1038/s43247-023-00909-z 10.1016/j.enggeo.2024.107771 10.1016/j.nhres.2026.11.011 10.1038/s43247-025-02369-z 10.1029/2021jb022957 10.3390/rs13183735 10.5194/nhess-26-863-2026 10.1016/j.enggeo.2021.106094 10.1038/s41598-025-11399-8")
T('c seismic',"10.5194/nhess-21-339-2021 10.1029/2024jf008208 10.1785/0320230044 10.1029/2025gl115911 10.1029/2025jf008577 10.1126/science.abj1227 10.1109/tgrs.2026.3706504 10.1029/2025gl121175 10.1785/0320260063 10.64862/ajeg.2025.2sp.96.233 10.5194/nhess-26-2921-2026")
T('d operating systems',"10.1007/s10346-020-01609-x 10.1007/s10346-024-02380-z 10.1007/s10346-015-0605-2 10.1007/s10346-019-01269-6 10.1016/j.enggeo.2020.105817 10.5194/nhess-23-3015-2023 10.5194/nhess-22-3309-2022 10.5194/egusphere-egu26-3801 10.5194/egusphere-egu26-19777")
T('event of 26 Aug 2026 and Budhi Gandaki',"10.21203/rs.3.rs-11708481/v1 10.31223/x5kz3g 10.31223/x58j72 10.31223/x59n5n 10.31223/x56f8s 10.53055/icimod.1150 10.26443/seismica.v5i2.3433 10.6084/m9.figshare.34005156 10.31223/x5qj8g")
T('f foundation models',"10.48550/arxiv.2511.04474 10.48550/arxiv.2606.14081 10.48550/arxiv.2603.01576 10.48550/arxiv.2608.16614 10.31223/x5rb93 10.48550/arxiv.2608.12422")
sc=set("""10.1109/lgrs.2024.3365299 10.1109/tgrs.2022.3215209 10.5194/nhess-26-2921-2026 10.1016/j.jag.2022.102829 10.1109/lgrs.2026.3718283 10.1016/j.rse.2020.111983 10.31223/x5rb93 10.48550/arxiv.2511.04474 10.48550/arxiv.2606.14081 10.48550/arxiv.2603.01576 10.48550/arxiv.2608.16614 10.48550/arxiv.2608.12422 10.48550/arxiv.2612.24040 10.48550/arxiv.2512.23906 10.6084/m9.figshare.34005156 10.1007/s10346-020-01609-x 10.1038/s43247-023-00909-z 10.1007/s10346-024-02293-x 10.1016/j.enggeo.2024.107771 10.1016/j.jag.2021.102448 10.5194/nhess-21-339-2021 10.1029/2024jf008208 10.1029/2025gl115911 10.1785/0320230044 10.1029/2025jf008577 10.1007/s10346-024-02380-z 10.1007/s10346-015-0605-2 10.1007/s10346-019-01269-6 10.1016/j.enggeo.2020.105817 10.5194/nhess-23-3015-2023 10.5194/nhess-22-3309-2022 10.1126/science.abj1227 10.1016/j.nhres.2026.11.011 10.1029/2025gl121175 10.1785/0320260063""".split())
rows=[]
for d,v in R.items():
    if d=='10.5281/zenodo.8019549': continue
    a=v.get('author_names') or v.get('authors') or []
    if d in M: au,y,t,j=M[d]
    else: au,y,t,j=(a[0] if a else ''),v.get('year'),v.get('title'),v.get('journal') or ''
    pre=d.startswith(('10.31223','10.48550','10.22541','10.21203','10.5194/egusphere-2026','10.6084'))
    dat=d.startswith(('10.5281','10.5061'))
    conf='egu26' in d
    ty='dataset' if dat else 'conference abstract' if conf else 'preprint' if pre else 'report' if 'icimod' in d else 'conference paper' if 'igarss' in d or 'compsac' in d else 'journal article'
    j=j.replace('&amp;','&') or {'10.31223':'EarthArXiv','10.22541':'ESS Open Archive','10.21203':'Research Square'}.get(d.split('/')[0],'EGU General Assembly 2026' if conf else 'ICIMOD' if 'icimod' in d else 'EGUsphere' if 'egusphere' in d else '')
    depth='dataset record' if dat else 'full-text passages' if d in full else 'web page read through a fetch summary' if d=='10.1016/j.jag.2021.102448' else 'record only' if d=='10.1016/j.rse.2020.111983' or d=='10.1109/tgrs.2022.3215209' else 'abstract'
    chk=('Crossref record matched' if v.get('title') else 'resolves at doi.org')+('; Scite record matched' if d in sc else '')
    ret='none listed' if v.get('title') or d in sc else 'not checked'
    rows.append([d,f'https://doi.org/{d}',au,y,t.strip(),j,ty,topic.get(d,'e datasets'),depth,chk,ret])
rows.sort(key=lambda r:(r[7],str(r[2])))
W=[('https://dggs.alaska.gov/hazards/download/Barry_Arm_Tech_Ops_Plan_external_2026-04-29.pdf','USGS/DGGS/NOAA',2026,'Interagency Technical Operations Plan, Barry Arm','full-text passages'),
('https://dggs.alaska.gov/hazards/barry-arm-landslide.html','DGGS',2026,'Barry Arm status page','search extract'),
('https://veiledere.nve.no/fjellskred/overvaking/kontinuerlig-overvaking/','NVE',2024,'Requirements for continuous monitoring','search extract'),
('https://publikasjoner.nve.no/rapport/2026/rapport2026_30.pdf','NVE',2026,'Overvåking av Skutshorn','search extract'),
('https://www.bluewin.ch/en/news/switzerland/after-62-weeks-brienz-can-be-entered-again-3066061.html','blue News',2026,'Brienz ticker','search extract'),
('https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2247526&reg=3&lang=2','Press Information Bureau, India',2026,'Early warning system in Himalayan states','search extract'),
('https://theprint.in/india/uttarakhand-successfully-installs-first-early-warning-system-to-monitor-glacial-lake-water-levels/3070877/','PTI / ThePrint',2026,'Uttarakhand glacial-lake pilot','search extract'),
('https://kathmandupost.com/national/2026/09/02/nepal-sent-its-disaster-alert-38-minutes-after-the-glacier-collapse-it-wasn-t-enough','Kathmandu Post',2026,'Nepal sent its disaster alert 38 minutes after','search extract'),
('https://www.icimod.org/what-we-do/gyirong-rasuwa-flood-2026/','ICIMOD',2026,'Gyirong-Rasuwa flood 2026','search extract'),
('https://eos.org/thelandslideblog/blatten-1','D. Petley, Eos',2025,'The incipient major rock slope failure at Blatten','search extract')]
with open('./work/out/references.csv','w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f);w.writerow('doi,url,first_author,year,title,venue,type,topic,read_depth,doi_check,retraction_check'.split(','))
    w.writerows(rows)
    for u,a,y,t,dp in W: w.writerow(['',u,a,y,t,'','web page or report','d operating systems',dp,'no DOI','n/a'])
print(len(rows),sum(r[10]=='not checked' for r in rows)); print([r for r in rows if not r[2] or not r[4]])

D=[['name','what_it_holds','size','labels','failed_vs_nonfailed','licence','url','opens_without_login','url_check_2026-12-24','use_for'],
['MIRAGE','92 wrapped Sentinel-1 interferograms, Central Alps and Northern Apennines','4.2 GB','4,910 polygons incl. 364 artefacts; mass-movement classes','no failures','CC BY 4.0','https://doi.org/10.5281/zenodo.17899662','yes','API record open; first bytes of zip downloaded','motion detector with cross-region test'],
['ISSLIDE (2018)','Sentinel-1 interferogram patches, French Alps','633 MB','manual moving-area masks','no failures','CC BY 4.0','https://doi.org/10.5281/zenodo.19481370','yes','API record open','motion detector'],
['ISSLIDE 2025 extension','6, 12, 18-day interferograms and coherence, summer 2025','29.4 GB','polygons and patches','no failures','CC BY 4.0','https://doi.org/10.5281/zenodo.21374499','yes','API record open','year-transfer test'],
['Moving areas inventory (Cusicanqui)','InSAR-mapped moving areas in high mountains','2.4 MB','polygons with velocity class','no failures','CC BY 4.0','https://doi.org/10.5281/zenodo.18929451','yes','API record open','controls that creep'],
['Slow Moving Landslide Inventory (Dahal)','geopackage; coordinates fall in Turkey (UTM zone 37N)','2.3 MB','416 polygons with confidence and class','no failures','CC BY 4.0','https://doi.org/10.5281/zenodo.18335207','yes','file downloaded and opened','controls that creep'],
['InSAR landslide anomaly set (Li Yongfa)','InSAR deformation images for Faster R-CNN','24 MB','anomaly boxes','no failures','CC BY 4.0','https://doi.org/10.5281/zenodo.17465745','yes','first bytes downloaded','motion detector'],
['Landslides investigated with DInSAR (Poggi)','global georeferenced literature inventory','2.5 MB','site attributes','not checked','CC BY 4.0','https://doi.org/10.5281/zenodo.17182591','yes','API record open; file not opened (server busy)','finding failure cases'],
['Zhong 2024 HMA avalanches','large rock and ice avalanches, High Mountain Asia','32 kB','60 dated or undated entries; 40 since 2000','failures only','CC BY 4.0','https://doi.org/10.5281/zenodo.10458200','yes','file downloaded and opened','failure cases and base rate'],
['Li 2026 Langtang data','velocities, DSM, seismic matches, 4,775 HMA glacier units','2.2 MB','geometric screening list','1 failure plus unlabelled units','CC BY 4.0','https://doi.org/10.5281/zenodo.24216450','yes','files downloaded and opened','control pool'],
['Sah detection limits','code and derived S1/S2 data, Langtang and Ronti','2.2 MB','source and control discs','2 failures plus controls','CC BY 4.0','https://doi.org/10.5281/zenodo.22541071','yes','API record open','template for control design'],
['Ming & Du 2026','S1/S2 metrics, offsets, 22-glacier comparison','10 MB','control glaciers','1 failure plus controls','CC BY 4.0','https://doi.org/10.5281/zenodo.22717026','yes','API record open','template for control design'],
['Achoma time series (Lacroix)','PlanetScope displacement 2017-2020 and DEMs','808 MB','dated failure','1 failure','CC BY 4.0','https://doi.org/10.5281/zenodo.7866962','yes','API record open','forecast test case'],
['Baige time series','displacement series','5.6 MB','none stated','1 landslide','CC BY 4.0','https://doi.org/10.5281/zenodo.10605366','yes','API record open','forecast test case'],
['Desai community detection','InSAR data behind Phys. Rev. E 108 014901','46 MB','failed and creeping sites','not checked','CC0','https://doi.org/10.5061/dryad.41ns1rnjf','yes via Zenodo mirror 8019549','API record open','slow-to-fast case'],
['Nepal monsoon landslides (Burrows)','polygons with Sentinel-1 timing 2015, 2017-2019','0.3 MB','polygons and dates','failures only, rainfall','CC BY 4.0','https://doi.org/10.5281/zenodo.7970874','yes','API record open','timing tests; shallow slides only'],
['GDCLD','UAV, PlanetScope, Gaofen, Map World coseismic slides','26.3 GB','masks; 11,162 training and 4,459 validation tiles','post-event only','CC BY 4.0','https://doi.org/10.5281/zenodo.13612636','yes','API record open','post-event mapping, not warning'],
['Landslide4Sense','Sentinel-2 and terrain chips','3,799 training chips; repository 12 GB','masks','post-event only','not stated in the repository tags','https://huggingface.co/datasets/ibm-nasa-geospatial/Landslide4sense','yes (not gated)','page 200','post-event mapping, not warning'],
['COMET LiCSAR','Sentinel-1 interferograms; 24, 21 and 18 frames listed for tracks 19, 121, 85. Frames nearest the slope END EARLY: 019D_06217 at 2024-07-10, 121D_06267 at 2025-02-18, 085A_06253 at 2025-01-10','1,099, 2,537 and 1,267 pairs in those three frames','none','n/a','see COMET terms','https://gws-access.jasmin.ac.uk/public/nceo_geohazards/LiCSAR_products/','yes','directory listing 200','range-wide phase 2014-2024 without an account; nothing for 2026'],
['European Ground Motion Service','Sentinel-1 displacement points, Europe','continental','none','n/a','Copernicus terms','https://egms.land.copernicus.eu/','viewer page opens; download login not tested','page 200','controls in Europe; updated yearly'],
['OPERA DISP-S1','near-real-time Sentinel-1 displacement, North America','continental','none','n/a','NASA open data','https://search.asf.alaska.edu/','no: Earthdata login','file request returned 401; 0 granules at Tsangbu Ri','case-control in North America'],
['NISAR L2 GUNW and GOFF','L-band interferograms and pixel offsets','40 provisional + 10 validated-version GUNW granules at Tsangbu Ri in CMR','none','n/a','NASA open data','https://nisar.asf.earthdatacloud.nasa.gov/','no: Earthdata login','file request returned 401','range-wide L-band test'],
['Sentinel-1 RTC (Planetary Computer)','terrain-corrected backscatter','global','none','n/a','Copernicus terms','https://planetarycomputer.microsoft.com/api/stac/v1/collections/sentinel-1-rtc','yes (anonymous signing, per brief)','200','amplitude tests'],
['Sentinel-2 L2A (Earth Search)','surface reflectance','global','none','n/a','Copernicus terms','https://earth-search.aws.element84.com/v1/collections/sentinel-2-l2a','yes','200','optical offsets'],
['ITS_LIVE','glacier velocity cubes','global','none','n/a','not checked','https://its-live-data.s3.amazonaws.com/','yes','listing 200','fast ice controls'],
['Copernicus DEM GLO-30','elevation','global','none','n/a','Copernicus DEM licence','https://copernicus-dem-30m.s3.amazonaws.com/','yes','listing 200','geometry and shadow'],
['EarthScope FDSN','waveforms','global','none','n/a','per network','https://service.iris.edu/fdsnws/dataselect/1/','yes','200; event window came back from 3 of the 14 nearest listed stations','seismic replay'],
['GEOFON FDSN','waveforms','global','none','n/a','per network','https://geofon.gfz.de/fdsnws/station/1/','yes','200; station query lists one BHZ/HHZ station within 10 degrees (IO.EVN, 131 km), also listed by EarthScope','seismic replay'],
['Exotic Seismic Events Catalog (ESEC)','landslides and similar with waveforms','count not read','event types and volumes','failures only','not checked','https://data.earthscope.org/app/products/portal/esec','page yes; downloads not tested','page 200 (moved from ds.iris.edu)','seismic training labels'],
['USGS earthquake catalogue, type landslide','detected slides','62 events since 2000; 3 in 26-40N 68-105E since 2015','event type','failures only','public domain','https://earthquake.usgs.gov/fdsnws/event/1/query?eventtype=landslide&starttime=2000-01-01','yes','count query answered','seismic test labels'],
['AlphaEarth embeddings (Source Cooperative copy)','annual 64-band embeddings','very large','none','n/a','not checked','https://source.coop/tge-labs/aef','yes','page and listing 200','susceptibility only; use the prior year'],
['Prithvi-EO-2.0-300M','model weights','1.4 GB','n/a','n/a','Apache 2.0','https://huggingface.co/ibm-nasa-geospatial/Prithvi-EO-2.0-300M','yes (not gated)','200','post-event mapping'],
['TerraMind-1.0-base','model weights','1.5 GB','n/a','n/a','Apache 2.0','https://huggingface.co/ibm-esa-geospatial/TerraMind-1.0-base','yes (not gated)','200','post-event mapping'],
['Clay','model weights','15 GB repository','n/a','n/a','Apache 2.0','https://huggingface.co/made-with-clay/Clay','yes (not gated)','200','post-event mapping'],
['NASA Global Landslide Catalog','reported landslides','not checked','dates and places','failures only','not checked','https://catalog.data.gov/dataset/global-landslide-catalog-export','landing page yes','old data.nasa.gov address returned 404','rainfall slides, weak for large rock failures'],
['HMA landslide catalogue (NSIDC)','not reached','','','','','https://nsidc.org/data/hma_lc/versions/1','not reached','404 at the address tried','none until located']]
csv.writer(open('./work/out/datasets.csv','w',newline='',encoding='utf-8-sig')).writerows(D); assert len({len(r) for r in D})==1; print(len(D)-1)
O=[['system','country','sensors','threshold_or_trigger','lead_time_or_delay','false_alarms','cost','source','read_depth'],
['Norway, high-risk rock slopes (NVE)','Norway','GNSS, total station, extensometers, lasers, ground radar, borehole and seismic sensors','per-slope velocity classes; green, yellow, orange, red','rule: warning time never under 72 h, evacuation within 12 h','see Veslemannen','not found','https://veiledere.nve.no/fjellskred/overvaking/kontinuerlig-overvaking/','search extract'],
['Veslemannen 2014-2019','Norway','ground radar and others','velocity thresholds by sector, adjusted yearly','final red level 31 Aug 2019, collapse 5 Sep 2019','15 of 16 red alerts and evacuations had no collapse','not given','https://doi.org/10.1007/s10346-020-01609-x','full-text passages'],
['Brienz/Brinzauls 2023','Switzerland','total station, radar','30-, 15- and 7-day velocity thresholds from a creep law','warning 5 May (2-6 weeks), evacuation 8-12 May, collapse 15 Jun 2023','none reported for 2023; 62-week evacuation from Nov 2024','drainage tunnel about CHF 40 million (mitigation, not monitoring)','https://doi.org/10.1007/s10346-024-02380-z ; blue News 2026','full-text passages; search extract'],
['Blatten 2025','Switzerland','existing glacier monitoring, then interferometric radar and cameras','expert judgement; at least 17 m of rock movement reported in days','village cleared 19 May, collapse 28 May 2025','none reported','not found','https://doi.org/10.5194/egusphere-egu26-3801 ; Eos 2025','abstract; search extract'],
['Preonzo 2012','Switzerland','extensometers, total station','expert decision; inverse velocity','inverse velocity on 14 May pointed to 16 May; collapse 15 May','modelled chance of a needless evacuation on days 8-9 before: 0.35-0.37','about CHF 100,000 per evacuation day; CHF 300,000 for a replacement system (authors\' estimate)','https://doi.org/10.1007/s10346-015-0605-2','full-text passages'],
['Barry Arm','USA','ground radar up to every 10 min, cameras, seismic, infrasound, water level','Level 2 above 50 mm/day over a large area','tsunami message goal 5 min; wave at Whittier in under 15 min; radar analysed daily, not real time','not published','not stated','https://dggs.alaska.gov/hazards/download/Barry_Arm_Tech_Ops_Plan_external_2026-04-29.pdf','full-text passages'],
['Prince William Sound seismic prototype','USA','regional long-period seismic network','waveform coherence','about 3 min after onset; about 4 min from detection to notice in the later paper','28 detections since 2023, 7 confirmed by imagery; the rest unconfirmed, not shown false','not given','https://doi.org/10.1029/2025gl115911 ; https://doi.org/10.1029/2025jf008577','full-text passages'],
['Valle d\'Aosta, Tuscany, Veneto bulletins','Italy','Sentinel-1 every 12 days','trend change above a velocity threshold','days to weeks; screening, not alarm','Aosta: 2,724 of 3,324 anomalies noisy or undetermined','not found','https://doi.org/10.1016/j.jag.2021.102448','page read through a fetch summary'],
['Guizhou 2019 and Heifangtai','China','crack gauges, GNSS, rain gauges, adaptive sampling','rate, increment and tangent-angle thresholds','53 min (Guizhou); 14 slides warned since 2012','not reported in the abstracts','not found','https://doi.org/10.1007/s10346-019-01269-6 ; https://doi.org/10.1016/j.enggeo.2020.105817','abstract'],
['Sedongpu valley','China','geophones, water level, cameras, weather station','local geophone and water-level thresholds','after collapse; water-level message within a 10-min interval','not found in the passages read','described as low-cost geophones; no figure','https://doi.org/10.5194/nhess-23-3015-2023','full-text passages'],
['India after Chamoli','India','rainfall forecasts; one glacial-lake pilot','rainfall thresholds','48-h bulletins for 21 districts; not for rock-ice avalanches','not found','not found','PIB 2026; PTI Oct 2026','search extract'],
['Nepal, 26 Aug 2026','Nepal','river gauges, mobile alerts','river level','first public SMS 38-39 min after collapse','none (late)','not found','task brief; Kathmandu Post 2026','search extract']]
csv.writer(open('./work/out/operating_systems.csv','w',newline='',encoding='utf-8-sig')).writerows(O); assert len({len(r) for r in O})==1
