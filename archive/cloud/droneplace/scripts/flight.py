"""Payload, time, wind and flying days. Weather: Open-Meteo archive (ERA5 family), hourly; not a mountain station."""
import json, csv, os, numpy as np, pandas as pd, geo
R=geo.ROOT; S=json.load(open(f"{R}/settings.json"))["flight"]
rho=lambda h:1.225*(1-2.25577e-5*h)**4.2559
# ---- payload and time
D={"small: DJI Matrice 350 (type used in Iceland)":dict(empty=6.47,mtow=9.2,tref=42*60,mref=7.35,A=4*np.pi*(0.533/2)**2,want=2.0,limit={4000:7.4,5000:7.4,6000:7.2},src="R: maker's limits 7.4 kg to 5,000 m, 7.2 kg to 7,000 m with mountain propellers"),
   "small: DJI Matrice 400":dict(empty=9.74,mtow=15.8,tref=59*60,mref=10.7,A=4*np.pi*(0.635/2)**2,want=2.0,limit=None,src="estimate: take-off weight falls with the square root of air density, as the Matrice 350 limits do"),
   "heavy: DJI FlyCart 30":dict(empty=65.0,mtow=95.0,tref=18*60,mref=95.0,A=4*np.pi*(1.375/2)**2,want=15.0,limit={4000:80.,5000:80.,6000:80.},src="R: 15 kg flown 5,300 to 6,000 m on Everest 2024; not tested for more here"),}
rows=[]
for n,d in D.items():
    for h in (4000,5000,6000):
        r=rho(h)/1.225; mt=d["limit"][h] if d["limit"] else d["mtow"]*np.sqrt(r); pay=mt-d["empty"]; use=min(pay,d["want"]); m=d["empty"]+use
        t=d["tref"]*(d["mref"]/m)**1.5*np.sqrt(r)*S["cold_factor"]*(1-S["reserve"])/60
        T=m*9.81; vi=np.sqrt(T/(2*rho(h)*d["A"])); dj=np.sqrt(4*d["A"]/np.pi)/np.sqrt(2); v=lambda z:min(2*vi,6.2*2*vi*dj/z)
        rows.append(dict(drone=n,height_m=h,air_density=round(rho(h),3),payload_limit_kg=round(pay,2),carries_wanted=pay>=d["want"],wanted_kg=d["want"],usable_minutes=round(t,1),wind_limit_maker_ms=12,air_speed_below_10m=round(v(10),1),air_speed_below_20m=round(v(20),1),air_speed_below_40m=round(v(40),1),air_speed_below_60m=round(v(60),1),basis=d["src"]))
pd.DataFrame(rows).to_csv(f"{R}/tables/flight.csv",index=False); print(pd.DataFrame(rows).drop(columns="basis").to_string())
# ---- weather
lat,lon=geo.scar.centroid.y,geo.scar.centroid.x; fr=[]
for y in range(S["years"][0],S["years"][1]+1):
    p=geo.cached(f"om_{y}.json",f"https://archive-api.open-meteo.com/v1/archive?latitude={lat:.4f}&longitude={lon:.4f}&elevation=4800&start_date={y}-01-01&end_date={y}-12-31&hourly=temperature_2m,precipitation,cloud_cover_low,cloud_cover,wind_speed_10m,wind_gusts_10m,is_day,shortwave_radiation&wind_speed_unit=ms&timezone=Asia%2FKathmandu")
    fr.append(pd.DataFrame(json.load(open(p))["hourly"]))
w=pd.concat(fr); w["time"]=pd.to_datetime(w.time); w=w.set_index("time"); day=w.is_day==1
dry=(w.precipitation<S["precip_mm_h"])&(w.cloud_cover_low<S["lowcloud_pct"]); cold=w.temperature_2m>=S["tmin"]
G={"law (10 knots, dry, clear) and maker":day&dry&cold&(w.wind_speed_10m<=S["legal_wind_ms"])&(w.wind_gusts_10m<=S["maker_wind_ms"]),
   "law, but gusts also under 10 knots":day&dry&cold&(w.wind_gusts_10m<=S["legal_wind_ms"]),
   "maker's limit only (12 m/s, dry, clear)":day&dry&cold&(w.wind_gusts_10m<=S["maker_wind_ms"])}
sea={"Oct-Nov":(10,11),"Dec-Feb":(12,1,2),"Mar-May":(3,4,5),"Jun-Sep":(6,7,8,9)}
def flydays(ok): # days with >= n hours in a row
    n=S["hours_needed"]; run=ok.astype(int).rolling(n).sum()>=n; return run.groupby(run.index.date).any()
