"""Before/after image chips (Vantor open data, CC BY-NC 4.0) at bridges mapped before the flood. Contact sheets for checking by eye."""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from geo import *
from s06_check2026 import crossings
import os,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from rasterio.vrt import WarpedVRT
from shapely.geometry import shape
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif',GDAL_HTTP_MULTIRANGE='YES',VSI_CACHE='TRUE')
if os.path.exists('/root/.ccr/ca-bundle.crt'): os.environ['CURL_CA_BUNDLE']='/root/.ccr/ca-bundle.crt'
IT=[q for q in json.load(open(R+'/data/vantor_items.json')) if q['geom'] and q['dt']]
VR={}
def chip(q,x,y,h=130,n=260):
    if q['key'] not in VR: VR[q['key']]=rasterio.open('/vsicurl/'+[u for u in q['href'] if u.endswith('.tif')][0])
    with WarpedVRT(VR[q['key']],crs=CRS,transform=from_origin(x-h,y+h,2*h/n,2*h/n),width=n,height=n,resampling=Resampling.bilinear) as v: return np.moveaxis(v.read([1,2,3]),0,-1)
def best(x,y,ph):
    lo,la=BK.transform(x,y); c=[]
    for q in IT:
        if q['props'].get('phase')!=ph or not shape(q['geom']).contains(Point(lo,la)): continue
        try: a=chip(q,x,y)
        except Exception as e: continue
        nod=(a.max(-1)==0).mean(); cl=((a.min(-1)>200)).mean(); lap=float(np.abs(np.diff(a.astype(float).mean(-1),axis=0)).mean()); c.append((nod*5+cl*3-lap/30,q['dt'][:10],a,nod,cl))
    c=[k for k in c if k[3]<.3]; return min(c,key=lambda k:k[0]) if c else None
if __name__=='__main__':
    B=[];done=set()
    for i in range(6):
        s=C['settlements'][i]; g=pickle.load(open(R+'/data/ground_%02d.pkl'%i,'rb')); T=window(s)[2]; now=osm(i,'now')['way']
        for q in crossings(g['net'],g['Z'],g['hand'],T):
            if q['way'] in done or not q['cross']: continue
            done.add(q['way']); p=q['line'].centroid; w=now.get(q['way']); st='gone' if w is None else 'destroyed tag' if any(a.startswith('destroyed:') for a in w['tags']) else 'mapped'; B.append((s['name'],q,p.x,p.y,st))
    print(len(B)); per=8; os.makedirs(R+'/data/chips',exist_ok=True); idx=[]
    for k in range(0,len(B),per):
        fig,ax=plt.subplots(2,per,figsize=(2.6*per,5.6))
        for j in range(per):
            for a in ax[:,j]: a.axis('off')
            if k+j>=len(B): continue
            n,q,x,y,st=B[k+j]; e,f=best(x,y,'pre'),best(x,y,'post')
            for a,c in zip(ax[:,j],(e,f)):
                if c: a.imshow(c[2],extent=(-130,130,-130,130)); L=np.array(q['line'].coords)-[x,y]; a.plot(L[[0,-1],0],L[[0,-1],1],'o',mfc='none',mec='yellow',ms=7); a.set_xlim(-130,130);a.set_ylim(-130,130); a.set_title(c[1],fontsize=7)
            ax[0,j].text(0,150,'#%d %s\n%s %s\nway %d [%s]'%(k+j,n[:14],q['hw'],q['name'][:16].encode('ascii','ignore').decode(),q['way'],st),fontsize=6.5,ha='center'); idx.append((k+j,n,q['way'],st,e[1] if e else None,f[1] if f else None))
        fig.savefig(R+'/data/chips/sheet_%02d.jpg'%(k//per),dpi=95); plt.close(fig); print('sheet',k//per,flush=True)
    json.dump(idx,open(R+'/data/chips/index.json','w'))
