"""Relay sites, sky view, and power for four ways out (plus OneWeb)."""
import json, numpy as np, pandas as pd, geo
from shapely.geometry import Point
R=geo.ROOT; L=json.load(open(f"{R}/settings.json"))["links"]; B=geo.border(); km=lambda la,lo:B.distance(Point(*geo.UTM(lo,la)))/1000
P=geo.scar_points(25); cy,cx=geo.scar.centroid.y,geo.scar.centroid.x; kx=111320*np.cos(np.radians(cy))
print("border distance km: scar centre",round(km(cy,cx),2),"range over scar",round(min(km(*p) for p in P),2),round(max(km(*p) for p in P),2))
# relay candidates: 1 to 4 km away, flatter than 25 deg, not on ice is NOT checked, sees >= 80 % of 25 scar points
C=[]
for dy in np.arange(-4000,4001,150):
    for dx in np.arange(-4000,4001,150):
        q=(cy+dy/geo.KY,cx+dx/kx); D=np.hypot(dx,dy)
        if 1000<=D<=4000:
            r,c=geo.rc(*q)
            if geo.slope[r,c]<25 and geo.scar.distance(Point(q[1],q[0]))*1e5>500:
                s=np.mean([geo.los(q,p)[0] for p in P[:10]])
                if s>=0.8: s=np.mean([geo.los(q,p)[0] for p in P]); 
                if s>=0.8: C.append((q[0],q[1],float(geo.zat(*q)),D,s,km(*q)))
C=pd.DataFrame(C,columns="lat lon z dist sees border_km".split()); print("relay candidates",len(C),"of them > 5 km from border:",(C.border_km>5).sum(),"| below 4,200 m:",(C.z<4200).sum()); 
C["hor"]=[geo.horizon(a,b).mean() for a,b in zip(C.lat,C.lon)]; C.round(4).to_csv(f"{R}/tables/relay_candidates.csv",index=False)
pick=C.sort_values(["hor"]).head(3); low=C[C.z<C.z.quantile(.25)].sort_values("hor").head(1); print(pd.concat([pick,low]).round(3).to_string())
ts=np.arange(0,86400,60.); ir=geo.tle("iridium-NEXT"); ow=geo.tle("oneweb")
sl=np.vstack([geo.walker(53.05,550,72,22),geo.walker(53.2,540,72,22,raan0=2.5),geo.walker(70,570,36,20)])
def view(la,lo,name):
    h=geo.horizon(la,lo); z=float(geo.zat(la,lo)); o=dict(place=name,z=round(z),mean_horizon_deg=round(h.mean(),1))
    for nm,(az,el),e in (("iridium",geo.azel_tle(ir,la,lo,z,ts),8.2),("oneweb",geo.azel_tle(ow,la,lo,z,ts),20),("starlink_nominal",geo.azel_walker(sl,la,lo,z,ts),25)):
        n=geo.above(az,el,h,e).sum(0); up=n>0; g=(~up).astype(int); lg=0;c=0;wait=np.zeros(len(up));nx=np.inf
        for i in range(len(up)-1,-1,-1): nx=0 if up[i] else nx+1; wait[i]=nx
        o[nm+"_time_in_view"]=round(up.mean(),3); o[nm+"_mean_sats"]=round(n.mean(),1); o[nm+"_waits_over_2min"]=round((wait>2).mean(),3)
    for g in (64,75,83.5,90,98.5,105.5): az,el=geo.azel_geo(g,la,lo,z); o[f"fixed_{g}E"]=bool(geo.above(az,el,h,5)); o[f"elev_{g}E"]=round(el,1)
    return o
V=[view(a,b,f"relay high {i+1}") for i,(a,b) in enumerate(zip(pick.lat,pick.lon))]+[view(a,b,"relay low") for a,b in zip(low.lat,low.lon)]+[view(a,b,f"slope {i+1}") for i,(a,b) in enumerate(P)]
V=pd.DataFrame(V); V.to_csv(f"{R}/tables/sky_view.csv",index=False); print(V.head(4).T.to_string()); s=V[V.place.str.startswith("slope")]; print("slope points: medians"); print(s.select_dtypes("number").median().to_string()); print("slope points seeing fixed satellites:",{c:int(s[c].sum()) for c in s if c.startswith("fixed")},"of",len(s)); print("slope: iridium <=5% waits:",(s.iridium_waits_over_2min<=.05).sum(),"starlink:",(s.starlink_nominal_waits_over_2min<=.05).sum())
# radio slope -> relay
for D in (1,2.5,4): 
    f=868; fs=20*np.log10(D)+20*np.log10(f)+32.44; print(f"radio {D} km at 868 MHz: path loss {fs:.0f} dB, margin at SF9 (sens -123 dBm, 14 dBm out, 20 dB snow/wall loss): {14-fs-20+123:.0f} dB")
