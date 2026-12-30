
"""python stack.py AOI outdir : build yearly composites for every block of an area. Resumable."""
import sys,json,os,time,glob
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from nplib import *
import geopandas as gpd
from rasterio.features import rasterize
def run(cfg,only=None):
    ex=ThreadPoolExecutor(8);ex2=ThreadPoolExecutor(3)
    gl=gpd.read_file(cfg['glaciers'])
    for B in cfg['blocks']:
        if only and B[0] not in only: continue
        b=Block(*B);d=os.path.join(cfg['out'],b.name);os.makedirs(d,exist_ok=True)
        g=gl.cx[b.bbox[0]-.05:b.bbox[2]+.05,b.bbox[1]-.05:b.bbox[3]+.05].to_crs(b.epsg)
        if not os.path.exists(d+'/static.npz'):
            ice=rasterize([(x,1) for x in g.geometry],(b.h,b.w),transform=b.tr,dtype='uint8') if len(g) else np.zeros((b.h,b.w),'uint8')
            pad=150;ip=np.pad(ice,pad);
            if len(g): 
                from affine import Affine as A
                ip=rasterize([(x,1) for x in g.geometry],(b.h+2*pad,b.w+2*pad),transform=b.tr*A.translation(-pad,-pad),dtype='uint8')
            di=cv2.distanceTransform(1-ip,cv2.DIST_L2,5)[pad:-pad,pad:-pad]*30
            if cfg.get('clip'):   # ground outside the searched country strip is treated as far from ice
                cp=gpd.read_file(cfg['clip']).to_crs(b.epsg);inn=rasterize([(x,1) for x in cp.geometry],(b.h,b.w),transform=b.tr,dtype='uint8')
                di=np.where(inn>0,di,99999)
            z=dem(b);sl,asp=slope_aspect(z)
            np.savez_compressed(d+'/static.npz',ice=ice,di=di.astype('float32'),z=z,sl=sl,asp=asp)
        st=np.load(d+'/static.npz');roi=st['di']<=cfg['maxd']
        roi8=cv2.resize(roi.astype(np.uint8),(b.w//8,b.h//8),interpolation=cv2.INTER_NEAREST)>0
        for y in range(cfg['y0'],cfg['y1']+1):
            its0=None
            for wn,d0,d1 in cfg['windows']:
                f='%s/%d%s.npz'%(d,y,wn)
                if os.path.exists(f): continue
                t=time.time()
                its=search('landsat-c2-l2',b.bbox,'%d-%sT00:00:00Z/%d-%sT23:59:59Z'%(y,d0,y,d1),{'eo:cloud_cover':{'lt':cfg['maxcloud']},'platform':{'in':['landsat-4','landsat-5','landsat-7','landsat-8','landsat-9']}})
                its=pick(its,b,roi8,cfg['n'],cfg['ncand'])
                comp,cls,idx,nc,nb,ids=year_composite(its,b,ex)
                comp[:,~roi]=0;cls[~roi]=0
                np.savez_compressed(f+'.tmp.npz',comp=comp,cls=cls,idx=idx,nc=nc,nb=nb,ids=np.array(ids,dtype='U60'));os.replace(f+'.tmp.npz',f)
                print(b.name,y,wn,len(ids),'seen %.2f'%((((cls==1)|(cls==2))&roi).sum()/max(1,roi.sum())),'%.0fs'%(time.time()-t),flush=True)
if __name__=='__main__':
    cfg=json.load(open(sys.argv[1]));run(cfg,sys.argv[2].split(',') if len(sys.argv)>2 else None)
