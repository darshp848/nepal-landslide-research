"""List GEOFON's own BHZ/HHZ stations within 10 degrees of Tsangbu Ri, kept apart from EarthScope's list."""
import io,urllib.request,pandas as pd
u='https://geofon.gfz.de/fdsnws/station/1/query?level=channel&format=text&latitude=28.288&longitude=85.527&maxradius=10&channel=BHZ,HHZ&starttime=2026-08-20&endtime=2026-08-28'
r=urllib.request.urlopen(u,timeout=90).read().decode()
d=pd.read_csv(io.StringIO(r),sep='|') if r else pd.DataFrame()
print(d.iloc[:,:6].to_string())
