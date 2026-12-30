"""Group break pixels of one year into objects and describe them. usage: objects.py DIR  -> DIR/objects.pkl, DIR/labels/Y.npz"""
import sys,json,os,numpy as np,cv2,pandas as pd,scipy.ndimage as nd
TA=80; TH=125; TB=110; MINPX=60          # score cuts (of 200) and smallest patch, 60 px = 0.054 km2
def load(d):
    m=json.load(open(d+'/meta.json')); b=json.load(open(d+'/br_meta.json'))
    br={k:np.load(f'{d}/br_{k}.npy',mmap_mode='r') for k in ('A','Pre','Post','la','fa','dn','B','lb','fb','Old','Nob','Pmx','Nx','nds','ngr','brt')}
    an=np.load(d+'/anc.npz'); return m,b,br,{k:an[k] for k in an.files}
def run(d,dom=None):
    m,b,br,an=load(d); H,W=m['h'],m['w']; slope,ice,dem=an['slope'],an['ice'],an['dem']
    dem=dem.astype(np.float32); steep=slope>=35; ds=cv2.distanceTransform((~steep).astype(np.uint8),cv2.DIST_L2,5).astype(np.float32)*30.0
    di=cv2.distanceTransform((ice==0).astype(np.uint8),cv2.DIST_L2,5).astype(np.float32)*30.0
    if dom is None: dom=di<=3000
    k3=np.ones((3,3),np.uint8); os.makedirs(d+'/labels',exist_ok=True); rows=[]
    Y=br['A'].shape[0]; day=np.array([np.datetime64(x).astype(int) for x in b['dates']])
    for y in range(2,Y):
        A=np.array(br['A'][y]); B=np.array(br['B'][y]); old1=np.array(br['Old'][y-1]).astype(np.float32); old1[old1==255]=0
        o2=np.array(br['Old'][y-2]).astype(np.float32); o2[o2==255]=0; old1=np.maximum(old1,o2)
        chs=[('A',(A>=TA)),('H',(A>=TH)),('B',(B>=TB)&(A<TA))]
        act=cv2.blur((A>=TA).astype(np.float32),(201,201)); actB=cv2.blur((B>=TB).astype(np.float32),(201,201))
        labs={}
        for ch,M in chs:
            M=(M&dom).astype(np.uint8); M=cv2.morphologyEx(M,cv2.MORPH_CLOSE,k3); M=cv2.morphologyEx(M,cv2.MORPH_OPEN,k3)
            n,lab,st,cen=cv2.connectedComponentsWithStats(M,connectivity=8)
            good=[i for i in range(1,n) if st[i,4]>=MINPX]; keep=np.zeros(n,np.int32); 
            for c,i in enumerate(good): keep[i]=c+1
            LL=keep[lab]; labs[ch]=LL
            S=A if ch!='B' else B; LA=np.array(br['la' if ch!='B' else 'lb'][y]); FA=np.array(br['fa' if ch!='B' else 'fb'][y])
            Pre=np.array(br['Pre'][y]);Post=np.array(br['Post'][y]);DN=np.array(br['dn'][y]);Nb=np.array(br['Nob'][y]);EX={k:np.array(br[k][y]).astype(np.float32) for k in ('Pmx','Nx','nds','ngr','brt')}; EX['Nx'][EX['Nx']==255]=np.nan
            for c,i in enumerate(good):
                x,yy,ww,hh,ar=st[i]; P=12; a0,a1,b0,b1=max(0,yy-P),min(H,yy+hh+P),max(0,x-P),min(W,x+ww+P); sl=np.s_[a0:a1,b0:b1]
                q=LL[sl]==c+1; ring=(cv2.dilate(q.astype(np.uint8),np.ones((13,13),np.uint8))>0)&~q; s=S[sl]; z=dem[sl]; v=s[q]
                core=q&(s>0); la=LA[sl][core]; fa=FA[sl][core]
                cnt,_=cv2.findContours(q.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); C=max(cnt,key=len)
                per=cv2.arcLength(C,True); hull=cv2.contourArea(cv2.convexHull(C))+1; yy_,xx_=np.nonzero(q)
                ev=np.sqrt(np.maximum(np.linalg.eigvalsh(np.cov(np.vstack([xx_,yy_]))),.01)); dl,df=day[la],day[fa]
                # height fall along the long axis; steep ground above the object within 600 m
                wide=np.s_[max(0,yy-34):min(H,yy+hh+34),max(0,x-34):min(W,x+ww+34)]; zt=np.percentile(z[q],80)
                up=(dem[wide]>zt)&steep[wide]; rise=dem[wide].max()-zt; ex={k:(float(np.nanmean(EX[k][sl][q])) if np.isfinite(EX[k][sl][q]).any() else -1.) for k in EX}
                rows.append(dict(ex,up=up.mean(),rise=rise,ch=ch,y=y+b['y0'],lab=c+1,px=int(ar),cx=cen[i][0],cy=cen[i][1],x=int(x),yy=int(yy),ww=int(ww),hh=int(hh),
                  s_mean=v.mean(),s_p25=np.percentile(v,25),pre=Pre[sl][q].mean(),post=Post[sl][q].mean(),dnir=DN[sl][q].mean(),dnir_sd=DN[sl][q].std(),
                  edge=v.mean()-s[ring].mean(),ringhi=(s[ring]>=TA).mean(),ringold=old1[sl][ring].mean()/200,oldin=old1[sl][q].mean()/200,
                  comp=4*np.pi*ar/per**2,solid=ar/hull,elong=ev[1]/ev[0],lenm=ev[1]*4*30,slope=slope[sl][q].mean(),flat=(slope[sl][q]<20).mean(),st35=(slope[sl][q]>=35).mean(),
                  drop=np.percentile(z[q],97)-np.percentile(z[q],3),dst=ds[sl][q].min(),dstm=np.median(ds[sl][q]),icefr=ice[sl][q].mean(),elev=np.median(z[q]),
                  act=(act if ch!='B' else actB)[int(cen[i][1]),int(cen[i][0])],nobs=Nb[sl][q].mean(),
                  datesd=min(df.std(),400),gap=float(np.median(df-dl)),last=int(np.median(dl)),first=int(np.median(df)),lastmax=int(np.percentile(dl,90)),firstmin=int(np.percentile(df,10))))
        np.savez_compressed(f'{d}/labels/{y+b["y0"]}.npz',**labs)
    R=pd.DataFrame(rows); R['last']=pd.to_datetime(R['last'],unit='D'); R['first']=pd.to_datetime(R['first'],unit='D')
    R.to_pickle(d+'/objects.pkl'); print(d,len(R),R.groupby('ch').size().to_dict(),flush=True); return R
if __name__=='__main__': run(sys.argv[1])
