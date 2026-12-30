"""Map quality, three ways out, time available, what would help. Reads the frozen config; writes data/model.pkl and escape_settlements.csv."""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from geo import *
import csv,time
from shapely import line_locate_point
def near_share(o,xy):
    ls=[LineString(line(o,w)) for w in o['way'].values() if walkable(w['tags']) and line(o,w) is not None]
    if not ls or not len(xy): return np.full(len(xy),np.inf)
    st=STRtree(ls); g=shapely.points(xy); i,d=st.query_nearest(g,return_distance=True,all_matches=False); r=np.full(len(xy),np.inf); r[i[0]]=d; return r
def pick(xy,T,z,Tc,X,B,Tn,net,ok,floor=True):
    """value at each building's own cell. Only a building whose cell cannot be walked (too steep in the 30 m heights, or river) starts from
    the best walkable cell or path point within 30 m, with the climb there counted. Unreachable stays infinite."""
    c,r=(~T)*(xy[:,0],xy[:,1]); c=c.astype(int);r=r.astype(int); k0=r*NX+c; t=Tc[k0].copy(); x=X[k0].copy(); b=B[k0].copy(); okr=ok.ravel(); zr=z.ravel()
    kd=cKDTree(net['xy']) if Tn is not None and len(net['xy']) else None; moved=0
    for q in np.flatnonzero(~okr[k0]):
        best=(np.inf,0,0); moved+=1
        for dr in range(-3,4):
            for dc in range(-3,4):
                d=math.hypot(dr,dc)*CS; a,e=r[q]+dr,c[q]+dc
                if 0<d<=30 and 0<=a<NY and 0<=e<NX and np.isfinite(Tc[a*NX+e]):
                    k=a*NX+e; v=Tc[k]+cost(d,zr[k]-zr[k0[q]],floor=floor)
                    if v<best[0]: best=(v,X[k],B[k])
        if kd is not None:
            for n in kd.query_ball_point(xy[q],30):
                d=max(1.,math.dist(xy[q],net['xy'][n])); v=Tn[n]+cost(d,net['z'][n]-zr[k0[q]],floor=floor)
                if v<best[0]: best=(v,net['_X'][n],net['_B'][n])
        t[q],x[q],b[q]=best
    return t,x,b
def run(i,s):
    z,sl,T=dem(s); o=osm(i,'before'); L,P,bad=rivers(o); M=main_river(L); pts,lev=level(z,T,M); hand,Z=zones(z,T,pts,lev); net=network(o,z,T,L,P)
    riv=rasterize([(LineString(a),1) for _,_,a in L]+[(p,1) for p in P if not p.is_empty],(NY,NX),transform=T,all_touched=True,fill=0).astype(bool)
    xy,src=buildings(i,s,o); c,r=(~T)*(xy[:,0],xy[:,1]); cell=r.astype(int)*NX+c.astype(int); bh=hand.ravel()[cell]
    res=dict(name=s['name'],xy=xy,src=src,hand=bh,near_before=near_share(o,xy),near_now=near_share(osm(i,'now'),xy),T=T,main=[q[2] for q in M],bad_water=bad,times={},stat=dict(river_lines=len(L),river_polys=len(P),nodes=len(net['cell'])))
    oka=(sl<=C['a_max_slope_deg'])&~riv; okb=(sl<C['offpath_max_slope_deg'])&~riv
    for h in C['heights_m']:
        fz,sf=Z[h]; res['times'][h]=t={}; t['zone']=fz.ravel()[cell]
        zc=fz.ravel()[net['cell']]; fl=(net['cross']|(2*(zc[net['src']]|zc[net['adj']])).astype('u1')).astype('u1')
        def go(ok,K,drop,floor=True):
            Tc,X,B,Tn,XN,BN=solve(z,ok,sf,K,net,fl,drop,floor=floor); net['_X'],net['_B']=XN,BN
            return pick(xy,T,z,Tc,X,B,Tn if K>=0 else None,net,ok,floor)
        t['a']=go(oka,-1,0)[0]; t['b'],t['cross'],t['bank']=go(okb,20,0); t['c']=go(okb,20,3)[0]; t['c1']=go(okb,20,1)[0]; t['a35']=go(okb,-1,0)[0]
        for m in C['offpath_sensitivity_m']: t['b%d'%m]=go(okb,m//5,0)[0]; t['c%d'%m]=go(okb,m//5,3)[0]
        t['a_nofloor']=go(oka,-1,0,floor=False)[0]; t['c_nofloor']=go(okb,20,3,floor=False)[0]
    pickle.dump(dict(z=z,sl=sl,hand=hand,Z=Z,riv=riv,net=net),open(R+'/data/ground_%02d.pkl'%i,'wb')); return res
def job(i):
    f=R+'/data/res_%02d.pkl'%i; t0=time.time(); q=run(i,C['settlements'][i]); pickle.dump(q,open(f,'wb')); m=q['times'][20]; zc=m['zone']
    return ' '.join(map(str,[q['name'],'bld',len(q['xy']),'<30m',int((q['hand']<30).sum()),'zone20',int(zc.sum()),'med a/b/c min',*[round(float(np.median(m[k][zc]))/60,1) if zc.any() else None for k in 'abc'],q['stat'],'badwater',q['bad_water'],round(time.time()-t0),'s']))
if __name__=='__main__':
    from multiprocessing import get_context
    with get_context('fork').Pool(2) as p:
        for r in p.imap(job,range(len(C['settlements']))): print(r,flush=True)
    pickle.dump([pickle.load(open(R+'/data/res_%02d.pkl'%i,'rb')) for i in range(len(C['settlements']))],open(R+'/data/model.pkl','wb'))
