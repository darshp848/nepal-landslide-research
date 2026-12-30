"""Optional: supply the crack aperture xlsx as argv[1]. Output the two daily series in evidence/."""
import openpyxl,datetime as dt,pandas as pd,sys,pathlib
ws=openpyxl.load_workbook(open(sys.argv[1],'rb'),read_only=True,data_only=True).worksheets[0]
rows=[(r[0],r[6],r[8]) for r in ws.values if isinstance(r[0],dt.datetime)]
x=pd.DataFrame(rows,columns=['date','crack_1','crack_2']).set_index('date').apply(pd.to_numeric,errors='coerce')
x=x.sort_index().loc['2002-05-30':'2012-05-14'].resample('D').median()
x.to_csv(pathlib.Path(__file__).resolve().parents[1]/'evidence/preonzo_daily.csv',float_format='%.4f')
