"""contact sheets: before / event year / next year crops, false colour (SWIR1, NIR, red): snow and ice blue, rock and debris brown-pink, plants green."""
import numpy as np,cv2,os
_c={}
W='a'
def comp(d,y,cache=True):
    """y is (year, window)"""
    f='%s/%d%s.npz'%((d,)+tuple(y))
    if (d,y) in _c: return _c[(d,y)]
    if not os.path.exists(f): return None
    z=np.load(f);r=(z['comp'],z['cls'])
    if len(_c)>10: _c.pop(next(iter(_c)))
    _c[(d,y)]=r;return r
def crop(d,y,cy,cx,half,px,mode='fc'):
    q=comp(d,y)
    if q is None: return np.full((px,px,3),60,np.uint8),0
    a,cls=q;cy,cx=int(round(cy)),int(round(cx));H,W=cls.shape;o=np.zeros((6,2*half,2*half),np.uint8)
    y0,x0=cy-half,cx-half;Y0,Y1,X0,X1=max(0,y0),min(H,y0+2*half),max(0,x0),min(W,x0+2*half)
    if Y1<=Y0 or X1<=X0: return np.full((px,px,3),60,np.uint8),0
    o[:,Y0-y0:Y1-y0,X0-x0:X1-x0]=a[:,Y0:Y1,X0:X1];cc=cls[Y0:Y1,X0:X1]
    r=o.astype(np.float32)/250;b=[4,3,2] if mode=='fc' else [2,1,0]
    im=np.stack([r[k] for k in b],-1);sc=np.array([.45,.6,.6]) if mode=='fc' else np.array([.55]*3)
    im=np.clip(im/sc,0,1)**.65;im[o.sum(0)==0]=.25
    im=cv2.resize((im*255).astype(np.uint8),(px,px),interpolation=cv2.INTER_CUBIC)
    return im,float(((cc==1)|(cc==2)).mean())
def pick_year(d,y,w,step,cy,cx,half,maxn=4,need=.55):
    best=(None,0)
    for k in range(1,maxn+1):
        q=comp(d,(y+step*k,w))
        if q is None: continue
        c=q[1][max(0,int(cy)-half//2):int(cy)+half//2,max(0,int(cx)-half//2):int(cx)+half//2]
        v=float(((c==1)|(c==2)).mean()) if c.size else 0
        if v>=need: return y+step*k
        if v>best[1]: best=(y+step*k,v)
    return best[0]
def cell(d,r,px=130):
    """four looks, same season window: two clear earlier years, the candidate year, the next clear year"""
    size=np.sqrt(max(r['px'],1));half=int(np.clip(size*1.5+30,50,170));cy,cx,y,w=r['cy'],r['cx'],int(r['year']),r['win']
    y1=pick_year(d,y,w,-1,cy,cx,half);y2=pick_year(d,y1,w,-1,cy,cx,half) if y1 else None;y3=pick_year(d,y,w,1,cy,cx,half,2,.3);P=[]
    for yy in (y2,y1,y,y3):
        im=np.full((px,px,3),60,np.uint8) if yy is None else crop(d,(yy,w),cy,cx,half,px)[0]
        for (a,b) in (((px//2-5,0),(px//2+5,0)),((px//2-5,px-1),(px//2+5,px-1)),((0,px//2-5),(0,px//2+5)),((px-1,px//2-5),(px-1,px//2+5))): cv2.line(im,a,b,(255,255,0),2)
        P.append(im)
    P[2][:2]=P[2][-2:]=(255,255,0)
    s=np.concatenate([np.pad(p,((0,0),(0,2),(0,0)),constant_values=255) for p in P],1);return s,half*2*.03,(y2,y1,y,y3)
def sheet(items,out,ncol=3,px=126):
    """items: list of (code, blockdir, row dict). Only the code and the width of the crop are written on it."""
    order=sorted(range(len(items)),key=lambda i:(items[i][1],items[i][2]['win'],items[i][2]['year']));cells=[None]*len(items)
    for i in order:
        code,d,r=items[i];s,km,ys=cell(d,r,px);bar=np.zeros((17,s.shape[1],3),np.uint8)
        cv2.putText(bar,'%s   %.1f km wide'%(code,km),(3,13),cv2.FONT_HERSHEY_SIMPLEX,.45,(255,255,255),1,cv2.LINE_AA)
        cells[i]=np.pad(np.concatenate([bar,s],0),((0,4),(0,8),(0,0)),constant_values=255)
    while len(cells)%ncol: cells.append(np.full_like(cells[0],255))
    im=np.concatenate([np.concatenate(cells[i:i+ncol],1) for i in range(0,len(cells),ncol)],0)
    cv2.imwrite(out,im[:,:,::-1]);return im.shape
def cell2(d,r,outline=None,px=122):
    """second reading: two earlier years, both looks of the candidate year, next year, and the candidate look with its outline"""
    size=np.sqrt(max(r['px'],1));half=int(np.clip(size*1.4+26,45,170));cy,cx,y,w=r['cy'],r['cx'],int(r['year']),r['win']
    y1=pick_year(d,y,w,-1,cy,cx,half);y2=pick_year(d,y1,w,-1,cy,cx,half) if y1 else None;y3=pick_year(d,y,w,1,cy,cx,half,2,.3);P=[]
    for k in ((y2,w),(y1,w),(y,'a'),(y,'b'),(y3,w),(y,w)):
        P.append(np.full((px,px,3),60,np.uint8) if k[0] is None else crop(d,k,cy,cx,half,px)[0])
    i=2 if w=='a' else 3;P[i][:3]=P[i][-3:]=(255,255,0)
    if outline is not None:
        Y0,X0,m=outline;c=np.zeros((2*half,2*half),np.uint8);oy,ox=Y0-(int(round(cy))-half),X0-(int(round(cx))-half)
        ys,xs=np.where(m);ys=ys+oy;xs=xs+ox;k=(ys>=0)&(xs>=0)&(ys<2*half)&(xs<2*half);c[ys[k],xs[k]]=1
        c=cv2.resize(c,(px,px),interpolation=cv2.INTER_NEAREST);cs,_=cv2.findContours(c,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE);P[5]=np.ascontiguousarray(P[5]);cv2.drawContours(P[5],cs,-1,(255,255,0),1)
    s=np.concatenate([np.pad(p,((0,0),(0,2),(0,0)),constant_values=255) for p in P],1);return s,half*2*.03
def sheet2(items,out,ncol=2,px=124):
    order=sorted(range(len(items)),key=lambda i:(items[i][1],items[i][2]['year']));cells=[None]*len(items)
    for i in order:
        code,d,r,ol=items[i];s,km=cell2(d,r,ol,px);bar=np.zeros((17,s.shape[1],3),np.uint8)
        cv2.putText(bar,'%s   %.1f km wide'%(code,km),(3,13),cv2.FONT_HERSHEY_SIMPLEX,.45,(255,255,255),1,cv2.LINE_AA)
        cells[i]=np.pad(np.concatenate([bar,s],0),((0,4),(0,8),(0,0)),constant_values=255)
    while len(cells)%ncol: cells.append(np.full_like(cells[0],255))
    im=np.concatenate([np.concatenate(cells[i:i+ncol],1) for i in range(0,len(cells),ncol)],0)
    cv2.imwrite(out,im[:,:,::-1]);return im.shape
