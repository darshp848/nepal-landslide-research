"""Case table: labels and selection steps S0-S4 of protocol part 1 (no radar values). Writes work/cases_s4.json and work/known_failures.json"""
import json,sys; sys.path.insert(0,'./work/fvc/code'); from g2_geom import C,s3,counts,fdate,HIT,F; import datetime as dt
O=json.load(open(F+'work/outlines.json'))
S0={'carla2019_openpit_2016':'open-pit mine','usgs337':'mine heap-leach slope','usgs153':'mine slope','naga_2018':'slope in a limestone quarry district, quarrying reported as contributing (10.1007/s10346-019-01212-9)','usgs148':'second failure of Joffre Peak, 3 days later','usgs160':'same slope as usgs149 (Red Glacier, Iliamna)','usgs75':'same slope as usgs149 (Red Glacier, Iliamna)','usgs352':'same slope as usgs149 (Red Glacier, Iliamna)','usgs336':'secondary of the Lamplugh 2016 failure, same day','amney_machen_2016':'same glacier as gl_amney2019, which has more pairs in its last year'}
S1={'gl_zelongnong2020':'date known only as summer 2020','hma7':'inventory gives "Aug 2020 (?)"'}
S2={'marmolada_2022':'0.07 million m3','weissmies_trift_2017':'0.3 million m3','veslemannen_2019':'0.054 million m3','hma4':'size not published and source not visible','hma5':'size not published and source not visible','hma18':'size not published and source not visible','hma17':'size not published and no change visible at the inventory point','hma46':'size not published and source not identifiable'}
S4={'sedongpu_2021':'published only as west flank of the ridge north of Gyala Peri, 6000-6500 m; not good to 200 m'}
rock,ice,soil,vol='rock','ice','soil/debris','volcanic flank'
MAT={**{k:rock for k in 'chamoli_2021 sedongpu_2021 blatten_birch_2025 fluchthorn_2023 piz_scerscen_2024 piz_cengalo_2017 joffre_peak_2019 brienz_2023 veslemannen_2019 tracy_arm_2025 taan_fiord_2015 karrat_nuugaatsiaq_2017 dickson_fjord_2023 elliot_creek_2020 xinmo_maoxian_2017 baige_2018 lamplugh_2016 usgs351 usgs340 usgs326 usgs325 usgs310 usgs286 usgs294 usgs284 usgs190 usgs338 usgs153 usgs150 usgs166 usgs148 usgs312 usgs267 usgs127 usgs145 usgs215 usgs336 usgs134 usgs43 hma4 hma5 hma6 hma7 hma12 hma17 hma18 hma29 hma45 hma46 gl_langtang2015 bureya_2018 naga_2018 yambali_2024 pusa_2017 hapuku_2016 carla2019_openpit_2016 shuicheng_jichang_2019'.split()},
 **{k:ice for k in 'aru1_2016 aru2_2016 sedongpu_2018 amney_machen_2016 marmolada_2022 weissmies_trift_2017 flat_creek_2015 usgs181 hma49 gl_degilmoni2019 gl_shuraki2017 gl_shaklysu2019 gl_amney2019 gl_dehdal2025 gl_bukadaban2022 gl_zelongnong2020'.split()},
 **{k:soil for k in 'mud_creek_2017 achoma_2020 chaos_canyon_2022 usgs347 usgs337 kotropi_2017 alausi_2023'.split()},
 **{k:vol for k in 'anak_krakatau_2018 usgs149 usgs160 usgs75 usgs352 usgs65 usgs98'.split()}}
TR={**{k:'rain' for k in 'shuicheng_jichang_2019 mud_creek_2017 usgs312 usgs267 usgs351 kotropi_2017 usgs347 hma4 naga_2018 alausi_2023 carla2019_openpit_2016 pusa_2017'.split()},**{k:'earthquake' for k in ('gl_langtang2015','hapuku_2016')},**{k:'snowmelt' for k in ('joffre_peak_2019','chaos_canyon_2022')},'aru1_2016':'melt and rain','anak_krakatau_2018':'eruption','weissmies_trift_2017':'none reported'}
R=[]
for id,c in C.items():
    cut=fdate(c['date'])-dt.timedelta(14); o=O.get(id); fr=HIT[id]; ok=s3(id,cut); best=[(k[:10],*counts(k,cut)) for k in fr]
    step,why=next(((s,d[id]) for s,d in (('S0',S0),('S1',S1),('S2',S2)) if id in d),(None,None))
    if not step:
        if not ok: step='S3'; why='no LiCSAR frame covers it' if not fr else 'too few pairs before the cut-off (frame: total, last year) '+'; '.join(f'{a}: {b}, {d}' for a,b,d in best)
        elif id in S4: step,why='S4',S4[id]
        elif not o: step,why='S4','no outline'
    R.append(dict(id=id,name=c['name'],country=c['country'],date=str(c['date']),cutoff=f'{cut:%Y-%m-%d}',material=MAT[id],trigger=TR.get(id,'none reported'),volume_m3=c['volume_m3'],lat=o['lat'] if o else c['lat'],lon=o['lon'] if o else c['lon'],outline_km2=o['area_km2'] if o else None,outline_source=o['how'] if o else None,position_source=c['position_source'],in_denominator=step not in('S0','S1','S2'),failed_step=step,reason=why,frames_covering=len(fr),frames_S3=len(ok)))
json.dump(R,open(F+'work/cases_s4.json','w'),indent=0)
K=json.load(open(F+'work/kf_part.json')); json.dump([k[:2] for k in K],open(F+'work/known_failures.json','w'))
if __name__=='__main__':
    import collections; print(len(R),collections.Counter(r['failed_step'] for r in R)); D=[r for r in R if r['in_denominator']]; print('denominator',len(D),collections.Counter(r['material'] for r in D)); print([r['id'] for r in D if r['failed_step']=='S3']); print('to S5:',len([r for r in R if not r['failed_step']]),collections.Counter(r['material'] for r in R if not r['failed_step'])); print(set(O)-{r['id'] for r in R if not r['failed_step']})