# sun: ERA5 radiation Dec-Feb, share of sky blocked by terrain as a crude cut
W=pd.concat([pd.DataFrame(json.load(open(f"{geo.CACHE}/om_{y}.json"))["hourly"]) for y in range(2016,2026)]); W["time"]=pd.to_datetime(W.time); W=W.set_index("time"); q=W.shortwave_radiation.resample("D").sum()/1000; win=q[q.index.month.isin((12,1,2))]; mon=q[q.index.month.isin((7,8))]
wk=q.rolling(7).mean(); print("sun kWh/m2/day flat: Dec-Feb median",win.median().round(2),"clear (75 %)",win.quantile(.75).round(2),"Jul-Aug median",mon.median().round(2),"darkest week in 10 years",wk.min().round(2),"on",wk.idxmin().date())
psh=win.quantile(.75)
# loads, MB a day
L1=5*8*50/1e6; L2=L1+24*.2; L3=L1+5*3*100*3*86400/2/1e6; print("data a day MB: few bytes",L1,"photo an hour",round(L2,2),"full waveforms",round(L3,1),"; waveform radio load per unit kbit/s",3*100*24/2/1000)
opt=[ # name, Wh a day for the link, carries L1,L2,L3, note
 ("Starlink Mini, always on",30*24,1,1,1,"25-40 W by its sheet, 30 W taken"),
 ("Starlink Mini, always on, top of range",40*24,1,1,1,"40 W"),
 ("Starlink Mini, once a day (10 min start at 60 W in cold + 5 min at 40 W)",10/60*60+5/60*40,1,1,1,"photos and waveforms wait up to a day; start reported 2-5 min, 10 min taken"),
 ("Starlink Mini, 4 times a day",4*(10/60*60+5/60*40),1,1,1,"delay up to 6 h"),
 ("Starlink Mini, only on alarm (1 alarm + 1 weekly test in the week)",2*(10/60*60+15/60*40)/7,1,0,1,"needs a second always-ready link to be trusted"),
 ("Fixed satellite, small messages (ST 6100 class)",8*(15/3600*8+90/3600*.7)+0.0012*24,1,0,0,"8 W sending, 0.7 W listening"),
 ("Fixed satellite, small messages, always listening",0.7*24+.3,1,0,0,"can be called from outside"),
 ("Iridium 9603, 8 messages a day",8*60/3600*0.8+8*40/3600*.2,1,0,0,"0.8 W while passing a message"),
 ("Iridium IMT (9704), photo an hour at 2 kbit/s",24*(200*8/2)/3600*2.5+.06*24,1,1,0,"rate is a guess; 100 kB per message"),
 ("Mobile network (4G), 8 sessions a day",8*3/60*3,1,1,0,"3 W for 3 min"),
 ("Mobile network, photo an hour",24*2/60*3+.02*24,1,1,1,"waveforms if signal is good: +2 Wh"),
 ("OneWeb terminal, always on",130*24,1,1,1,"130 W typical")]
rows=[]
for n,wh,a,b,c,note in opt:
    d=wh+L["base_Wh_day"]; E=7*d/(L["dod"]*L["cold"]); pv=(d+7*d/L["refill_days"])/(psh*L["pv_eff"]); rows.append(dict(option=n,link_Wh_day=round(wh,1),with_relay_Wh_day=round(d,1),battery_Wh=round(E),battery_kg=round(E/L["Wh_per_kg_LFP"],1),battery_usd=round(E*L["usd_per_Wh"]),panel_W=round(pv),few_bytes=bool(a),photo_hour=bool(b),waveforms=bool(c),note=note))
T=pd.DataFrame(rows); T.to_csv(f"{R}/tables/link_power.csv",index=False); print(T.drop(columns="note").to_string())
