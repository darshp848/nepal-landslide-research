# Run cell kept as it was run (needs env CS_WORKDIR for the cache folder)
import math,csv,io,os
W=os.environ['CS_WORKDIR']; C=W+'/.cache/fr'
E={}
G=6.674e-11; M=1e8*2600; g=9.8
# travel times
for d in (20,58,131): E[f'infrasound_min_{d}km']=d/0.33/60; E[f'surface_wave_s_{d}km']=d/3.0
# static ground displacement from the unloading/force, point force on elastic half-space at 20 km, F = peak 3e11 N (assumed 0.1 of weight)
F=0.12*M*g; E['peak_force_N']=F
for r in (10e3,20e3): E[f'static_disp_mm_{int(r/1e3)}km']=F*(1-.25)/(2*math.pi*3e10*r)*1e3
# prompt gravity change: mass M falls 1200 m at horizontal distance r
for r in (10e3,58e3): E[f'gravity_microGal_{int(r/1e3)}km']=2*G*M*1200/r**3*1e8
# muons: vertical flux ~1/cm2/min, attenuation through rock ~ (depth mwe)^-~2.5 : Miyake style, 500 m rock=1325 mwe, slant 45deg
def mu(h): return 174/(h+400)*(1/( h+11))*math.exp(-8e-4*h)*0+ (1.0/60)*(  (10+0)/(10+h) )**2.0 # crude per cm2 per s
h=1325; I=(1/60)*(10/(h+10))**2.0; n_day=I*1e4*86400; E['muons_per_m2_day_500m_rock']=n_day
E['days_for_1pct_flux']=1e4/n_day; E['flux_change_pct_for_0.1pct_density']=2.0*0.1
# grid frequency: lose 100-400 MW, stiffness India grid assumed 10-15 GW/Hz
for P in (111,350): E[f'grid_dip_mHz_{P}MW']=P/12.5
# geostationary: scar 1 km2 vs pixel
E['geostationary_scar_pixels_at_2km']=1/(2*2); E['geostationary_min_worst']=10+15
# Commercial SAR
E['daily_SAR_101zones_10days_USD_at1000']=101*10*1000; E['daily_SAR_20slopes_year_USD']=20*365*1000
# aliasing: C band 13.8 mm/pair , X band daily
E['Xband_daily_limit_mm_day']=31/4; E['Sband_offsets_note']=0
# GNSS on slopes
E['GNSS_4775_units_USD']=4775*(500+1500)
# ML events per variable
E['max_features_46_failures']=46/10
# forecasting tournament: years to tell 1% from 3% annual risk on 100 slopes, need ~10 events
E['tournament_years_100slopes_0.4per4775']=10/(0.4*100/4775)
# river sound vs flow, 5 km upstream
for v in (17,48): E[f'roar_lead_s_v{v}']=5000/v-5000/340
# upstream trip siren 5 km
E['trip_siren_lead_min_v17']=5000/17/60; E['trip_siren_lead_min_v48']=5000/48/60
# LoRa chain Rasuwagadhi to Betrawati 47 km
E['lora_nodes_47km_at3km']=math.ceil(47/3); E['lora_cost_USD']=math.ceil(47/3)*110
# reach speeds from anchors
for a,b,c,d,n in [(22.5,37.6,7.7,18,'border-Syabru'),(37.6,69.4,18,48,'Syabru-Betra'),(69.4,105.7,48,108,'Betra-Galchhi')]: E['speed_m_s_'+n]=(b-a)*1e3/((d-c)*60)
# regional shaking rates from catalogue
R=list(csv.DictReader(open(C+'/regional.csv')))
def dkm(a,b,c,d):
    p=math.pi/180; x=math.sin((c-a)*p/2)**2+math.cos(a*p)*math.cos(c*p)*math.sin((d-b)*p/2)**2
    return 12742*math.asin(math.sqrt(x))
yrs=10.5
for rad in (30,60,100):
    n=sum(dkm(28.288,85.527,float(r['latitude']),float(r['longitude']))<=rad for r in R); E[f'M4_quakes_per_year_within_{rad}km']=n/yrs
E['M4_per_year_300km']=len(R)/yrs
# benefit-cost of a workers-only stand-down: 0.4 collapse/yr HMA-wide; Trishuli-type corridor share 1/14 heads
pc=0.4/14
for fa in (1,5,12): E[f'P_real_given_flag_corridor_{fa}FA_per_yr_all14']=0.4/(0.4+fa)
# chance two independent large collapses in 46 days, HMA rate 0.4/yr
E['chance_second_within_46d']=1-math.exp(-0.4*46/365)
# alarms if every unit 1%
E['false_1pct_4775']=47.75; E['muon']=0
# tower outages: each site fails 12 times a year (assumed), 2 h each; chance pair of neighbours start within 10 min per year, independent
lam=12; E['independent_pair_silence_per_year_10min']=lam*lam*2*10/525600
# HF single-sensor triggers published 5948/yr; chance of one in a random 20-min window
E['chance_single_trigger_in_20min']=1-math.exp(-5948*20/525600)
for k,v in E.items(): print(f'{k:45s} {v:.4g}')
import json; json.dump(E,open('frontier/estimates.json','w'),indent=1)