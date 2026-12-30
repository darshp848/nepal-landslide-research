"""FROZEN last-mile model for the 26 Aug 2026 Rasuwa-Bhotekoshi flood. Research, not a warning system.
All ranges are uniform [low, high] unless said. Tags: M measured by others, P press/official count, C computed in the packet, A assumed.
Written before any option was compared. A person escapes a zone if, through at least one channel that reaches them and
that they act on, heard + get-ready + walk < flood arrival. Escapes on sight of the water are the same factor in every option and cancel:
deaths_option / deaths_actual = (1 - P_option) / (1 - P_actual), zone by zone and group by group."""
import json, sys, numpy as np
ZONES = ["Border-Timure","Syabrubesi","Mailung-Hakubesi","Khalde-Betrawati","Trishuli-Bidur","Devighat and below"]
GROUPS = ["locals","visitors and workers, Nepali","foreigners"]
INPUTS = {
 # flood arrival, minutes after 08:37 collapse
 "T1":[7,16,"C packet 7.7 min Rasuwagadhi, 8-16 Timure"], "T2":[13,23,"C packet Syabrubesi; official: gauge lost by 08:50"],
 "T3":[20,35,"P engineer at Upper Trishuli-1: 08:59; A upper end"], "T4":[36,48,"P Betrawati gauge silent after 09:20 (43 min)"],
 "T5":[43,70,"P school in Trishuli hit about 09:20; Bidur resident 09:54"], "T6":[83,200,"C packet Devighat onward"],
 # official message
 "t_official":[38,39,"P 09:15-09:16"], "t_fast":[1,2,"task: alarm at 1 minute"], "p_auto_works":[0.7,1.0,"A automatic alarm fires"],
 "sms_delay_mean":[1,30,"P all within 1 min (Nepali Times) vs about 1 h dispatch (LIRNEasia estimate)"],
 "sms_reach":[0.25,0.60,"M 54.2 % of surveyed households got any warning (PDNA); 33 % had ever seen SMS warning (Budimir 2020); about half of 30 read it late (press)"],
 "sms_foreign_factor":[0.0,0.3,"A sent to Nepali subscribers only, Nepali text"],
 "cb_reach":[0.50,0.85,"M 58-66 % received, Cannes (Bopp 2024); 94 % reachable, France (Bopp 2020)"], "cb_delay_min":[0.08,0.5,"M median 6-13 s (McBride 2023)"],
 "cb_or":[1.0,2.0,"A loud tone, odds of acting vs SMS"],
 # acting on it
 "act_sms":[0.15,0.50,"M 21 % very likely, 46 % very unlikely to act (Budimir 2020); 40/82 left, Bangladesh (Mondal 2021)"],
 "act_voice":[0.35,0.75,"A police voice or known caller; 61 % prefer in-person warning (Budimir 2020); 67 % left after 2011 quake (Nakaya 2018)"],
 "act_siren":[0.10,0.45,"M 13 % knew what siren meant, Hawaii (Gregg 2006); A upper end"],
 "lang_or":[1.2,4.0,"A size; direction M (Kreibich 2021, Thieken 2023, Wu 2026)"], "lang_or_foreign":[1.0,2.0,"A"],
 "drill_or":[1.53,2.61,"M odds ratio 1.99, 95 % CI 1.53-2.61 (Nakaya 2018)"], "drill_visitor_share":[0.0,0.5,"A visitors who took part"], "drill_ready_factor":[0.5,0.9,"A"],
 # getting ready and walking
 "ready_median":[2,12,"M 2-6 min Noto 2024; 14-34 min Tohoku 2011; 42.6 % within 15 min Liulimiao 2025"], "ready_sigma":[0.7,1.2,"A"],
 "walk_median":[1.5,6,"C packet medians 1-3 min to +30 m; A longer, water ran higher"], "walk_sigma":[0.4,0.9,"A"], "immobile":[0.03,0.12,"A cannot move alone; walks 4 times slower"],
 # voice warnings that really happened (police loudspeakers, calls)
 "t_known":[19,28,"P district office and forecasters told 08:56-09:05"], "voice_delay_mean":[4,15,"A"],
 "voice_reach_123":[0.05,0.35,"A"], "voice_reach_4":[0.2,0.5,"P loudspeakers and calls Betrawati, Khalde"], "voice_reach_5":[0.3,0.6,"P Trishuli, Dhunge"], "voice_reach_6":[0.3,0.7,"P"],
 # siren and tree
 "siren_cover":[0.3,0.6,"C packet 10 sirens 40 %, 20 sirens 56 % of people-minutes"],
 "tree_first_call":[1,8,"A minutes from border hit to first call"], "tree_works":[0.6,1.0,"A first call gets out before towers fail"],
 "tree_delay_mean":[4,15,"A"], "tree_reach":[0.35,0.75,"M 5 to 54 % of homes warned in first year of a community system, Ratu (Bajracharya 2021)"],
 "tree_visitor_factor":[0.3,0.9,"A"], "tree_foreign_factor":[0.1,0.6,"A"],
 # where the dead were
 "gos_ama_Z1":[0.25,0.60,"A share of 673 upper-Rasuwa residents at border/Timure, rest Syabrubesi"],
 "utt_Z4":[0.50,0.85,"P 315 missing from Khalde alone; share of 666 in Khalde-Betrawati, rest Mailung-Hakubesi"], "kal_Z4":[0.3,0.9,"A of 136"],
 "nuw_res":[657,813,"P NDRRMA 657; INSEC municipal list 813"], "nuw_Z4":[0.40,0.65,"P Bidur-10 239 + Kispang 121"], "nuw_Z6":[0.0,0.10,"A"],
 "for_Z1":[0.60,0.90,"P pilgrims and tourists at border; A share"], "for_Z2":[0.0,0.10,"A"],
 "hydro_n":[400,700,"P 639-933 linked to projects, less locals and foreigners"], "hydro_Z3":[0.70,0.95,"P Upper Trishuli-1 largest"],
 "other_Z1":[0.40,0.85,"P drivers, traders, officials mostly at the dry port"]}
