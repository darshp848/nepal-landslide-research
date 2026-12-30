"""Blind sheets from candidates + decoys. usage: blind.py DIR MODEL OUT YEAR0 YEAR1 NBLANK NKNOWN SEED [HULLSHP]  -> OUT/sheetNN.jpg, OUT_key.pkl (not to be opened before reading)"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import cands,sheets,match,numpy as np,pandas as pd,cv2,json
def blanks(reg,d,S,n,rng,y0,y1,ok):
    """unflagged places: outline borrowed from a candidate and moved to random ground near ice in a random season with no break there"""
    A=np.load(d+'/br_A.npy',mmap_mode='r'); B=np.load(d+'/br_B.npy',mmap_mode='r'); base=reg.b['y0']; sy=np.array([int(x[:4]) if int(x[5:7])>=4 else int(x[:4])-1 for x in reg.b['dates']]); out=[]; ys,xs=np.nonzero(ok[::10,::10])
    while len(out)<n:
        o=S.iloc[rng.integers(len(S))]; k=rng.integers(len(ys)); cy,cx=int(ys[k]*10),int(xs[k]*10); y=int(rng.integers(y0,y1+1)); r=max(o.ww,o.hh)//2+3
        h,w=ok.shape
        if cy<r or cx<r or cy+r>=h or cx+r>=w: continue
        if (A[y-base,cy-r:cy+r,cx-r:cx+r]>=80).mean()>.02 or (B[y-base,cy-r:cy+r,cx-r:cx+r]>=110).mean()>.02: continue
        half=max(45,.85*max(o.ww,o.hh)); u=reg.use(cx,cy,half); g=np.nonzero(u>=.7)[0]; f=[i for i in g if sy[i]==y and (g<i).any()]
        if not f: continue
        a=f[rng.integers(len(f))]; p=g[g<a][-1]; out.append((o,cx,cy,half,int(reg.day[p]),int(reg.day[a])))
    return out
def build(d,model,out,y0,y1,nb,nk,seed,hull=None,only=None,W=None,cols=2):
    rng=np.random.default_rng(seed); reg=sheets.Region(d); os.makedirs(out,exist_ok=True)
    R=cands.score(d,model); Q=pd.read_pickle(d+'/objects.pkl'); S=pd.concat([cands.select(R),cands.selectB(Q).assign(p=0.0)]); S=S[(S.y>=y0)&(S.y<=y1)]
    if hull is not None: import shapely; S=S[shapely.contains_xy(hull,reg.m['transform'][2]+30*S.cx,reg.m['transform'][5]-30*S.cy)]
    if only is not None: S=only(S)
    S=cands.group(S); S.to_pickle(out+'_patches.pkl'); T=S.loc[S.grp.unique()]; rows=[]
    for i,o in T.iterrows(): rows.append(('cand',int(i),lambda l,o=o:cands.item(reg,d,o,l)[0]))
    if nb:
        import scipy.ndimage as nd; an=np.load(d+'/anc.npz'); ok=cv2.distanceTransform((an['ice']==0).astype(np.uint8),cv2.DIST_L2,5)*30<=1000
        for (o,cx,cy,half,l0,f0) in blanks(reg,d,T,nb,rng,y0,y1,ok):
            def f(l,o=o,cx=cx,cy=cy,half=half,l0=l0,f0=f0):
                (lab,ims,cap),K=sheets.row(reg,l,cx,cy,half,l0,f0,128,False); ims=[None if k is None else reg.crop(k,cx,cy,half,128)[0] for k in K]
                im=ims[2].copy() if ims[2] is not None else np.zeros((128,128,3),np.uint8); cv2.drawContours(im,cands.outline(reg,d,o,o.x+o.ww/2,o.yy+o.hh/2,half,128),-1,(255,255,0),1)
                return (l,ims+[im],['']*5+['%.1fkm'%(2*half*.03)])
            rows.append(('blank',-1,f))
    if nk:
        gd=W+'/glba2'; gr=sheets.Region(gd); C=pd.read_pickle(gd+'/cv.pkl'); C=C[(C.pos==1)&(C.px>=111)].sample(nk,random_state=seed)
        for i,o in C.iterrows(): rows.append(('known',int(i),lambda l,o=o:cands.item(gr,gd,o,l)[0]))
    order=rng.permutation(len(rows)); key=[]; items=[]
    for n,j in enumerate(order): kind,i,f=rows[j]; key.append((n+1,kind,i)); items.append(f(str(n+1)))
    P=cands.sheets_for(items,out+'/sheet'); pd.DataFrame(key,columns=['n','kind','obj']).to_pickle(out+'_key.pkl'); print('sheets',len(P),'places',len(items)); return S
if __name__=='__main__':
    d,model,out,y0,y1,nb,nk,seed=sys.argv[1:9]; W=os.path.dirname(os.path.abspath(d)); hull=None
    if len(sys.argv)>9: g=match.ste(W).to_crs(json.load(open(d+'/meta.json'))['epsg']); hull=g.union_all().convex_hull
    build(d,model,out,int(y0),int(y1),int(nb),int(nk),int(seed),hull,W=W)
