import pandas as pd,numpy as np,zipfile,io,openpyxl,pathlib
def extract():
 z=zipfile.ZipFile('cache/52.zip')
 for f in z.namelist():
  if not f.endswith('.xlsx'):continue
  k=f.split('/')[-2]
  w=openpyxl.load_workbook(io.BytesIO(z.read(f)),read_only=True,data_only=True)
  r=w.active.values;h=next(r)
  a=pd.DataFrame([x for x in r if x[0] is not None],columns=h).dropna(how='all',axis=1)
  a=a.loc[:,a.columns.notna()]
  a.Time=pd.to_datetime(a.Time,errors='coerce')
  a=a.set_index('Time').sort_index().apply(pd.to_numeric,errors='coerce')
  a=a[a.index.notna()].dropna(how='all')
  a.to_csv('cache/'+k+'.csv')
  for c in a:
   v=a[c].dropna()
   if len(v)==0:continue
   print(k,c,len(v),v.index.min().date(),v.index.max().date(),round(np.median(np.diff(v.index)/pd.Timedelta(1,'d')),2),round(v.min(),4),round(v.max(),4),flush=True)
if __name__=='__main__':extract()