TOTAL=4027; RAS=dict(gos=493,ama=180,utt=666,kal=136,nau=63); FOREIGN=623
ACTUAL="actual"
OPTIONS=["alarm at 1 minute","cell broadcast","local language and place","sirens","drills","phone tree"]
COMBOS=["alarm + "+o for o in OPTIONS[1:]]+["all six"]
def odds(p,r): return p*r/(1-p+p*r)
def draw(rng): return {k:rng.uniform(v[0],v[1]) for k,v in INPUTS.items()}
def shares(x):
    """deaths by zone (rows) and group (columns); Naukunda 63 have no place and are left out (step e)."""
    D=np.zeros((6,3)); up=RAS["gos"]+RAS["ama"]
    D[0,0]=up*x["gos_ama_Z1"]; D[1,0]=up-D[0,0]
    D[3,0]=RAS["utt"]*x["utt_Z4"]+RAS["kal"]*x["kal_Z4"]; D[2,0]=RAS["utt"]+RAS["kal"]-D[3,0]
    n=x["nuw_res"]; D[3,0]+=n*x["nuw_Z4"]; D[5,0]=n*x["nuw_Z6"]; D[4,0]=n-n*x["nuw_Z4"]-D[5,0]
    D[0,2]=FOREIGN*x["for_Z1"]; D[1,2]=FOREIGN*x["for_Z2"]; D[2,2]=FOREIGN-D[0,2]-D[1,2]
    rest=TOTAL-sum(RAS.values())-FOREIGN-n; h=min(x["hydro_n"],rest); o=rest-h
    D[2,1]=h*x["hydro_Z3"]; D[0,1]=h-D[2,1]+o*x["other_Z1"]
    for z in (1,2,3,4): D[z,1]+=o*(1-x["other_Z1"])/4
    return D
