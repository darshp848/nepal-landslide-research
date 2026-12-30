"""Locate each failure from Sentinel-2 before/after images (red + near infrared change), independent of radar."""
import os,sys,json,requests,numpy as np
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_MAX_RETRY='3',GDAL_CURL_CA_BUNDLE='/root/.ccr/ca-bundle.crt',AWS_NO_SIGN_REQUEST='YES')
import rasterio; from rasterio.warp import transform_bounds,transform; from rasterio.windows import from_bounds
import cv2
S=dict(brienz=(46.673,9.590,'2023-06-01/2023-06-15','2023-06-17/2023-07-31'),achoma=(-15.664,-71.788,'2020-05-15/2020-06-17','2020-06-20/2020-07-31'),
 baige=(31.082,98.703,'2018-07-01/2018-10-09','2018-10-14/2018-12-31'),xinmo=(32.078,103.655,'2017-03-01/2017-06-23','2017-06-25/2017-10-31'),mudcreek=(35.865,-121.432,'2017-04-01/2017-05-19','2017-05-21/2017-07-31'),
 chamoli=(30.376,79.731,'2020-11-15/2021-02-06','2021-02-08/2021-03-31'),cengalo=(46.2945,9.602,'2017-08-01/2017-08-22','2017-08-24/2017-10-10'),joffre=(50.341,-122.447,'2018-08-01/2018-09-30','2019-07-15/2019-09-30'),elliot=(50.905,-124.62,'2020-08-01/2020-10-05','2021-07-10/2021-09-20'))
out={}
for n,(la,lo,a,b) in S.items():
    if len(sys.argv)>1 and n not in sys.argv[1:]: continue
    im=[]; ids=[]
    for rng in (a,b):
        d,e=rng.split('/')
        def q(col): return requests.post('https://earth-search.aws.element84.com/v1/search',json=dict(collections=[col],intersects=dict(type='Point',coordinates=[lo,la]),datetime=f'{d}T00:00:00Z/{e}T23:59:59Z',limit=60),timeout=60).json().get('features',[])
        F=q('sentinel-2-l2a') or q('sentinel-2-l1c'); F=sorted(F,key=lambda f:f['properties'].get('eo:cloud_cover',99))[:6]; best=None
        for f in F:
            try:
                A=f['assets']; r=[]
                for k in ('red','nir'):
                    u=A[k]['href'].replace('s3://sentinel-s2-l1c/','https://sentinel-s2-l1c.s3.amazonaws.com/')
                    with rasterio.open(u) as ds:
                        x,y=transform('EPSG:4326',ds.crs,[lo],[la]); w=from_bounds(x[0]-2500,y[0]-2500,x[0]+2500,y[0]+2500,ds.transform); r.append(ds.read(1,window=w,out_shape=(500,500),boundless=True,fill_value=0).astype('f4'))
                m=np.stack(r); cl=(m[0]>4500).mean()+(m[0]==0).mean()
                if best is None or cl<best[0]: best=(cl,m,f['id'])
                if cl<.03: break
            except Exception as ex: print(n,f['id'],str(ex)[:80])
        if best is None: break
        im.append(best[1]); ids.append((best[2],round(float(best[0]),2)))
    print(n,ids,flush=True)
    if len(im)==2:
        t=[]
        for m in im:
            lohi=np.percentile(m[0][m[0]>0],[2,98]); g=np.clip((m[0]-lohi[0])/(lohi[1]-lohi[0]),0,1)*255; nn=np.clip(m[1]/6000,0,1)*255; t.append(np.dstack([g,g,nn]).astype('u1').copy())
        for k in t:
            for i in range(0,500,100): cv2.putText(k,f'{(i-250)*10}',(i,12),0,.35,(0,255,255),1); cv2.putText(k,f'{(250-i)*10}',(0,i+12),0,.35,(0,255,255),1)
            cv2.drawMarker(k,(250,250),(0,0,255),0,14,1)
        cv2.imwrite(f'./work/work/cache/s2_{n}.png',np.hstack(t)); np.save(f'./work/work/cache/s2_{n}.npy',np.stack(im))
