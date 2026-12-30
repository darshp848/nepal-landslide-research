"""Rate maps per case at the cut-off and at 1 and 2 years earlier (frozen rule's maps A and C, and the last-365-day minus earlier rate). Deletes the raw window afterwards. argv: ids"""
import sys,os,json,time,gc,shutil; sys.path.insert(0,'./work/fvc/code'); from fv_lib import *; from h4_align import *; from h5_absolute import absolute
def main(id):
    t0=time.time(); J=json.load(open(f'{F}geom/{id}.json')); g=np.load(f'{F}geom/{id}.npz'); G={k:g[k] for k in ('dem','slope','glac')}; G['slope']=np.nan_to_num(G['slope']); S=Proc(G,J['px_e'],J['px_n']); cut0=dt.datetime.strptime(J['cut'],'%Y-%m-%d'); mask=g['mask']; MM={0:{},1:{},2:{}}; geo={}; info={}
    for f in J['use']:
        dd=f'{F}raw/{id}/{f}'; P=json.load(open(dd+'/pairs.json')); st=np.load(dd+'/st.npy')==1; idx=np.flatnonzero(st)
        if st.sum()<100: info[f]='fewer than 100 readable pairs'; continue
        u=np.load(dd+'/u.npy',mmap_mode='r')[idx].astype('f4'); c=np.array(np.load(dd+'/c.npy',mmap_mode='r')[idx]); P=[P[i] for i in idx]; geo[f]=(g['cl_'+f],g['ss_'+f])
        tg=json.load(open(dd+'/tags.json')) if os.path.exists(dd+'/tags.json') else {}; lb=lambda p,k:(lambda v:'?' if v is None else f"{v[0]:.4f},{v[1]:.4f},{v[3]},{v[2]*1000:.4f}")(tg.get(f'{p}|{k}')); lu=[lb(p,'unw') for p in P]; lc=[lb(p,'cc') for p in P]
        A=align(lambda i:u[i],lambda i:c[i],P,lu,lc)   # one-pixel offsets of single pairs, from content
        for i in range(len(P)): u[i]=move(u[i],A['unw'][i]); c[i]=move(c[i],A['cc'][i])
        k_=np.sort(np.random.default_rng(0).choice(len(P),min(300,len(P)),replace=False)); q_=c[k_].astype('f4'); b_=(q_>0).sum(0); mc=np.where(b_>.3*len(k_),q_.sum(0)/np.maximum(b_,1),np.nan); del q_
        AB=absolute(mc,[G['slope'],g['ss_'+f],g['cl_'+f].astype('f4'),g['E'],g['N']]); w=tuple(int(round(x)) if abs(x)>.75 and AB['r2']>=.01 else 0 for x in (AB['dy'],AB['dx']))   # whole stack against the terrain
        if w!=(0,0):
            for i in range(len(P)): u[i]=move(u[i],w); c[i]=move(c[i],w)
        json.dump(dict(frame=f,n=len(P),whole_stack=w,absolute=AB,pairs=[[p,a,b,list(x),list(y)] for p,a,b,x,y in zip(P,lu,lc,A['cc'],A['unw'])],classes=A['classes'],cc_margin_median=float(np.median(A['cc_margin'])),unw_margin_median=float(np.median(A['unw_margin']))),open(f'{F}align/{id}_{f}.json','w'),default=list)
        nz=(u!=0)[:, mask].mean(); cm=float(c[:,mask].mean()/255); ctl=(G['slope']>=20)&~G['glac']; cc=float(c[:,ctl][:, ::7].mean()/255) if ctl.sum()>7 else None
        try: u,c,ok,P,s1=S.prep(u,c,P)
        except Exception as e: info[f]='prep '+repr(e)[:80]; continue
        info[f]=dict(read=int(st.sum()),missing=int((~st).sum()),kept=len(P),noise_rad=round(float(np.nanmedian(s1)),2) if len(P) else None,coh_outline=round(cm,3),coh_steep=round(cc,3) if cc else None,nonzero_outline=round(float(nz),2))
        for k in (0,1,2):
            cut=cut0-dt.timedelta(365*k); m=np.array([D(p[9:])<=cut for p in P],bool); q=[p for p,x in zip(P,m) if x and days(p)<=96]; nl=sum(D(p[9:])>cut-dt.timedelta(365) for p in q)
            if len(q)<100 or nl<20: continue
            if m.all(): uu,oo,cq,PP=u,ok,c,P
            else: uu,oo,cq,PP=u[m],ok[m],c[m],[p for p,x in zip(P,m) if x]
            o2,bf,nlp=S.loop_mask(uu,oo,PP); M=S.frame_maps(uu,o2,cq,PP,cut); MM[k][f]=M
            if k==0: info[f].update(loops=nlp,bad_loop_share=round(bf,3),pairs96=len(q),pairs96_last=nl,usable_med_outline=float(np.median(M['A']['n'][mask])),sigc=[round(float(M[x]['sigc']),2) for x in ('A','C') if x in M])
            del uu,oo,cq,o2; gc.collect()
        del u,c,ok; gc.collect()
    out={}; nanm=np.full(G['dem'].shape,np.nan,'f4')
    for k in MM:
        for nm in ('A','C'):
            X={f:M[nm] for f,M in MM[k].items() if nm in M}; r,s,n=S.combine(X,geo) if X else (nanm,nanm,nanm*0); out[f'r{nm}{k}'],out[f's{nm}{k}']=r,s
            if nm=='A': out[f'nA{k}']=np.nan_to_num(n).astype('u1')
        X={}
        for f,M in MM[k].items():
            if 'L' in M and 'E' in M: a=M['L']['a']-M['E']['a']; gd=M['L']['good']&M['E']['good']&np.isfinite(a); X[f]=dict(a=a,s=np.hypot(M['L']['s'],M['E']['s']),good=gd,sigc=md(a[gd&S.ctl&(G['slope']>=20)])[1])
        X={f:x for f,x in X.items() if np.isfinite(x['sigc'])}; out[f'd{k}'],out[f'ds{k}']=S.combine(X,geo)[:2] if X else (nanm,nanm)
        out[f'frames{k}']=np.array(list(MM[k]))
    np.savez_compressed(f'{F}maps/{id}.tmp.npz',**out); os.replace(f'{F}maps/{id}.tmp.npz',f'{F}maps/{id}.npz'); json.dump(info,open(f'{F}maps/{id}.json','w'),indent=0)
    shutil.rmtree(f'{F}raw/{id}',ignore_errors=True); os.path.exists(f'{F}raw/{id}.ready') and os.remove(f'{F}raw/{id}.ready'); print(id,'maps done',round(time.time()-t0),'s frames',{k:len(v) for k,v in MM.items()},flush=True)
if __name__=='__main__':
    todo=[i for i in sys.argv[1:] if not os.path.exists(f'{F}maps/{i}.npz')]; idle=0
    while todo and idle<2400:
        r=[i for i in todo if os.path.exists(f'{F}raw/{i}.ready')]
        if not r: time.sleep(5); idle+=5; continue
        idle=0
        try: main(r[0])
        except Exception as e: import traceback; print(r[0],'MAPS ERR',repr(e)[:200],flush=True); traceback.print_exc(); os.rename(f'{F}raw/{r[0]}.ready',f'{F}raw/{r[0]}.failed')
        todo.remove(r[0])
