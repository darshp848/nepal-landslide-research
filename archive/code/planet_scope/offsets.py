"""Small serial diagnostic on co-gridded image chips. Positive x east, y north.
Measures local texture displacement in map plane, never ground truth or radar range.
"""
from inspect_clips import *
from scipy.ndimage import gaussian_filter, maximum_filter
from scipy.signal import correlate
from shapely.geometry import shape
from scipy.spatial import cKDTree
patch=region('patch')
scar=region('scar')
ice=rasterize([f['geometry'] for f in json.load(open('data/nisar/rgi7_clip.geojson'))['features']],(N,N),transform=T).astype(bool)
off=~(maximum_filter(scar,size=67)|maximum_filter(ice,size=15))
info={dt:(f,u) for dt,f,u in files()}
def read(date):
    f,u=info[date]
    x=load(f,3).astype('float32')
    clear=(load(u,1)>0)&(load(u,8)==0)&(x>0)
    return gaussian_filter(x,.65)-gaussian_filter(x,3),clear
def ncc(a,b,w):
    # Fixed sample support for every candidate lag. Include only intended terrain.
    w=w.astype(float); a=a.astype(float); b=b.astype(float)
    a=(a-(a*w).sum()/w.sum())*w
    if (a*a).sum()<1:return None
    def dot(i,j): return correlate(i,j,mode='valid',method='fft')
    ss=dot(b*b,w)-dot(b,w)**2/w.sum()
    z=dot(b,a)/np.sqrt(np.maximum(ss,1)*(a*a).sum())
    y,x=np.unravel_index(z.argmax(),z.shape)
    m=z.shape[0]//2
    if min(x,y,2*m-x,2*m-y)==0:return None
    def frac(l,c,r):
        return .5*(l-r)/(l+r-2*c) if l+r<2*c else 0
    return (3*(x-m+frac(*z[y,x-1:x+2])),-3*(y-m+frac(*z[y-1:y+2,x])),z[y,x])
def measure(d1,d2):
    a,ma=read(d1); b,mb=read(d2)
    ok=ma&mb
    rows=[]
    for y in range(48,N-47,48):
        for x in range(48,N-47,48):
            crop=np.s_[y-24:y+24,x-24:x+24]
            inside=patch[crop]
            if inside.mean()>=.30: name='target';w=inside
            elif off[crop].mean()>=.97:name='control';w=off[crop]
            else:continue
            good=ok[crop]&w
            if good.sum()<.75*w.sum():continue
            hit=ncc(a[crop],b[y-30:y+30,x-30:x+30],good)
            if hit is None:continue
            dx,dy,r=hit
            rows.append(dict(start=d1,end=d2,kind=name,x=B[0]+3*x,y=B[3]-3*y,east=round(float(dx),3),north=round(float(dy),3),ncc=round(float(r),4),pixels=int(good.sum())))
    use=[r for r in rows if r['ncc']>=.70]
    def xy(group):return np.array([[r['east'],r['north']] for r in use if r['kind']==group]).reshape(-1,2)
    ctrl=xy('control'); tgt=xy('target')
    out=dict(start=d1,end=d2,clear_pct=round(100*ok[patch].mean(),1),target=len(tgt),controls=len(ctrl),east='',north='',spread='',west_pctl='',tgt_scatter='')
    if len(ctrl)>=8 and len(tgt)>=3:
        bias=np.median(ctrl,axis=0)
        vec=np.median(tgt,axis=0)-bias
        out.update(east=round(vec[0],2),north=round(vec[1],2),spread=round(np.percentile(np.linalg.norm(ctrl-bias,axis=1),95),2),west_pctl=round(100*np.mean((ctrl-bias)[:,0]>vec[0]),1),tgt_scatter=round(np.median(np.linalg.norm(tgt-bias-vec,axis=1)),2))
    print(*out.values())
    return out,rows
pairs=['20240815 20240831','20260812 20260825','20260812 20260823','20260823 20260825','20260807 20260823','20260807 20260812','20260616 20260825']
if __name__=='__main__':
    summary=[];raw=[]
    for pair in pairs:
        if set(pair.split())<=info.keys():
            row,sub=measure(*pair.split());summary.append(row);raw.extend(sub)
    save(summary,'offsets.csv');save(raw,'windows.csv')
