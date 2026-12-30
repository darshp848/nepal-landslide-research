"""Inputs measured before FREEZE 2: GNSS noise, jumps and gaps of Swiss mountain stations; satellite geometry behind the Langtang wall; border distance.
Tidied copy of the interactive cells that produced the values in settings.json. Usage: python derive_inputs.py CACHE_FOLDER (downloads about 25 MB on first use)."""
import sys, os, io, urllib.request, warnings, numpy as np, pandas as pd, geo
warnings.simplefilter("ignore"); C=sys.argv[1]
def load(vs):
    p=f"{C}/{vs}.csv"
    if not os.path.exists(p):
        out=[]
        for y in range(2012,2023):
            u=f"http://data.permasense.ch/multidata?nb=ALL&vs%5B0%5D={vs}&field%5B0%5D=ALL&from=01/01/{y}+00:00:00&to=31/12/{y}+23:59:59&time_format=iso&reference=false&download_format=csv"
            out.append(urllib.request.urlopen(u,timeout=120).read().decode("utf8","replace"))
        open(p,"w").write("\n".join(out))
    L=open(p).read().split("\n"); h=[l for l in L if l.startswith("#position")][0][1:]
    d=pd.read_csv(io.StringIO("\n".join([h]+[l for l in L if l and l[0]!="#"])),na_values="null",low_memory=False)
    d["day"]=pd.to_datetime(pd.to_numeric(d.generation_time,errors="coerce"),unit="ms").dt.floor("D")
    return d.dropna(subset=["day","e"]).sort_values(["label","day","processing_time","version"]).drop_duplicates(["label","day"],keep="last")
A=pd.concat([load("matterhorn_gps_differential__batch__daily"),load("dirruhorn_gps_differential__batch__daily")]); rows=[]; rng=np.random.default_rng(1)
G={l:A[A.label==l].set_index("day")[["e","n","h"]].sort_index().asfreq("D")*1000 for l in A.label.unique() if (A.label==l).sum()>=300}
for l,g in G.items():
    r={}
    for c in "en":
        X=np.column_stack([g[c].shift(k).values for k in range(-7,8) if k]); r[c]=np.where(np.isfinite(X).sum(1)>=6,g[c].values-np.nanmedian(X,axis=1),np.nan)
    h=np.hypot(r["e"],r["n"]); h=h[np.isfinite(h)]; sd=[]
    for c in "en": x=r[c][np.isfinite(r[c])]; x=x+rng.uniform(-.5,.5,len(x)); q=np.percentile(x,[2.5,97.5]); sd.append((q[1]-q[0])/3.92)
    v=np.nanmedian(np.hypot(g.e.diff(30),g.n.diff(30)))/30; have=g.e.notna(); m=~have; run=(m!=m.shift()).cumsum(); gaps=[len(x) for _,x in m.groupby(run) if x.iloc[0]]
    a=g[["e","n"]]; pre=a.rolling(5,min_periods=3).median(); post=a[::-1].rolling(5,min_periods=3).median()[::-1].shift(-1); J=post-pre-(pre-pre.shift(10))/10*5; J=np.hypot(J.e,J.n); ev=[]
    for t in J[J>50].index:
        if not ev or (t-ev[-1]).days>10: ev.append(t)
    rows.append(dict(station=l,years=round(have.sum()/365.25,2),speed_mm_day=round(v,2),sd_east_mm=round(sd[0],2),sd_north_mm=round(sd[1],2),pct_days_off_10mm=round(100*(h>10).mean(),2),days_present_pct=round(100*have.mean(),1),winter_present_pct=round(100*have[have.index.month.isin([12,1,2,3,4])].mean(),1),mean_gap_days=round(np.mean(gaps),1) if gaps else 0,jump_dates=" ".join(str(t.date()) for t in ev)))
T=pd.DataFrame(rows).sort_values("station"); T.to_csv(f"{geo.ROOT}/tables/gnss_noise_swiss_stations.csv",index=False); S=T[T.speed_mm_day<1]
print("stations",len(T),"| median present, year and winter:",T.days_present_pct.median(),T.winter_present_pct.median(),"| slow stations",len(S),"station-years",round(S.years.sum(),1)); print(S[S.jump_dates!=""][["station","jump_dates"]].to_string())
q=T[T.station.isin(["MH33","MH34","MH35","MH40","RA01","RA02","RA03","RD01","RG01","WYS1","GU03","LS04","LS01","BH07","BH09","BH12","ST02"])]; print("17 still stations: median sd east, north mm",q.sd_east_mm.median(),q.sd_north_mm.median(),"| % of days off > 10 mm, median and worst",q.pct_days_off_10mm.median(),q.pct_days_off_10mm.max())
GN=[geo.walker(55,20180,6,5),geo.walker(56,23222,3,8),geo.walker(55,21528,3,8,40),geo.walker(64.8,19130,3,8,20)]; W=np.vstack(GN); gl=np.concatenate([np.full(len(x),i) for i,x in enumerate(GN)]); sec=np.arange(96)*900
def hdop(la,lo,h):
    az,el=geo.azel_walker(W,la,lo,float(geo.zat(la,lo)),sec); V=geo.above(az,el,h,10); o=[]
    for k in range(96):
        m=V[:,k]; a,e=np.radians(az[m,k]),np.radians(el[m,k]); M=np.column_stack([np.cos(e)*np.sin(a),np.cos(e)*np.cos(a),np.sin(e)]+[(gl[m]==i).astype(float) for i in range(4) if (gl[m]==i).any()]); Q=np.linalg.inv(M.T@M); o.append(np.sqrt(Q[0,0]+Q[1,1]))
    return np.median(o)
P=geo.scar_points(25); c=geo.scar.centroid; f=hdop(c.y,c.x,np.zeros(180)); x=[hdop(a,b,geo.horizon(a,b,h=1.5))/f for a,b in P]; print("satellite geometry worse than flat ground by",round(np.median(x),2),"range",round(min(x),2),round(max(x),2))
