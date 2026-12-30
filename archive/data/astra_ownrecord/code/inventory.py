"""Selection and hashes only. Run in bundle with original packet at ../packet to rebuild."""
import csv,io,json,hashlib,zipfile,glob,re
from pathlib import Path
import pandas as pd
def sha(b):return hashlib.sha256(b).hexdigest()
rows=[]
def add(site,id,route,decision,why,source,b=b'',dates='',n='',stream=''):
 rows.append(dict(site=site,id=id,watching_or_selection=route,use=decision,reason=why,source=source,sha256=sha(b) if b else '',dates_or_relative_days=dates,rows=n,stream=stream))
watch={'Preonzo':'targeted crack network before failure, trigger undocumented','Veslemannen':'Mannen radar survey detected moving block 2014','Stampa':'instrumented before failure since 2013, failed sector selected in publication','Vajont':'reservoir filling raised concern, failure window selected','La Clapiere':'CETE distance surveys of active slide, original trigger unclear','Barry Arm':'retrospective satellite discovery in glacier retreat study'}
for i,x in enumerate(json.load(open('packet/series/index.json'))):
 name=x['id']; s=next(a for a in watch if name.startswith(a.lower().replace(' ','')))
 b=Path('../packet/series/'+name+'.csv').read_bytes()
 f=pd.read_csv(io.BytesIO(b));assert len(f)==x['n_points']
 use,why='out','irregular, mixed long intervals and unknown block identities'
 if s=='Preonzo':why='short overlapping clips from second deposit, avoid splicing, duplicate clocks or changed channels; use long paired daily file'
 if s=='Vajont':use,why='snapshot','irregular published velocities, no seasonal history'
 if s=='Stampa':use,why='snapshot','under two years, no splice across resets'
 if s=='Veslemannen':
  use,why=('daily','same named radar point each season') if name.split('_')[2] in ['01','03','06'] else ('snapshot','2019 only')
 if s=='La Clapiere':
  use,why=('coarse','native monthly speed or native quarterly displacements, separate panels') if i!=5 else ('out','shorter duplicate BM10')
 add(s,name,watch[s],use,why,x['source_doi_or_url'],b,f'{f.t_days.min()} to {f.t_days.max()}',len(f),'packet/series/'+name+'.csv')
for k in (1,2):
 b=Path('packet/preonzo_daily.csv').read_bytes()
 add('Preonzo',f'crack_{k}',watch['Preonzo'],'daily','paired ten-year series, one site','10.3929/ethz-b-000611239',b,'2002-05-30 to 2012-05-14',len(b.splitlines())-1,'packet/preonzo_daily.csv')
groups="""Breithorn|hazard monitoring of unstable slope|BH03 BH07 BH09 BH12
Gugla-Bielzug|debris source and catchment hazard, rock glacier|BH10 BH13
Murtel|long term permafrost research|COR1
Dirru|seasonal motion research, moving tongue|DI02 DI03 DI04 DI07 DI55 DI57
Distelhorn|two rock glacier fronts, research|DIS1 DIS2
Grabengufer|sagging and debris hazard above Randa|GG01 GG02 GG52 GG66 GG67
Gruben|long term rock glacier research|GRU1
Gugla|unstable terrain above Herbriggen|GU02 GU03 GU04
Jaegi|destabilised rock glacier front|JAE1
Largario|rock glacier debris source, climate comparison|LAR1 LAR2
Laengenschnee|historical surge, village protection|LS01 LS04 LS05 LS06 LS11 LS12
Matterhorn|steep rock near earlier 2003 fall|MH33 MH34 MH35 MH40 MH43
Muragl|photogrammetry and borehole field site|MUA1
Randa|instrumented lip of old slide|RA01 RA02 RA03
Ritigraben|research and nearby ski slopes|RIT1
Sattelspitz|instability near water supply|SA01 SATT
Schafberg|debris hazard and permafrost study|SCH1
Steintaelli|frontal slopes for seasonal research|ST02 ST05
Wisse Schijen|snow bridges, borehole comparison|WYS1
Controls|geodetic network|RAND HOGR RD01 RG01 RL01"""
z=zipfile.ZipFile('open/gnss_data_raw.zip')
files=[i for i in z.namelist() if i.endswith('rtklib__daily.csv')]
for line in groups.splitlines():
 site,why,names=line.split('|')
 for k in names.split():
  path=next(i for i in files if '/'+k+'_' in i);files.remove(path)
  b=z.read(path);d=pd.read_csv(io.BytesIO(b));dt=pd.to_datetime(d.time,utc=True)
  ok=site!='Controls' and (dt.max()-dt.min()).days>=1095
  add(site,k,'Swiss GNSS campaign, '+why,'daily' if ok else 'out','RTKLIB daily, >=3 years gross, split on instrument/reference' if ok else 'reference or <3 years','10.1594/PANGAEA.948334',b,str(dt.min().date())+' to '+str(dt.max().date()),len(d),path)
assert not files
e=pd.read_csv('packet/episodes.csv')
for _,a in e[e.outcome.isin(['fell','part fell']) & ~e.slope_id.isin(['PRE','VES','VA'])].iterrows():
 add(a['name'],a.episode_id,a.entry,'register','event only, no usable motion stream',a.source,dates=a.end)
for line in """Sechilienne, La Clapiere, Super-Sauze, Avignonet|OMIV research network|omiv french|503
NVE network|national high-risk watch|nve|reports, no consistent open daily file identified
Jettan and Gamanjunni|NVE monitored hazards|nird asp contents|NIRD index 503, no data retrieved
Stampa long radar|targeted hazard monitoring|stampa 260503 260577|data 403
Veslemannen full supplement|survey|spring|tunnel 403
USGS|agency monitoring|usgs|403
Piedmont ReFRoM|regional network|italian|tunnel 403
Recurrent transient responses|study, sampling unknown|recur|Zenodo 403, also rules out Zenodo Yutang, Portuguese Bend, Mud Creek leads
Zaoshuwa|instrumented case study, trigger unknown|md zaofile|403 challenge
Cleveland Corral|roadside monitoring|gps2|one year in deposit 10.5066/p91g78vn
SLUM|station name lead|geodesy|Nevada coordinates, not Colorado slide
Otztal glacier programme|flow surveys|pangaea|annual averages or scattered day values, no continuous 90-day resolution
Aletsch|glacier research|swiss|pressure not displacement
Mud Creek|failure-selected|mud2 dry drylist dry2|graph edge weights, not a tracked mass trajectory
Xinmo|failure-selected|xm|DEMs and seismic, not a time series
Aru|failure-selected|aru|no suitable hit
Swiss derived positions|same monitoring network|gnss|avoid hand-cleaned products and duplicate Bernese or annual exports, use raw daily RTKLIB only""".splitlines():
 s,w,k,r=line.split('|');add(s,k,w,'out',r,'access.txt by key')
pd.DataFrame(rows).to_csv('records.csv',index=False)
