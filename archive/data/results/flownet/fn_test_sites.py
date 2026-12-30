
"""Step 7. T6: what each network would have given on the two 2026 events (reported times); site tables; flood-height checks."""
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd, pickle, pyarrow.parquet as pq, zipfile, shapely; from fn_model import *; from scipy.spatial import cKDTree
C,D,OUT=sys.argv[1:4]; g=Grid(C); s={v:pickle.load(open(f"{C}/site_{v}.pkl","rb")) for v in "AB"}; inv=Transformer.from_crs(32645,4326,always_xy=True)
def ll(n): X,Y=g.T*(g.rep[n]%g.w+.5,g.rep[n]//g.w+.5); return inv.transform(X,Y)
# place names
d=pq.read_table(D+"/ov_division.parquet").to_pandas(); d=d[d.subtype.isin(["locality","neighborhood","macrohood"])]; pn=[]; px=[]
for a,b,c in zip(d.names,d.geometry,d.country):
    if a is None: continue
    nm=a["primary"]; co=dict(a["common"] or []) if a.get("common") is not None else {}; nm=co.get("en",nm)
    if any(ord(ch)>0x24F for ch in nm): continue
    p=shapely.from_wkb(b); pn.append(nm); px.append((p.x,p.y))
z=zipfile.ZipFile(D+"/geonames_NP.zip"); q=pd.read_csv(z.open("NP.txt"),sep="\t",header=None,low_memory=False); q=q[q[6]=="P"]; pn+=q[1].tolist(); px+=list(zip(q[5],q[4]))
import unicodedata; pn=["".join(c for c in unicodedata.normalize("NFKD",x) if ord(c)<128) for x in pn]
px=np.array(px); PX=np.column_stack(g.tr.transform(px[:,0],px[:,1])); kt=cKDTree(PX)
def name(n):
    X,Y=g.T*(g.rep[n]%g.w+.5,g.rep[n]//g.w+.5); r,i=kt.query([X,Y]); return pn[i],r/1000
rows=[]
for v in "AB":
    x=s[v]; c=x["cand"]
    for lab,S in (("main score",x["S"]),("near people (within 60 min)",x["Sn"]),("near people, with distant seismic",x["Sns"])):
        for k,j in enumerate(S,1):
            n=c[j]; lo,la=ll(n); nm,r=name(n); rows.append(dict(valley={"A":"Bhote Koshi / Trishuli","B":"Budhi Gandaki"}[v],list=lab,order=k,lat=round(la,2),lon=round(lo,2),nearest_place=nm,km_to_place=round(r,1),river_height_m=round(float(g.bed[g.rep[n]])),drained_km2=round(float(g.acc[g.rep[n]]*9e-4)),country="Nepal" if g.NP.ravel()[g.rep[n]] else "China",share_of_test_collapses_passing_pct=round(100*x["hit"][n]/x["NTE"],1)))
T=pd.DataFrame(rows); T.to_csv(OUT+"/flownet_sites.csv",index=False); print(T[T.order<=10].drop(columns=["valley"]).to_string())
sr=[]
for v in "AB":
    x=s[v]
    for k,j in enumerate(x["SI"][:20],1): n=x["cand"][j]; lo,la=ll(n); nm,r=name(n); sr.append(dict(valley=v,order=k,lat=round(la,2),lon=round(lo,2),nearest_place=nm,km_to_place=round(r,1),cumulative_people_minutes_pct=round(x["sc"][k-1],1)))
pd.DataFrame(sr).to_csv(OUT+"/flownet_siren_reaches.csv",index=False); print(pd.DataFrame(sr).to_string())
# T6
EV={"26 Aug 2026":dict(v="A",src=(85.527,28.288),km=[0,22.9,25.1,37.8,70.3,88.2,106.6,208.2],t=[0,7.7,12,18,48,88,108,358],V=1e8,names=["","Rasuwagadhi (border port)","Timure","Syabrubesi","Betrawati","Devighat","Galchhi","Devghat"]),
    "11 Oct 2026":dict(v="B",src=(84.9345,28.5336),km=[0,8.7,25.2,68.2],t=[0,3,12,127],V=1.1e7,names=["","","Salleri","Arughat"])}
out=[]
for e,E in EV.items():
    x=s[E["v"]]; cand=x["cand"]; P=path(g.down,g.cell(*E["src"])); dd=np.concatenate([[0],np.cumsum(np.hypot(np.diff(P//g.w),np.diff(P%g.w))*30)])/1000; nd=g.node[P]
    km={int(n):dd[np.flatnonzero(nd==n)].mean() for n in np.unique(nd[nd>=0])}; tt=lambda k:np.interp(k,E["km"],E["t"])
    def alarm(sites):
        a=[tt(max(km[int(cand[j])]-1,0))+1 for j in sites if int(cand[j]) in km]; return min(a) if a else np.inf
    def rs(n,k): r=x["RU"][n]; return r[k] if isinstance(r,dict) else r[:k]
    dk=np.hypot(*(np.array(g.tr.transform(*E["src"]))-np.array(g.tr.transform(85.279,27.80))))/1000; sei=3+dk/3.5/60 if dk<=100*np.sqrt(E["V"]/27e6) else np.inf
    nets={"5 posts, main score":x["S"][:5],"10 posts, main score":x["S"][:10],"5 posts, near people":x["Sn"][:5],"10 posts, near people":x["Sn"][:10]}
    for r in x["RU"]: nets["5 posts, "+r]=rs(r,5); nets["10 posts, "+r]=rs(r,10)
    A={k:alarm(z_) for k,z_ in nets.items()}; A["distant seismic only (Kakani, %.0f km)"%dk]=sei; A["distant seismic + 5 posts"]=min(sei,alarm(x["Sns"][:5]))
    if e=="26 Aug 2026": A["actual first SMS"]=38.5
    else: A["actual Facebook warning"]=36.
    for k,a in A.items():
        row=dict(event=e,network=k,alarm_min=a)
        for nm,t in zip(E["names"],E["t"]):
            if nm: row[nm]=max(t-a-(0 if "actual" in k else 2),0) if np.isfinite(a) else 0
        out.append(row)
    pf=x["perfect_minutes"]; rng=np.random.default_rng(1); y=simulate(g,np.full(500,g.cell(*E["src"])),np.full(500,E["V"]),rng,fix=dict(mob=np.ones(500,bool))); ex=np.median([z_["pop"].sum() for z_ in y]); print(e,"median modelled people in the flood",round(ex),"= above",round(100*(x["expo"]<ex).mean()),"% of simulated collapses; volume above",round(100*(x["te_v"]<E["V"]).mean()),"%; Kakani distance",round(dk))
o=pd.DataFrame(out).round(1); o.to_csv(OUT+"/flownet_T6_2026_events.csv",index=False); print(o[o.event=="26 Aug 2026"].dropna(axis=1,how="all").to_string()); print(o[o.event!="26 Aug 2026"].dropna(axis=1,how="all").to_string())
# flood height against the gauges
rng=np.random.default_rng(3); y=simulate(g,np.full(1000,g.cell(85.527,28.288)),rng.uniform(78e6,132e6,1000),rng,fix=dict(mob=np.ones(1000,bool),q0=np.exp(rng.uniform(np.log(.05),np.log(.12),1000)))); hr=[]
for nm,(lo,la),ob in (("Galchhi",(85.003,27.796),"8.5-9 m rise"),("Devghat",(84.43,27.742),"peak stage 6.57 m, 5850 m3/s")):
    h=[];Q=[]
    for x in y: j=int(np.argmin(abs(x["d"]/1000-dict(Galchhi=106.6,Devghat=208.2)[nm]))); n=x["n"][j]; b=np.interp(.08*g.acc[g.rep[n]]*9e-4/3,g.area[n],np.arange(NH)); h.append(x["h"][j]-b); Q.append(x["Q"][j])
    hr.append(dict(place=nm,reported=ob,rise_5=np.percentile(h,5),rise_median=np.median(h),rise_95=np.percentile(h,95),extra_flow_median=np.median(Q),extra_flow_5=np.percentile(Q,5),extra_flow_95=np.percentile(Q,95)))
print(pd.DataFrame(hr).round(1).to_string()); pd.DataFrame(hr).round(1).to_csv(OUT+"/flownet_flood_height_check.csv",index=False)
