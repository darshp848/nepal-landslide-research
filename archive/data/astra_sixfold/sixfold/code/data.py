from pathlib import Path
import os
RAW=os.environ.get("REBUILD","0")=="1"
import pandas as pd,numpy as np,io,zipfile,json,hashlib
if RAW:import libarchive,netCDF4 as nc
C=Path('cache'); O=Path(__file__).resolve().parents[1]; P=Path('packet/earlier')
def verify():
 for a in (O/'freeze.sha256').read_text().splitlines():
  h,f=a.split();assert hashlib.sha256((O/f).read_bytes()).hexdigest()==h
 if not RAW:return
 for a in (O/'inputs.sha256').read_text().splitlines():
  h,f=a.split()
  if 'packet_sixfold' in f:f=next(Path('attachments').rglob('packet_sixfold.zip'))
  assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h
verify()
S=pd.read_csv(O/'selection.tsv',sep='\t',keep_default_na=False).set_index('place')
R=pd.read_csv(P/'records.csv',keep_default_na=False) if RAW else None
idx=json.load(open(P/'packet/series/index.json')) if RAW else None
if not RAW:S=pd.read_csv(O/'metadata.csv',index_col=0,keep_default_na=False)
def load(k):
 return pd.read_csv(C/(k+'.csv'),index_col=0,parse_dates=True)
def date(s):
 return pd.Timestamp(s) if len(s)==10 else pd.NaT
def root(k):
 for r in ['Preonzo','Grabengufer','Veslemannen','Puigcercos']:
  if k.startswith(r):return r
 return k
def books():
 z=zipfile.ZipFile(C/'52.zip')
 for f in z.namelist():
  if f.endswith('data.xlsx'):yield f.split('/')[-2]
def getall():
 out={}
 if not RAW:
  with np.load(O/'tracks.npz',allow_pickle=False) as b:
   for i,(k,s,m,h,r) in enumerate(json.loads((O/'tracks.json').read_text())):
    j=str(i);t=pd.DatetimeIndex(b[j+'t'])
    out.setdefault(k,{})[s]=dict(x=pd.DataFrame(b[j+'x'],index=t),mode=m,step=h,res=r,err=pd.Series(b[j+'e'],index=t) if j+'e' in b else None)
  return out
 def add(k,x,mode='daily',step=None,res=None,name=None,fac=None,err=None):
  r=S.loc[k]
  e=date(r.event_or_end)
  if isinstance(x,pd.Series):x=x.to_frame()
  if pd.notna(e):x=x[x.index<e]
  x=x.groupby(x.index.normalize()).median().dropna(how='all').sort_index()
  if x.empty:return
  s=out.setdefault(k,{})
  s[str(name if name is not None else x.columns[0])]=dict(x=x*(r.to_mm if fac is None else fac),mode=mode,step=step or r.step,res=res or r.resolution_mm,err=err)
 for k in books():
  r=root(k)
  if S.loc[r].panel in ('short','sparse') or r=='Preonzo' or (r=='Veslemannen' and k!='Veslemannen_2019') or k.endswith('_inclinometer'):continue
  d=load(k)
  for c in d:add(r,d[c],'daily' if S.loc[r].step==1 else 'coarse')
 for i in range(45,52):
  a=pd.read_csv(P/'packet/series'/(idx[i]['id']+'.csv'))
  a.index=pd.Timestamp('2023-06-30 23:00')+pd.to_timedelta(np.rint(a.t_days*1440),unit='m')
  add('Stampa',a.value,'mix' if i<51 else 'daily',5 if i<51 else 1,1 if i<51 else .1,idx[i]['id'][11:-13])
 z=zipfile.ZipFile(C/'nj.zip')
 n=nc.Dataset('site',memory=z.read(next(k for k in z.namelist() if k.endswith('.nc'))))
 i,j=[np.abs(n[k][:]-p).argmin() for k,p in zip(['lat','lon'],[5.7330,10.8897])]
 add('Njintout',pd.Series(n['displacement'][:,i,j].filled(np.nan),index=pd.Timestamp('2024-06-30')+pd.to_timedelta(n['date'][:],unit='D'),name='LOS'),'abs')
 n.close()
 p=pd.read_csv(P/'packet/preonzo_daily.csv',index_col=0,parse_dates=True)
 for c in p:add('Preonzo',p[c])
 z=zipfile.ZipFile(C/'us.zip')
 for k,s in zip(['CarmelKnoll','ClevelandCorral','JohnsonCreek'],['carmelknoll','cleveland_middle','johnsoncreek']):
  add(k,pd.read_csv(z.open('data/processed/'+s+'_daily.csv'),index_col=0,parse_dates=True).disp_cm)
 p=pd.read_csv(C/'grad.csv',skiprows=8,sep=';',index_col=0,parse_dates=True)
 for j in (1,3):add('Gradenbach',p.loc[p.registration==j,'distance'],name='reg'+str(j))
 with libarchive.file_reader(str(C/'yut.rar')) as ar:
  for f in ar:
   if f.pathname.endswith('.csv'):
    d=pd.read_csv(io.BytesIO(b''.join(f.get_blocks())),index_col=0,parse_dates=True)
    add('Yutang',d.displacement_XY,name=Path(f.pathname).stem)
 z=zipfile.ZipFile(P/'open/gnss_data_raw.zip')
 for r in R[((R.use=='daily')|(R.site=='Gugla'))&R.stream.str.contains('rtklib')].itertuples():
  k=r.site
  if k=='Grabengufer' or (k=='Laengenschnee' and r.id!='LS11'):continue
  S.loc[k]=['2020-10-03' if k=='Laengenschnee' else '-','rock/ice','NA',1,5,1,'O','local' if k=='Laengenschnee' else 'screened' if k=='Gugla' else 'old_control']
  d=pd.read_csv(z.open(r.stream));d.index=pd.to_datetime(d.time.str[:10])
  ids=d[['position','device_type','reference_label']]
  for j,b in d.groupby(ids.ne(ids.shift()).any(axis=1).cumsum()):
   x=(b[['e','n']]*1000).round(3)
   x.loc[~(b.sd_e.between(0,.010)&b.sd_n.between(0,.010))]=np.nan
   add(k,x.replace([np.inf,-np.inf],np.nan),'vector',name=r.id+'_'+str(j))
 z=zipfile.ZipFile(C/'pl.zip')
 for f in z.namelist():
  if not f.endswith('.csv'):continue
  s=Path(f).stem[3:];k=s.rsplit('_',1)[0] if s.startswith(('A_Neuve','Greuvettaz')) else s
  S.loc[k]=['-','ice','NA',1000/365.25,10.9*1000/365.25,30,'O','unlinked' if k in ['Planpincieux','Grandes_Jorasses'] else 'glacier']
  a=pd.read_csv(z.open(f),index_col=0,parse_dates=True);a.index+=pd.offsets.MonthEnd()
  if S.loc[k].panel!='unlinked':add(k,a.RawVel,'velocity',name=s,err=a.Err*1000/365.25)
 return out
if __name__=='__main__':
 D=getall()
 for k,d in D.items():print(k,len(d),min(x['x'].index.min() for x in d.values()).date(),max(x['x'].index.max() for x in d.values()).date())
 print(set(S.index)-set(D))
