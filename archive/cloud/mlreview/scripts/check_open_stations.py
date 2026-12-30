"""List open BHZ/HHZ stations within 10 degrees of Tsangbu Ri and test the 14 nearest for data at the collapse. Usage: python check_open_stations.py out.csv"""
import sys,io,urllib.request,numpy as np,pandas as pd
B='https://service.iris.edu/fdsnws/'
t=urllib.request.urlopen(B+'station/1/query?level=channel&format=text&latitude=28.288&longitude=85.527&maxradius=10&channel=BHZ,HHZ&starttime=2026-08-20&endtime=2026-08-28&includerestricted=false',timeout=90).read().decode()
d=pd.read_csv(io.StringIO(t),sep='|'); d.columns=[c.strip(' #') for c in d.columns]
d['km']=np.hypot((d.Latitude-28.288)*111.2,(d.Longitude-85.527)*111.2*np.cos(np.radians(28.3)))
d=d.drop_duplicates(['Network','Station']).sort_values('km').reset_index(drop=True); res=[]
for i,q in d.iterrows():
    if i>=14: res.append('not tested'); continue
    try: res.append(len(urllib.request.urlopen(f"{B}dataselect/1/query?net={q.Network}&sta={q.Station}&cha=BHZ,HHZ&start=2026-08-26T02:52:00&end=2026-08-26T02:56:00",timeout=60).read()))
    except Exception: res.append(0)
d['bytes_returned_event_window']=res
d[['Network','Station','Latitude','Longitude','km','bytes_returned_event_window']].to_csv(sys.argv[1],index=False)
