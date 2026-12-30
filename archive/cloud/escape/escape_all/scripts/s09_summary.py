"""Pull every number used in escape.md into data/summary.json and two check tables."""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from geo import *
import csv
import s05_score as s5
S=json.load(open(R+'/data/score.json')); K=json.load(open(R+'/data/check.json')); X=json.load(open(R+'/data/extra.json')); M=pickle.load(open(R+'/data/model.pkl','rb')); PP=C['people_per_building']; o={}
# bridges
r=K['rows']; o['bridges']={}
for rule in('R1_removed','R2_low_10','R2_low_20','R2_low_30'):
    f=lambda st:[q[rule] for q in r if q['reported']==st]; o['bridges'][rule]={st:[sum(f(st)),len(f(st))] for st in('Washed out','Damaged','Intact')}
o['missed']=[q['bridge'] for q in r if q['reported']=='Washed out' and not q['R1_removed']]
V=list(csv.DictReader(open(R+'/scripts/image_verdicts.csv'))); I=json.load(open(R+'/data/chips/index.json')); o['images']=dict(links=len(V),seen=sum(v['seen_before']=='yes' for v in V),gone=sum(v['seen_before']=='yes' and v['after']=='gone' for v in V),stands=sum(v['after']=='stands' for v in V),not_seen_after=sum(v['after'] in('cloud','no image') for v in V))
# roads
o['roads']={}
for h in C['heights_m']:
    q=[a for a in K['roads'] if a['height']==h]; s=lambda k:sum(a.get(k,0) for a in q); i,u,g=s('in_destroyed_km'),s('out_destroyed_km'),s('in_no_visible_damage_km'); o['roads'][h]=dict(destroyed_removed=round(i,2),destroyed_kept=round(u,2),undamaged_removed=round(g,2),undamaged_kept=round(s('out_no_visible_damage_km'),2),hit=round(i/(i+u),3))
q=[a for a in K['extent'] if a['height']==20]; o['extent']={a['settlement']:dict(flooded_ha=a['flooded_ha'],zone20_ha=a['zone_ha'],p95=a['p95_height_of_flooded']) for a in q}
# off-path sensitivity, pooled, middle, 3-min alarm
sen={}; per={}
for key,lab in(('c50',50),('c',100),('c200',200)):
    n=d=0
    for m in M:
        t=m['times'][20]; z=t['zone']; v=s5.avail(m['name'],'alarm3'); bad=(s5.intime(m['times'],20,'a',1.,v)&~s5.intime(m['times'],20,key,1.,v))[z]; n+=int(bad.sum()); d+=len(bad); per.setdefault(m['name'],{})[lab]=float(bad.mean()) if len(bad) else None
    sen[lab]=[n,d,round(n/d,4)]
P=X['paths_only']; n=sum(p.get('num_a_not_c',0) for p in P.values()); d=sum(p['n'] for p in P.values()); sen[20]=[n,d,round(n/d,4)]
for k,p in P.items(): per[k][20]=p.get('a_not_c')
o['offpath']=sen; o['offpath_settlements']=per; nb=sum(round((p['a']-p['b'])*p['n']) for p in P.values() if p['n']); o['paths_only_a_not_b_pooled']=round(nb/d,3); o['paths_only_ge20']=sum((p.get('a_not_c') or 0)>=.2 for p in P.values())
# observed flood: what helps
o['observed']={}
for k,p in X['observed'].items():
    pz=p['n']*PP; al=(p['c']-p['c38'])*pz; pa=p['a_not_c']*pz; o['observed'][k]=dict(buildings=p['n'],people=round(pz),in_time_a=p['a'],in_time_c=p['c'],a38=p['a38'],c38=p['c38'],median_walk_a=p['med_a'],minutes=p['avail3'],alarm_gain=round(al),path_gain=round(pa),not_even_a=round((1-p['a'])*pz),wrong=p['wrong'],a_not_c=p['a_not_c'],best='both' if min(al,pa)>=.05*pz else 'earlier alarm' if al>=max(pa,.05*pz) else 'path' if pa>=.05*pz else 'neither')
o['observed_pooled']=dict(X['observed_pooled'],share=round(X['observed_pooled']['a_not_c']/X['observed_pooled']['n'],4),in20=sum(p['in_20m_zone_of_these'] for p in X['observed'].values()),in30=sum(p['in_30m_zone_of_these'] for p in X['observed'].values()))
o['verdict']=dict(verdict=S['verdict'],poor=S['n_poor'],worth=S['n_worth'],pooled_mid=round(S['pooled_mid'],4),pooled=S['pooled'],zone20=S['pooled']['share|20m_1.0']['den'])
o['pure_tobler_pooled']=round(sum((S['settlements'][m['name']]['var']['pure_tobler'] or 0)*int(m['times'][20]['zone'].sum()) for m in M)/o['verdict']['zone20'],4)
# trail Jagat-Salleri reported lost: part below each height
g=pickle.load(open(R+'/data/ground_09.pkl','rb')); T=window(C['settlements'][9])[2]; pj=np.array(TR.transform(84.89586,28.35141)); ps=np.array(TR.transform(84.88839,28.36010)); G=__import__('networkx').Graph()
nt=g['net']; [G.add_edge(int(u),int(v),d=float(l)) for u,v,l in zip(nt['src'],nt['adj'],nt['len'])]; kd=cKDTree(nt['xy']); a,b=kd.query(pj)[1],kd.query(ps)[1]
pth=__import__('networkx').shortest_path(G,int(a),int(b),weight='d'); ha=g['hand'].ravel()[nt['cell'][pth]]; o['jagat_salleri_trail']=dict(points=len(pth),lowest_m=round(float(ha.min()),1),share_below={h:round(float(g['Z'][h][0].ravel()[nt['cell'][pth]].mean()),3) for h in C['heights_m']})
json.dump(o,open(R+'/data/summary.json','w'),indent=1)
with open(R+'/data/bridge_check.csv','w',newline='') as f: w=csv.DictWriter(f,list(r[0]));w.writeheader();w.writerows(r)
with open(R+'/data/road_check.csv','w',newline='') as f:
    ks=sorted({k for a in K['roads'] for k in a},key=lambda k:(k!='settlement',k!='height',k)); w=csv.DictWriter(f,ks);w.writeheader();w.writerows(K['roads'])
for k,v in o.items(): print(k,json.dumps(v) if k!='verdict' else {a:b for a,b in v.items() if a!='pooled'})
# add the after-the-event columns to the settlement table
p=R+'/escape_settlements.csv'; T=list(csv.DictReader(open(p)))
for t in T:
    q=o['observed'].get(t['settlement']); 
    for k,v in(('added_buildings_on_ground_covered_26_aug','buildings'),('added_people_there','people'),('added_pct_in_time_a_alarm3','in_time_a'),('added_pct_in_time_c_alarm3','in_time_c'),('added_pct_in_time_c_alarm38','c38'),('added_pct_a_not_c','a_not_c'),('added_people_gain_earlier_alarm','alarm_gain'),('added_people_gain_path','path_gain'),('added_people_not_out_even_a','not_even_a'),('added_would_help_most','best')):
        t[k]='' if q is None else round(100*q[v],1) if k.startswith('added_pct') else q[v]
with open(p,'w',newline='') as f: w=csv.DictWriter(f,list(T[0]));w.writeheader();w.writerows(T)
