"""End-to-end test on the already opened Nepal window: geometry, maps, controls and scoring code (no new candidate touched)."""
import sys,os,json,shutil; sys.path.insert(0,'./work/fvc/code'); import g2_geom as g2; from fv_lib import *; import geopandas as gpd; from shapely.geometry import mapping
CA='/root/claude-science-work/claude-042486f3/.cache'; fr=['121D_06267_131313','019D_06217_131313']; id='nepal_test'
p=gpd.read_file('./work/packet/source_refined.geojson'); s=p[p.zone=='scar'].geometry.union_all()
g2.C[id]=dict(id=id,date='2024-08-26'); 
for f in fr: g2.PR[f]=sorted(x[:-4] for x in os.listdir(f'{CA}/ifg/{f}') if 'tmp' not in x)
g2.s3=lambda i,c:fr; g2.main(id,dict(lon=85.527,lat=28.288,geom=mapping(s)))
J=json.load(open(f'{F}geom/{id}.json')); J['use']=J['s5_pass']; json.dump(J,open(f'{F}geom/{id}.json','w')); g=np.load(f'{F}geom/{id}.npz'); H,W=g['dem'].shape; z=np.load(CA+'/geom.npz'); T=z['tr']
dc=int(round((g['T0'][2]-T[2])/T[0])); dr=int(round((g['T0'][5]-T[5])/T[4])); print('offset of the new window',dr,dc,(H,W))
for f in fr:
    dd=f'{F}raw/{id}/{f}'; os.makedirs(dd,exist_ok=True); P=[x for x in g2.PR[f] if days(x)<=96 or 300<=days(x)<=430]; json.dump(P,open(dd+'/pairs.json','w')); U=np.lib.format.open_memmap(dd+'/u.npy','w+','f4',(len(P),H,W)); Cc=np.lib.format.open_memmap(dd+'/c.npy','w+','u1',(len(P),H,W))
    for i,x in enumerate(P):
        q=np.load(f'{CA}/ifg/{f}/{x}.npz'); r0,c0=max(0,-dr),max(0,-dc); a=q['unw'][max(dr,0):dr+H,max(dc,0):dc+W]; b=q['cc'][max(dr,0):dr+H,max(dc,0):dc+W]; U[i,r0:r0+a.shape[0],c0:c0+a.shape[1]]=a; Cc[i,r0:r0+a.shape[0],c0:c0+a.shape[1]]=b
    np.save(dd+'/st.npy',np.ones(len(P),'u1'))
open(f'{F}raw/{id}.ready','w').write('')
