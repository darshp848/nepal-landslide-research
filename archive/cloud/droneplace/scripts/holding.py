"""Holding force needed against holding force available. LOW estimates decide; tags R reported, G guess."""
import json, os, sys, csv, math
R=sys.argv[1] if len(sys.argv)>1 else os.path.join(os.path.dirname(os.path.abspath(__file__)),"..")
H=json.load(open(f"{R}/settings.json"))["holding"]; g=9.81
def loads(th,snow):
    t=math.radians(th); W=H["unit_kg"]*g; wind=0.5*H["rho_air"]*H["gust"]**2*H["Cd"]*H["area_m2"]
    K=H["K_creep"]*math.sin(2*t); p=H["snow_rho"]*g*H["snow_depth_m"]/2*K*H["N_glide"]
    push=p*H["width_m"]*H["height_m"]*H["end_effect"] if snow else 0
    return W*math.sin(t),wind,push,W*math.cos(t)-H["lift_share"]*wind
S=["bare rock","loose rock","hard ice","snow"]
# friction methods: (low, central) friction number. force methods: function of slope giving (low, central) in newton. None = does not work there.
MU={"weighted bag":{"bare rock":(.5,.7),"loose rock":(.55,.7),"hard ice":(.03,.08),"snow":(.2,.35)},
    "wide feet":{"bare rock":(.5,.7),"loose rock":(.6,.75),"hard ice":(.03,.08),"snow":(.25,.4)},
    "spikes":{"bare rock":(.4,.6),"loose rock":(.7,.9),"hard ice":(.2,.5),"snow":(.35,.5)}}
def boulder(d):
    M=2650*math.pi/6*d**3
    return lambda th: max(0,M*g*(math.cos(math.radians(th))*math.tan(math.radians(40))-math.sin(math.radians(th))))
b6,b8=boulder(.6),boulder(.8)
F={"motor-turned ice screw":{"hard ice":lambda th:(2000,8000)},
   "harpoon or dart":{"loose rock":lambda th:(20,100),"hard ice":lambda th:(150,800),"snow":lambda th:(50,200)},
   "line round a boulder":{"bare rock":lambda th:(0,b8(th)),"loose rock":lambda th:(b6(th),b8(th))},
   "adhesive pads":{"bare rock":lambda th:(900,3600)},
   "expanding foam":{"bare rock":lambda th:(60,300),"loose rock":lambda th:(60,200)}}
INFO={"weighted bag":(0.9,0,"G friction; every kilogram also pulls downhill"),"wide feet":(0.35,0,"G friction; Iceland light legs proved too weak (R)"),"spikes":(0.3,0,"G; China soil spikes stuck 3 of 6 (R)"),
 "motor-turned ice screw":(0.62,1.5,"low = 10 kN climbing standard (R) cut to a fifth for poor or melting ice (G); no drone-set screw found"),
 "harpoon or dart":(0.45,0,"G; darts tested in labs, not on Himalayan faces"),"line round a boulder":(0.35,1.0,"calculated: spare friction of a 0.6 m (low) or 0.8 m boulder; not proven by drone on a slope"),
 "adhesive pads":(0.35,0,"G: 120 cm2 pads, 30 % contact, 0.25 MPa; glued by drone at Montserrat, held 9 months (R); never shown below 0 C, wet or dusty"),
 "expanding foam":(0.4,0,"G; brittle in cold, poor cure below +5 C")}
rows=[]
for m in list(MU)+list(F):
    for s in S:
        for th in (25,35,45):
            d,w,p,N=loads(th,s!="snow"); need=d+w+p; bare=d+w
            if m in MU: lo,ce=[max(0,x*N) for x in MU[m][s]]
            else:
                f=F[m].get(s); lo,ce=f(th) if f else (0,0)
            rows.append(dict(method=m,surface=s,slope_deg=th,pull_downhill_N=round(d,1),gust_N=round(w,1),snow_push_N=round(p,1),needed_N=round(need,1),hold_low_N=round(lo),hold_central_N=round(ce),SF_low=round(lo/need,2),SF_low_no_snowpack=round(lo/bare,2),SF_central=round(ce/need,2),holder_mass_kg=INFO[m][0],set_energy_Wh=INFO[m][1],within_mass_limit=INFO[m][0]<=0.9,passes_SF2=lo/need>=2 and s!="snow",basis=INFO[m][2]))
w=csv.DictWriter(open(f"{R}/tables/holding.csv","w"),rows[0].keys()); w.writeheader(); w.writerows(rows)
print("loads at 25,35,45 (weight, gust, snow push, normal):",[tuple(round(x) for x in loads(t,True)) for t in (25,35,45)])
for m in INFO: print(f"{m:24s}",{s:[r["SF_low"] for r in rows if r["method"]==m and r["surface"]==s] for s in S})
p35=[(r["method"],r["surface"]) for r in rows if r["slope_deg"]==35 and r["passes_SF2"] and r["within_mass_limit"]]; print("pass at 35 deg:",p35)
print("W3 strict (one method, two surfaces):",any(sum(1 for a,b in p35 if a==m)>=2 for m in INFO)," loose (any method per surface):",len({b for a,b in p35})>=2)
