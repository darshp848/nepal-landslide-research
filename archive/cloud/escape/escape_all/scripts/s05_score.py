"""Frozen marks, step 5 table, sensitivities. Reads data/model.pkl, data/arrivals.json; writes escape_settlements.csv and data/score.json."""
import json,csv,pickle,numpy as np
R=__import__('os').environ.get('ESCAPE_DIR','./work/escape'); C=json.load(open(R+'/escape_config.json')); M=pickle.load(open(R+'/data/model.pkl','rb')); A=json.load(open(R+'/data/arrivals.json'))
PP=C['people_per_building']; MH=C['middle_height']; MS=C['middle_speed']; AL=C['alarm_received_min']
def avail(n,al,react=None,fast=False):
    a=A['budhi_gandaki_fast'].get(n) if fast and n in A['budhi_gandaki_fast'] else A['arrival'][n]['min']
    return max(0.,a-AL[al]-(C['reaction_min'] if react is None else react))
def intime(t,h,key,v,m): return (t[h][key]/60/v)<=m if m>0 else np.zeros(len(t[h][key]),bool)
def main():
    rows=[];S=dict(settlements={},pooled={}); pool={}
    for q in M:
        n=q['name']; t=q['times']; low=q['hand']<C['map_buildings_below_m']; nb=int(low.sum())
        cb=float((q['near_before'][low]<=C['map_near_m']).mean()); cn=float((q['near_now'][low]<=C['map_near_m']).mean()); poor=cb<C['map_poor_below']
        d=dict(poor=bool(poor),cover_before=cb,cover_now=cn,bld_low=nb,share={},share38={},var={})
        for h in C['heights_m']:
            z=t[h]['zone']; nz=int(z.sum())
            for v in C['speeds_mps']:
                for al,dst in(('alarm3','share'),('alarm38','share38')):
                    m=avail(n,al); a=intime(t,h,'a',v,m)[z]; c=intime(t,h,'c',v,m)[z]; b=intime(t,h,'b',v,m)[z]; k='%dm_%.1f'%(h,v)
                    d[dst][k]=dict(n=nz,a=int(a.sum()),b=int(b.sum()),c=int(c.sum()),a_not_c=int((a&~c).sum()),share=float((a&~c).mean()) if nz else None)
                    P=pool.setdefault((dst,k),[0,0]); P[0]+=int((a&~c).sum()); P[1]+=nz
        z=t[MH]['zone']; nz=int(z.sum()); m3=avail(n,'alarm3')
        f=lambda ka,kc,m: float((intime(t,MH,ka,MS,m)[z]&~intime(t,MH,kc,MS,m)[z]).mean()) if nz else None
        d['var']=dict(only_crossings_removed=f('a','c1',m3),offpath50=f('a','c50',m3),offpath200=f('a','c200',m3),same_slope_limit_no_paths=f('a35','c',m3),pure_tobler=f('a_nofloor','c_nofloor',m3),no_reaction=f('a','c',avail(n,'alarm3',0)),fast_arrival=f('a','c',avail(n,'alarm3',fast=True)),
            a_not_b=f('a','b',m3), a_not_c_no_time_limit=f('a','c',1e9), b_not_c_no_time_limit=f('b','c',1e9))
        W=(t[MH]['cross']>0)|(t[MH]['bank']>=C['wrongway']['bank_m']); fin=np.isfinite(t[MH]['b']); w=(W&fin)[z]; d['wrong']=float(w.mean()) if nz else None; d['wrong_cross']=float(((t[MH]['cross']>0)&fin)[z].mean()) if nz else None
        a3,c3=intime(t,MH,'a',MS,m3)[z],intime(t,MH,'c',MS,m3)[z]; m38=avail(n,'alarm38'); a38,c38=intime(t,MH,'a',MS,m38)[z],intime(t,MH,'c',MS,m38)[z]
        al=(int(c3.sum())-int(c38.sum()))*PP; pa=int((a3&~c3).sum())*PP; pz=nz*PP; lim=C['help_min_share']*pz
        d['help']='no buildings in zone' if nz==0 else 'both' if min(al,pa)>=lim else ('earlier alarm' if al>=pa else 'path') if max(al,pa)>=lim else 'neither'
        d.update(people_zone=pz,people_alarm=al,people_path=pa,people_neither=pz-int((a3).sum())*PP,avail3=m3,avail38=m38)
        med=lambda k:float(np.median(t[MH][k][z]))/60 if nz else None
        p90=lambda k:float(np.percentile(np.where(np.isfinite(t[MH][k][z]),t[MH][k][z],1e9),90))/60 if nz else None
        d['med']={k:med(k) for k in('a','b','c')}; d['nopath']=float((~np.isfinite(t[MH]['c'][z])).mean()) if nz else None; d['nob']=float((~fin[z]).mean()) if nz else None
        mid='%dm_%.1f'%(MH,MS); s=d['share']; d['worth']=(not poor) and s[mid]['share'] is not None and s[mid]['share']>=C['marks']['worth_mid'] and all(x['share'] is not None and x['share']>=C['marks']['worth_every'] for x in s.values())
        S['settlements'][n]=d; fm=lambda x,p=1: '' if x is None else ('none' if not np.isfinite(x) else round(x,p))
        sh=[x['share'] for x in s.values()]
        rows.append({'settlement':n,'verdict_map':'map too poor' if poor else 'map usable','buildings_below_30m':nb,'near_path_pct_before_flood':round(100*cb,1),'near_path_pct_now':round(100*cn,1),
         'flood_arrival_min':A['arrival'][n]['min'],'arrival_is':A['arrival'][n]['kind'],'minutes_to_walk_alarm3':round(m3,1),'minutes_to_walk_alarm38':round(m38,1),
         'buildings_flood_zone_20m':nz,'people_flood_zone_20m':round(pz),'median_min_a_uphill':fm(d['med']['a']),'median_min_b_paths':fm(d['med']['b']),'median_min_c_flood_safe_paths':fm(d['med']['c']),
         'pct_in_time_a':round(100*s[mid]['a']/nz,1) if nz else '','pct_in_time_b':round(100*s[mid]['b']/nz,1) if nz else '','pct_in_time_c':round(100*s[mid]['c']/nz,1) if nz else '',
         'pct_a_not_c_middle':round(100*s[mid]['share'],1) if nz else '','pct_a_not_c_lowest_of_9':round(100*min(x for x in sh if x is not None),1) if any(x is not None for x in sh) else '','pct_a_not_c_highest_of_9':round(100*max(x for x in sh if x is not None),1) if any(x is not None for x in sh) else '',
         'pct_a_not_c_alarm38':round(100*d['share38'][mid]['share'],1) if nz else '','pct_only_crossings_removed':fm(None if d['var']['only_crossings_removed'] is None else 100*d['var']['only_crossings_removed']),
         'pct_wrong_way':fm(None if d['wrong'] is None else 100*d['wrong']),'pct_route_over_river':fm(None if d['wrong_cross'] is None else 100*d['wrong_cross']),'alarm_sends_wrong_way':'yes' if (d['wrong'] or 0)>=C['wrongway']['place_share'] else 'no',
         'people_gain_earlier_alarm':round(al),'people_gain_path':round(pa),'people_not_out_even_a':round(d['people_neither']),'would_help_most':d['help'],'counts_toward_worth_acting':'yes' if d['worth'] else 'no'})
    S['pooled']={'%s|%s'%k:dict(num=v[0],den=v[1],share=v[0]/max(v[1],1)) for k,v in pool.items()}
    npoor=sum(d['poor'] for d in S['settlements'].values()); nw=sum(d['worth'] for d in S['settlements'].values()); pm=S['pooled']['share|%dm_%.1f'%(MH,MS)]['share']
    S['verdict']='cannot tell from open maps' if npoor>len(M)/2 else 'worth acting on' if nw>=C['marks']['worth_min_settlements'] else 'drop' if pm<C['marks']['drop_below'] else 'undecided'; S.update(n_poor=npoor,n_worth=nw,pooled_mid=pm)
    json.dump(S,open(R+'/data/score.json','w'),indent=1)
    with open(R+'/escape_settlements.csv','w',newline='') as f: w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
    print(S['verdict'],'poor',npoor,'worth',nw,'pooled mid',round(pm,3))
    for r in rows: print({k:r[k] for k in('settlement','near_path_pct_before_flood','near_path_pct_now','buildings_below_30m','buildings_flood_zone_20m','minutes_to_walk_alarm3','minutes_to_walk_alarm38','median_min_a_uphill','median_min_b_paths','median_min_c_flood_safe_paths','pct_in_time_a','pct_in_time_b','pct_in_time_c','pct_a_not_c_middle','pct_a_not_c_lowest_of_9','pct_a_not_c_highest_of_9','pct_only_crossings_removed','pct_wrong_way','pct_route_over_river','would_help_most','people_gain_earlier_alarm','people_gain_path')})
    print({k:round(v['share'],3) for k,v in S['pooled'].items()})
    for n,d in S['settlements'].items(): print(n,{k:None if v is None else round(v,3) for k,v in d['var'].items()})
if __name__=='__main__': main()
