"""Summary of the grid check over all stacks -> out/grid_check.csv"""
import json,glob,collections,csv,os
F='./work/fvc/'; rows=[]
for f in sorted(glob.glob(F+'align/*.json')):
    J=json.load(open(f)); n=os.path.basename(f)[:-5]
    if n.startswith('align_'): 
        O=json.load(open(F+'work/origins_nepal.json')); fr=n[6:]; lab=lambda p,k:str(O.get(f'{fr}|{p}|{k}',['?']*6)[2:6]); J=dict(frame=fr,n=len(J['P']),pairs=[[p,lab(p,'unw'),lab(p,'cc'),a,b] for p,a,b in zip(J['P'],J['cc'],J['unw'])],whole_stack=[0,1] if fr.startswith('085A') else [0,0],absolute=dict(dy=None,dx=None)); case='langtang (track insar)'
    else: case=n[:-len(J['frame'])-1]
    cc=[tuple(p[3]) for p in J['pairs']]; un=[tuple(p[4]) for p in J['pairs']]; mv=[a!=(0,0) or b!=(0,0) for a,b in zip(cc,un)]; od=sum(a!=b for a,b in zip(cc,un)); nl=len({p[2] for p in J['pairs']} | {p[1] for p in J['pairs']}); k=min(sum(mv),len(mv)-sum(mv))
    rows.append(dict(case=case,frame=J['frame'],pairs=J['n'],different_grid_labels=nl,pairs_offset_from_majority=sum(mv),phase_and_coherence_disagree=od,coherence_offsets=str(collections.Counter(cc).most_common(3)),phase_offsets=str(collections.Counter(un).most_common(3)),whole_stack_move=str(tuple(J['whole_stack'])),terrain_dy=J['absolute'].get('dy'),terrain_dx=J['absolute'].get('dx'),affected=sum(mv)>=max(3,.01*len(mv))))
if rows:
    with open(F+'out/grid_check.csv','w',newline='') as g: w=csv.DictWriter(g,rows[0]); w.writeheader(); w.writerows(rows)
if __name__=='__main__':
    for r in rows: print(r['case'][:18],r['frame'][:4],r['pairs'],'labels',r['different_grid_labels'],'off',r['pairs_offset_from_majority'],'unw!=cc',r['phase_and_coherence_disagree'],r['coherence_offsets'][:70],'whole',r['whole_stack_move'],'terrain',r['terrain_dy'] and round(r['terrain_dy'],2),r['terrain_dx'] and round(r['terrain_dx'],2),'AFFECTED' if r['affected'] else '')
    q=[r for r in rows if not r['case'].startswith('langtang')]; print('stacks',len(q),'affected',sum(r['affected'] for r in q),'whole moved',sum(r['whole_stack_move']!='(0, 0)' for r in q),'pairs',sum(r['pairs'] for r in q),'off',sum(r['pairs_offset_from_majority'] for r in q))
