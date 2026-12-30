"""Runs added AFTER the frozen test, to see what drives the result. Not used for the verdict. Usage: python run_extra.py [folder]"""
import csv, run_sim as r
r.BASE["T"]=30
kind=dict(gapw=0,gaps=0,psnow=0,tiltslope=0,onpart=1,sig=5,ar=2,out=0,reff=0,slow=0,slip=0,vsd=0)
D=lambda n,**k:(n,"detect",dict(mode=0,runs=20000,seed=777,**k)); Y=lambda n,**k:(n,"year",dict(mode=1,runs=5000,seed=777,half=0,**k))
J=[D("best case for every guess, half lost, real later losses",**kind),D("best case for every guess, half lost, no later losses",haz=0,**kind),D("best case for every guess, half lost, no later losses, 20 mm threshold",haz=0,**{**kind,"T":20}),
 D("half lost, no later losses (frozen case, new seeds)",haz=0),D("  + no radio or power gaps",haz=0,gapw=0,gaps=0),D("  + no snow-covered units",haz=0,psnow=0),D("  + tilt never misleads",haz=0,tiltslope=0),D("  + every unit on the moving part",haz=0,onpart=1),D("  + open-sky noise",haz=0,sig=5,ar=2),
 D("20 units, half lost, topped up every 30 days",N=16,topup=30),D("10 units, topped up every 30 days, later losses 0.65 a year",N=10,topup=30,haz=.65),D("10 units, topped up every 90 days, later losses 0.2 a year",N=10,topup=90,haz=.2),
 Y("10 units, topped up every 30 days, false calls",N=10,topup=30),
 D("glacier speeds up 2.5x, weekly test on",glac=1,slowch=1) ]
J[-1]=("glacier speeds up 2.5x for 3 days, weekly test on (within 24 h)","detect",dict(mode=2,force=3,runs=20000,seed=777,glac=1,slowch=1))
J.append(Y("units on a glacier, weekly test on, false calls",glac=1,slowch=1)); J.append(Y("units on a glacier, weekly test off, false calls",glac=1,slowch=0))
J[9]=D("16 units, half lost, topped up every 30 days",N=16,topup=30)
x=r.pmap([j[2] for j in J]); w=csv.writer(open(f"{r.R}/tables/sim_extra.csv","w")); w.writerow(["case","kind","runs","found_24h_or_false_per_year","fewer_than_2_usable","found_2_days"])
for (n,k,_),v in zip(J,x): row=[n,k,int(v[0]),v[1],v[2] if k=="detect" else "",v[7] if k=="detect" else ""]; w.writerow(row); print(row)
