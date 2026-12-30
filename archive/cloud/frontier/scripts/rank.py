# Ranking of the surviving ideas. Usage: python rank.py CACHE_DIR OUT_DIR   (cache holds river.npz and pop_con.tif from t3_river.py)
import sys,numpy as np,pandas as pd,rasterio
from rasterio.windows import from_bounds
from scipy.spatial import cKDTree
C,OUT=sys.argv[1:3]
r=np.load(C+'/river.npz'); lat,lon,km,z,dem=r['lat'],r['lon'],r['km'],r['z'],r['dem']; L,Tt,res=84.35,28.40,1/1200.
zc=np.minimum.accumulate(z); tree=cKDTree(np.c_[lat*111.2,lon*98.3])
with rasterio.open(C+'/pop_con.tif') as s:
    w=from_bounds(84.36,27.63,85.6,28.39,s.transform).round_offsets().round_lengths(); p=s.read(1,window=w).astype(float); t=s.window_transform(w); nd=s.nodata
p[(p==nd)|(p<0)|~np.isfinite(p)]=0; i,j=np.nonzero(p>0); lo=t.c+(j+.5)*t.a; la=t.f+(i+.5)*t.e
d,q=tree.query(np.c_[la*111.2,lo*98.3]); h=dem[((Tt-la)/res).astype(int),((lo-L)/res).astype(int)]-zc[q]
k=(d<=1)&(h<=20)&(km[q]<=207.3); P=p[i,j][k]; T=np.interp(km[q][k],[0,22.5,25.5,37.6,69.4,87.5,105.7,207.3],[0,7.7,12,18,48,88,108,358]); KM=km[q][k]
CAP=30; BASE=38.8                                             # minutes beyond 30 add little; the SMS of 26 Aug
lead=lambda a:np.clip(T-a,0,CAP)
def gain(a): return float((P*(lead(a)-lead(BASE))).sum())    # person-minutes against 26 Aug, residents within 1 km and 20 m of the river
near=float((P*np.where(KM<=69.4,np.clip(np.minimum(T,2.0)-lead(BASE),0,None),0)).sum())   # own ears and feet: 2 min, first 69 km only
# id, name, minutes after collapse, share of glacier-fed rivers it could serve, chance of working low/mid/high (judgement), weeks to a first real test, US$
A=[(4,'Desk rule: seismic desk phones flood desk',10,1,.30,.50,.70,4,0),
   (1,'Seismic "not a quake" alarm',4,1,.20,.40,.60,6,500),
   (3,'Two keys: seismic flag, then first silent gauge',12.8,.5,.35,.55,.75,8,500),
   (2,'Two silent gauges',22.8,.5,.40,.60,.80,4,0),
   (19,'Machine may send, human cancels',22.8,1,.15,.30,.50,12,0),
   (29,'Speeding-up small quakes at one station',-155,1,.01,.05,.15,8,500),
   (16,'Ground shakes or river roars: climb',None,1,.25,.45,.65,12,1500),
   (17,'Break-wire siren upstream',8.2,1/14,.50,.70,.85,12,2000),
   (34,'Register of slopes that did not fall',None,1,.40,.60,.80,12,1000)]
D=pd.DataFrame(A,columns=['id','name','alarm_min','share_of_rivers','p_low','p_mid','p_high','weeks','usd'])
D['person_min_if_it_works']=[0 if n==34 else near if n==16 else gain(a)*s for n,a,s in zip(D.id,D.alarm_min,D.share_of_rivers)]
D['person_min_expected']=D.person_min_if_it_works*D.p_mid
D['B']=D.person_min_if_it_works/D.person_min_if_it_works.max(); D['S']=1/(1+D.weeks/8)*np.where(D.usd<=2000,1,0)
W0=(.5,.3,.2)
score=lambda B,p,S,w:w[0]*B+w[1]*p+w[2]*S
D['score']=score(D.B,D.p_mid,D.S,W0); D['rank']=D.score.rank(ascending=False).astype(int)
for nm,w in (('people_only',(1,0,0)),('equal',(1/3,)*3),('chance_heavy',(.2,.6,.2)),('speed_heavy',(.2,.2,.6))): D['rank_'+nm]=score(D.B,D.p_mid,D.S,w).rank(ascending=False,method='min').astype(int)
D['rank_expected_person_min']=D.person_min_expected.rank(ascending=False,method='min').astype(int)
rng=np.random.default_rng(1); n=5000; W=rng.dirichlet((1,1,1),n); R=np.zeros((n,len(D)))
for m in range(n):
    pp=np.array([rng.triangular(a,b,c) for a,b,c in zip(D.p_low,D.p_mid,D.p_high)]); R[m]=pd.Series(score(D.B.values,pp,D.S.values,W[m])).rank(ascending=False).values
D['share_first']=(R==1).mean(0).round(3); D['share_top3']=(R<=3).mean(0).round(3); D['rank_median']=np.median(R,0)
D=D.sort_values('score',ascending=False).round(3); D.to_csv(OUT+'/ranking.csv',index=False)
if __name__=='__main__': print(D.drop(columns=['p_low','p_high']).to_string()); print('gain at 1,3,4,10,12.8,22.8 min:',[round(gain(a)) for a in (1,3,4,10,12.8,22.8)],'residents',round(P.sum()))
