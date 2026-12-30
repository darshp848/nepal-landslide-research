"""Tunes the threshold on tuning seeds, then runs the frozen test and the side cases. Usage: python run_sim.py [folder]"""
import json, subprocess, sys, os, csv
from concurrent.futures import ThreadPoolExecutor
R=sys.argv[1] if len(sys.argv)>1 else os.path.join(os.path.dirname(os.path.abspath(__file__)),"..")
C=json.load(open(f"{R}/settings.json")); BASE={k:v[0] for k,v in C["sim"].items()}
exe="/tmp/cluster_sim"; subprocess.run(["gcc","-O3","-march=native","-w","-o",exe,f"{R}/scripts/cluster_sim.c","-lm"],check=True)
def sim(k): 
    k={**BASE,**k}; return [float(x) for x in subprocess.run([exe]+[f"{a}={b}" for a,b in k.items()],capture_output=True,text=True,check=True).stdout.split(",")]
def pmap(jobs): 
    with ThreadPoolExecutor(2) as e: return list(e.map(sim,jobs))
def main():
    t=C["tuning"]; rows=[]; best=None
    jobs=[dict(mode=1,runs=t["runs"],seed=t["seed"]+h,half=h,T=T) for T in t["T_grid_mm"] for h in (1,0)]
    r=pmap(jobs)
    for i,T in enumerate(t["T_grid_mm"]):
        a,b=r[2*i][1],r[2*i+1][1]; rows.append((T,a,b)); 
        if best is None and max(a,b)<=0.5: best=T
    w=csv.writer(open(f"{R}/tables/sim_tuning.csv","w")); w.writerow(["threshold_mm","false_calls_per_year_half_lost","false_calls_per_year_no_first_month_loss"]); w.writerows(rows)
    print("tuning",rows,"chosen T",best)
    if best is None: best=t["T_grid_mm"][-1]
    BASE["T"]=best; s=C["test"]["seed"]; nd,ny=C["test"]["runs_detect"],C["test"]["runs_year"]
    D=lambda name,**k:(name,"detect",dict(mode=0,runs=nd,seed=s,**k)); Y=lambda name,**k:(name,"year",dict(mode=1,runs=ny,seed=s,**k)); F=lambda name,**k:(name,"forced",dict(mode=2,runs=nd,seed=s,**k))
    J=[D("PRIMARY W1: 5 units, half lost, losses go on, any time in the year"),Y("PRIMARY W2a: false calls, half lost"),Y("PRIMARY W2b: false calls, no first-month loss",half=0),
       D("reading: slope starts in days 31-60",on1=60),D("reading: no losses after the first month",haz=0),D("reading: no later losses, days 31-60",haz=0,on1=60),
       D("reading: each unit lost with chance 0.5",indep=1),D("no loss at all in 5 units",half=0,haz=0),
       D("later losses 0.65 a year (one third)",haz=0.65),D("later losses 0.2 a year (as if drilled in)",haz=0.2),
       D("one agreeing unit is enough",kmin=1,kfrac=0.01),Y("one agreeing unit is enough, false calls",kmin=1,kfrac=0.01,half=0),
       D("tilt and snow flags ignored",flags=0),Y("tilt and snow flags ignored, false calls",flags=0,half=0),
       D("position noise doubled",sig=18,ar=8),Y("position noise doubled, false calls",sig=18,ar=8,half=0),D("open-sky noise",sig=5,ar=2),
       Y("slips 10x more often, false calls",slip=0.8,half=0),Y("slow slides 4x more often, false calls",slow=2,half=0),Y("snow holds 60 % of units, false calls",psnow=0.6,half=0),
       Y("units on a glacier, false calls",glac=1,slowch=0,half=0),
       F("forced: one unit slides 5 cm/day for 3 days",force=1),F("forced: snow creep 2 cm/day under all units",force=2),F("forced: glacier speeds up 2.5x for 3 days",force=3,glac=1,slowch=0)]
    J+=[D(f"speed {v/10:g} cm/day",v=v) for v in (10,20,50,100,300,1000)]
    J+=[D(f"speed {v/10:g} cm/day, no losses",v=v,haz=0,half=0) for v in (10,20,50,100,300,1000)]
    for n in range(3,11): J+=[D(f"N={n}, half lost",N=n),Y(f"N={n}, false calls, no first-month loss",N=n,half=0),D(f"N={n}, half lost, no later losses",N=n,haz=0)]
    for n in (5,8,10):
        for tp in (30,90,180): J+=[D(f"N={n}, half lost, topped up every {tp} days",N=n,topup=tp)]
    r=pmap([j[2] for j in J]); w=csv.writer(open(f"{R}/tables/sim_results.csv","w"))
    w.writerow(["case","kind","runs","found_24h_or_false_per_year","std_error","fewer_than_2_usable_units","called_within_10d","single_unit_only","by_12h","by_24h","by_2d","by_3d","by_5d","by_10d"])
    for (n,k,_),x in zip(J,r):
        if k=="year": row=[n,k,int(x[0]),x[1],x[2]]+[""]*9
        else: row=[n,k,int(x[0]),x[1],(x[1]*(1-x[1])/x[0])**.5]+x[2:]
        w.writerow(row); print(n,"|",k,[round(z,4) for z in x[1:]])
if __name__=="__main__": main()
