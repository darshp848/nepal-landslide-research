"""Protocol part 2, secondary measure (5): the same comparison with MEASURABLE = map A or map C (>= 25 % of the outline and >= 4 px). Controls matched as before, with coverage = share of pixels having map A or C.
Watch-listed: flagged clusters (frozen rule) cover >= 25 % of the outline's measured (A or C) pixels, or >= 4 pixels. Writes out/results_AC_raw.json"""
import sys,os,json; sys.path.insert(0,'./work/fvc/code'); from fv_lib import *; import g5_controls as g5
def score2(idx,M,k,lab,slope):
    o=g5.score(idx,M,k,lab,slope); r,c=idx; m=np.isfinite(M[f'rA{k}'][r,c])|np.isfinite(M[f'rC{k}'][r,c]); o['measurable']=o['measurable_AorC']; o['measurable_share']=float(m.mean())
    for nm in lab: h=o[nm+'_px']; o[nm]=bool(h>0 and (h>=.25*max(m.sum(),1) or h>=4))
    return o
def main(ids):
    known=json.load(open(F+'work/known_failures.json')); fn=F+'out/results_AC_raw.json'; RES=json.load(open(fn)) if os.path.exists(fn) else {}
    for id in ids:
        g=np.load(f'{F}geom/{id}.npz'); J=json.load(open(f'{F}geom/{id}.json')); M=dict(np.load(f'{F}maps/{id}.npz')); g={k:g[k] for k in ('mask','slope','E','N','dem','glac','T0')}; sl=np.nan_to_num(g['slope']); L={k:{nm:flag(M[f'rA{k}'],M[f'sA{k}'],M[f'rC{k}'],M[f'sC{k}'],sl,sg,kk)[0] for nm,sg,kk in (('flagged',1,1.),('reversed',-1,1.),('flagged_loose',1,.75),('reversed_loose',-1,.75))} for k in (0,1,2)}
        idx=np.nonzero(g['mask']); X=dict(case={k:score2(idx,M,k,L[k],sl) for k in L},controls=[])
        if X['case'][0]['measurable']:
            Q=dict(M); Q['rA0']=np.where(np.isfinite(M['rA0'])|np.isfinite(M['rC0']),1.,np.nan); C,v,n=g5.controls(id,g,J,Q,known); X['target']=v
            for c in C: i=c.pop('idx'); c['s']={k:score2(i,M,k,L[k],sl) for k in L}; X['controls'].append(c)
        RES[id]=X; json.dump(RES,open(fn,'w')); c=X['case'][0]; print(id,'measurable A or C',c['measurable'],round(c['measurable_share'],2),'controls',len(X['controls']),flush=True)
if __name__=='__main__': main(sys.argv[1:])