def escape(x,T,names,u,combo):
    """probability of escape per zone and group; u holds the same random people for every option."""
    ex=lambda k:-np.log(u[k]); on=lambda n:n in combo
    ready_f=x["drill_ready_factor"] if on("drills") else 1.0
    ready=x["ready_median"]*np.exp(x["ready_sigma"]*u["z1"])*ready_f
    walk=x["walk_median"]*np.exp(x["walk_sigma"]*u["z2"])*np.where(u["im"]<x["immobile"],4,1)
    dr=np.array([x["drill_or"],x["drill_or"]**x["drill_visitor_share"],1.0])[None,:,None] if on("drills") else 1.0
    la=np.array([x["lang_or"],x["lang_or"],x["lang_or_foreign"]])[None,:,None] if on("local language and place") else 1.0
    vr=np.array([x["voice_reach_123"]]*3+[x["voice_reach_4"],x["voice_reach_5"],x["voice_reach_6"]])[:,None,None]
    fast=on("alarm at 1 minute"); works=(u["auto"]<x["p_auto_works"]) if fast else False
    t_off=np.where(works,x["t_fast"],x["t_official"]); t_kn=np.where(works,x["t_fast"],x["t_known"])
    if on("cell broadcast"): reach=x["cb_reach"]; delay=x["cb_delay_min"]; act=odds(x["act_sms"],x["cb_or"]*la*dr)
    else:
        reach=x["sms_reach"]*np.array([1,1,x["sms_foreign_factor"]])[None,:,None]; delay=x["sms_delay_mean"]*ex("d1"); act=odds(x["act_sms"],la*dr)
    INF=1e9; heard=np.where((u["r1"]<reach)&(u["act"]<act),t_off+delay,INF)
    heard=np.minimum(heard,np.where((u["r2"]<vr)&(u["act"]<odds(x["act_voice"],dr)),t_kn+x["voice_delay_mean"]*ex("d2"),INF))
    if on("sirens"): heard=np.minimum(heard,np.where((u["r3"]<x["siren_cover"])&(u["act"]<odds(x["act_siren"],dr)),t_off,INF))
    if on("phone tree"):
        tr=x["tree_reach"]*np.array([1,x["tree_visitor_factor"],x["tree_foreign_factor"]])[None,:,None]
        heard=np.minimum(heard,np.where((u["r4"]<tr)&(u["tw"]<x["tree_works"])&(u["act"]<odds(x["act_voice"],dr)),x["T1"]+x["tree_first_call"]+x["tree_delay_mean"]*ex("d3"),INF))
    return (heard+ready+walk<T[:,None,None]).mean(2)
def steps(x,T,D,u):
    """model reading of the loss: a no alarm in time even at 1 min; b time at 1 min but not at the real time;
    c time left after the real message but not reached or not understood/acted on is split c (not reached) and d (reached, did not move in time)."""
    ready=x["ready_median"]*np.exp(x["ready_sigma"]*u["z1"]); walk=x["walk_median"]*np.exp(x["walk_sigma"]*u["z2"])*np.where(u["im"]<x["immobile"],4,1)
    TT=T[:,None,None]; need=ready+walk; a=x["t_fast"]+need>=TT; b=(~a)&(x["t_official"]+need>=TT)
    reach=x["sms_reach"]*np.array([1,1,x["sms_foreign_factor"]])[None,:,None]; left=~(a|b); c=left&(u["r1"]>=reach); d=left&~c
    # weights: only people who did not escape on the day
    return [float((D*m.mean(2)).sum()) for m in (a,b,c,d)]
def run(n=4000,people=1500,seed=20261224,override=None):
    rng=np.random.default_rng(seed); names=OPTIONS+COMBOS; X=[];S=[];ST=[];ZD=[]
    for i in range(n):
        x=draw(rng)
        if override:
            for k,v in override.items(): x[k]=rng.uniform(*v)
        T=np.array([x["T%d"%j] for j in range(1,7)]); T=np.maximum.accumulate(T); D=shares(x)
        sh=(6,3,people); u={k:rng.random(sh) for k in ("d1","d2","d3","r1","r2","r3","r4","act","im")}
        u["z1"]=rng.standard_normal(sh); u["z2"]=rng.standard_normal(sh); u["auto"]=rng.random((1,1,people)); u["tw"]=rng.random((1,1,people))
        P0=escape(x,T,None,u,()); base=np.maximum(1-P0,1e-6); row=[]
        for nme in names:
            c=tuple(OPTIONS) if nme=="all six" else (("alarm at 1 minute",nme[8:]) if nme.startswith("alarm + ") else (nme,))
            P=escape(x,T,None,u,c); row.append(1-(D*(1-P)/base).sum()/D.sum())
        X.append([x[k] for k in INPUTS]); S.append(row); ST.append([v/TOTAL for v in steps(x,T,D,u)]+[1-D.sum()/TOTAL]); ZD.append(D.sum(1)/TOTAL)
    return dict(names=names,keys=list(INPUTS),X=np.array(X),S=np.array(S),steps=np.array(ST),zone=np.array(ZD))