out=[]
for k,ok in G.items():
    f=flydays(ok); f.index=pd.to_datetime(f.index)
    for s,m in list(sea.items())+[("year",tuple(range(1,13)))]:
        g=f[f.index.month.isin(m)]; per=g.groupby((g.index+pd.Timedelta(days=31 if s=="Dec-Feb" else 0)).year).sum(); per=per.iloc[1:-1] if s=="Dec-Feb" else per
        nof=(~g).astype(int); gap=nof.groupby((nof!=nof.shift()).cumsum()).sum().max()
        out.append(dict(rule=k,season=s,days_in_season=round(len(g)/10),flying_days_mean=round(g.mean()*len(g)/10,1),worst_year=int(per.min()),best_year=int(per.max()),longest_wait_days=int(gap)))
o=pd.DataFrame(out); o.to_csv(f"{R}/tables/flying_days.csv",index=False); print(o.to_string())
d=w[day]; print("daylight medians by season: wind, gust, temp, low cloud");
for s,m in sea.items(): q=d[d.index.month.isin(m)]; print(s,q[["wind_speed_10m","wind_gusts_10m","temperature_2m","cloud_cover_low"]].median().round(1).tolist(),"rain/snow hours %",round(100*(q.precipitation>=.05).mean()))
h=G["law (10 knots, dry, clear) and maker"]; hh=h[h.index.month.isin((10,11))]; print("Oct-Nov share of flyable hours by clock hour",hh.groupby(hh.index.hour).mean().round(2).to_dict())
# ---- wind in the free air at flying height, 2022 to 2025
try:
    fr=[]
    for y in range(2022,2026):
        p=geo.cached(f"hf_{y}.json",f"https://historical-forecast-api.open-meteo.com/v1/forecast?latitude={lat:.4f}&longitude={lon:.4f}&start_date={y}-01-01&end_date={y}-12-31&hourly=wind_speed_600hPa,wind_speed_500hPa,geopotential_height_600hPa,geopotential_height_500hPa,is_day&wind_speed_unit=ms&timezone=Asia%2FKathmandu&models=gfs_seamless"); fr.append(pd.DataFrame(json.load(open(p))["hourly"]))
    q=pd.concat(fr); q["time"]=pd.to_datetime(q.time); q=q[q.is_day==1].dropna(); rr=[]
    for H in (4000,5000,6000):
        f=(H-q.geopotential_height_600hPa)/(q.geopotential_height_500hPa-q.geopotential_height_600hPa); v=(q.wind_speed_600hPa+f*(q.wind_speed_500hPa-q.wind_speed_600hPa)).clip(lower=0)
        for s,m in sea.items(): z=v[q.time.dt.month.isin(m)]; rr.append(dict(height_m=H,season=s,median_wind_ms=round(z.median(),1),share_under_12ms=round((z<=12).mean(),2),share_under_10_knots=round((z<=5.14).mean(),2)))
    pd.DataFrame(rr).to_csv(f"{R}/tables/wind_aloft.csv",index=False); print(pd.DataFrame(rr).to_string())
except Exception as e: print("wind aloft not available:",repr(e)[:200])
# ---- can a pilot obey the 300 m / 100 m rule?
P=geo.scar_points(400,seed=3); r0,c0=geo.rc(np.array([p[0] for p in P]),np.array([p[1] for p in P])); n=0; n2=0; kx=geo.tr.a*111320*np.cos(np.radians(28.29)); ky=abs(geo.tr.e)*geo.KY
from shapely.geometry import Point
for r,c in zip(r0,c0):
    ok=ok2=False
    for i in range(-10,11):
        for j in range(-13,14):
            if (i*ky)**2+(j*kx)**2<=300**2:
                x,y=geo.tr*(c+j+.5,r+i+.5)
                if not geo.scar.contains(Point(x,y)):
                    ok2=True
                    if geo.slope[r+i,c+j]<25: ok=True
        if ok: break
    n+=ok; n2+=ok2
print(f"scar points with ground flatter than 25 deg outside the scar within 300 m: {n/len(P):.2f}; any ground outside the scar within 300 m: {n2/len(P):.2f}")
json.dump(dict(pilot_stand_300m_flat=n/len(P),pilot_any_300m=n2/len(P)),open(f"{R}/tables/pilot_rule.json","w"))
