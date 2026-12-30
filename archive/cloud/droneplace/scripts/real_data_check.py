"""Check added after the freeze, not used for the verdict: the frozen movement tests (30 mm fast, 40 mm slow, two agreeing stations) run on real daily
positions of Swiss mountain stations. Daily data cannot test the 24 h mark. Input: CSV from data.permasense.ch (see README)."""
import pandas as pd, numpy as np, sys, io
C,OUT=sys.argv[1],sys.argv[2]
def load(vs):
    L=open(f"{C}/{vs}.csv").read().split("\n"); h=[l for l in L if l.startswith("#position")][0][1:]
    d=pd.read_csv(io.StringIO("\n".join([h]+[l for l in L if l and l[0]!="#"])),na_values="null",low_memory=False)
    d["day"]=pd.to_datetime(pd.to_numeric(d.generation_time,errors="coerce"),unit="ms").dt.floor("D")
    return d.dropna(subset=["day","e"]).sort_values(["label","day","processing_time","version"]).drop_duplicates(["label","day"],keep="last")
A=pd.concat([load("matterhorn_gps_differential__batch__daily"),load("dirruhorn_gps_differential__batch__daily")])
def flags(lab,T=30,Ts=40):
    g=A[A.label==lab].set_index("day")[["e","n"]].sort_index().asfreq("D")*1000
    m=lambda a,b: pd.concat([g.shift(k) for k in range(a,b)],keys=range(a,b)).groupby(level=1).median()
    x2,x1=m(1,5),m(5,9); ex=g-(x2+(x2-x1)*2.5/4); ob=g-m(7,10); f=(np.hypot(ex.e,ex.n)>=T)|(np.hypot(ob.e,ob.n)>=Ts); v=ex.where(np.hypot(ex.e,ex.n)>=T,ob)
    return f,v,g.e.notna().sum()/365.25
groups={"Matterhorn ridge (still)":["MH33","MH34","MH35","MH40"],"Randa wall (still)":["RA01","RA02","RA03"],"slow stations, Dirruhorn area":["BH03","BH07","BH09","BH12","GU02","GU03","GU04","LS01","LS04","LS12","RL01"],"moving landforms (0.5-2 cm/day)":["BH10","BH13","DI03","DI04","DI07","DI57"]}
rows=[]
for name,L in groups.items():
    F={l:flags(l) for l in L}; yr=sum(f[2] for f in F.values())
    ev=lambda s: int((s&~s.rolling(7,min_periods=1).max().shift(1).fillna(0).astype(bool)).sum())
    one=sum(ev(f[0]) for f in F.values()); D=pd.concat({l:f[0] for l,f in F.items()},axis=1).fillna(False).astype(bool); call=pd.Series(False,index=D.index)
    for t in D.index[D.sum(axis=1)>=2]:
        V=[F[l][1].loc[t].values for l in L if D.loc[t,l]]
        for i in range(len(V)):
            for j in range(i+1,len(V)):
                a,b=V[i],V[j]; na,nb=np.hypot(*a),np.hypot(*b)
                if na>0 and nb>0 and a@b/(na*nb)>.7071 and max(na,nb)<=3*min(na,nb): call[t]=True
    span=D.shape[0]/365.25; rows.append(dict(group=name,stations=len(L),station_years=round(yr,1),single_flags_per_station_year=round(one/yr,2),calls_two_agree=ev(call),group_years=round(span,1),calls_per_year=round(ev(call)/span,2)))
r=pd.DataFrame(rows); r.to_csv(OUT,index=False); print(r.to_string())
