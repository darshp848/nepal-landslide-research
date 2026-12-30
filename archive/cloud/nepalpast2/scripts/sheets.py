"""Contact sheets: for each place five crops (the most bare clear image of the five seasons before, last clear before, first clear after, next clear after, about a year after)."""
import json,numpy as np,cv2,datetime as dt
class Region:
    def __init__(s,d):
        s.d=d; s.m=json.load(open(d+'/meta.json')); s.b=json.load(open(d+'/br_meta.json')); s.X=np.load(d+'/stack.npy',mmap_mode='r')
        s.day=np.array([dt.date.fromisoformat(x).toordinal() for x in s.b['dates']]); s.idx=s.b['idx']
    def crop(s,k,cx,cy,half,px):
        h,w=s.m['h'],s.m['w']; r0,c0=int(cy-half),int(cx-half); n=int(2*half); o=np.zeros((n,n,4),np.uint8)
        a0,a1,b0,b1=max(0,r0),min(h,r0+n),max(0,c0),min(w,c0+n)
        if a1>a0 and b1>b0: o[a0-r0:a1-r0,b0-c0:b1-c0]=s.X[s.idx[k],a0:a1,b0:b1]
        ok=(o[...,0]>0)&(o[...,0]<255); f=o.astype(np.float32)/250; rgb=np.stack([f[...,3]*1.6,f[...,2],f[...,0]],-1)
        im=(255*np.sqrt(np.clip(rgb/1.05,0,1))).astype(np.uint8); im[o[...,0]==255]=(255,200,255); im[o[...,0]==0]=(0,0,0)
        return cv2.resize(im,(px,px),interpolation=cv2.INTER_AREA if n>px else cv2.INTER_LINEAR),ok
    def use(s,cx,cy,half,mask=None,k0=0,k1=None):
        """share of clear pixels (inner half of crop) for each scene"""
        r0,r1,c0,c1=[int(v) for v in (cy-half*.45,cy+half*.45,cx-half*.45,cx+half*.45)]; h,w=s.m['h'],s.m['w']
        r0,r1,c0,c1=max(0,r0),min(h,r1+1),max(0,c0),min(w,c1+1); st=max(1,(r1-r0)//12); out=np.zeros(len(s.idx))
        for k in range(len(s.idx)):
            p=s.X[s.idx[k],r0:r1:st,c0:c1:st]; g,n,sw=p[...,0].astype(float),p[...,2],p[...,3]
            nd=(g-sw)/(g+sw+1); out[k]=((g>0)&(g<255)&~((nd<.4)&(n>100)&(sw>62))).mean()
        return out
    def bare(s,cx,cy,half,last,first,u,back=1900):
        """the clear scene of the seasons before the break in which the place was most free of snow (shows rock that was always there)"""
        fy=dt.date.fromordinal(first).timetuple().tm_yday; best=(-1,None); h,w=s.m['h'],s.m['w']
        r0,r1,c0,c1=[int(v) for v in (cy-half*.6,cy+half*.6,cx-half*.6,cx+half*.6)]; r0,r1,c0,c1=max(0,r0),min(h,r1),max(0,c0),min(w,c1); st=max(1,(r1-r0)//25)
        for k in np.nonzero(u>=.75)[0]:
            if s.day[k]>last or s.day[k]<last-back: continue
            p=s.X[s.idx[k],r0:r1:st,c0:c1:st].astype(np.float32); g,sw=p[...,0],p[...,3]; ok=(g>0)&(g<255)
            if ok.mean()<.7: continue
            v=(((g-sw)/(g+sw+1)<.4)&(np.maximum(g,p[...,2])<90))[ok].mean()
            if v>best[0]: best=(v,k)
        return best[1]
    def pick(s,last,first,u,mn=.7):
        """scene numbers of the five panels, given ordinal days of last clean and first changed image"""
        d=s.day; good=u>=mn; f=lambda c:(int(c) if c is not None else None)
        def near(t,lo,hi):
            c=[k for k in np.nonzero(good)[0] if lo<=d[k]<=hi]; return min(c,key=lambda k:abs(d[k]-t)) if c else None
        a1=[k for k in np.nonzero(good)[0] if d[k]>=first]; b1=[k for k in np.nonzero(good)[0] if d[k]<=last]
        A=a1[0] if a1 else None; B=b1[-1] if b1 else None; A2=a1[1] if len(a1)>1 else None
        return [f(near(first-365,first-365-60,first-365+60) or near(first-730,first-730-60,first-730+60)),f(B),f(A),f(A2),f(near(first+365,first+365-60,first+365+60) or near(first+730,first+670,first+790))]
def sheet(rows,path,px=150,cols=2,dates=True):
    """rows: list of (label, [panel images], [captions]); writes one jpg"""
    P=max(len(r[1]) for r in rows); H=px+16; W=cols*(P*(px+2)+10); nr=int(np.ceil(len(rows)/cols)); S=np.full((nr*(H+4),W,3),30,np.uint8)
    for i,(lab,ims,cap) in enumerate(rows):
        y=(i//cols)*(H+4); x=(i%cols)*(P*(px+2)+10)
        for j,im in enumerate(ims):
            S[y+16:y+16+px,x+j*(px+2):x+j*(px+2)+px]=im if im is not None else 60
            cv2.putText(S,(lab+' ' if j==0 else '')+(cap[j] or ''),(x+j*(px+2)+2,y+12),cv2.FONT_HERSHEY_SIMPLEX,.40,(255,255,0) if j==0 else (220,220,220),1,cv2.LINE_AA)
    cv2.imwrite(path,S[...,::-1],[cv2.IMWRITE_JPEG_QUALITY,88])
def tick(im,q=0.12):
    """small corner marks showing the place in the centre (box half-size q of the crop)"""
    n=im.shape[0]; a,b=int(n*(.5-q)),int(n*(.5+q)); L=max(4,n//25)
    for (x,y,sx,sy) in ((a,a,1,1),(b,a,-1,1),(a,b,1,-1),(b,b,-1,-1)): cv2.line(im,(x,y),(x+sx*L,y),(255,255,0),1); cv2.line(im,(x,y),(x,y+sy*L),(255,255,0),1)
    return im
def row(reg,label,cx,cy,half,last,first,px=150,showdates=True):
    u=reg.use(cx,cy,half); K=reg.pick(last,first,u); b=reg.bare(cx,cy,half,last,first,u); K[0]=b if b is not None else K[0]; ims=[];cap=[]
    for k in K:
        if k is None: ims.append(None);cap.append('none'); continue
        im,_=reg.crop(k,cx,cy,half,px); ims.append(im); cap.append(reg.b['dates'][k] if showdates else '')
    q=.0
    return (label,[tick(i,.25) if i is not None else None for i in ims],cap),K
