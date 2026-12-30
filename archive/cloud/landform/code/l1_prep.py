"""Heights before the collapse, ice, slope and the steepest-cell rule, per region. No landform measure here."""
import sys; sys.path.insert(0,'./work/results/landform/code')
from lib import *; import pandas as pd, time
P='./work/packet/'; G=pd.read_parquet(P+'ground.parquet'); W=D/'work'; W.mkdir(exist_ok=True)
C0={'STE':(60.15,-140.4),'GLBA':(58.65,-137.0),'CHU':(61.125,-147.55)}
OK=[1,2,3,4,5,7,9]     # Copernicus: TanDEM-X itself plus fills that were all measured before 2015; 0 void, 6 (1 km class GMTED) and 8 (undated) are missing
def region_grid(r):
    k=G[G.region==r]; m=15300; x0=np.floor((k.x.min()-m)/90)*90; x1=np.ceil((k.x.max()+m)/90)*90; y1=np.ceil((k.y.max()+m)/90)*90; y0=np.floor((k.y.min()-m)/90)*90
    return Grid(*C0[r],x0,y1,int((x1-x0)/90),int((y1-y0)/90))
def derive(Z,g,regs,f):
    gid,ids,th=ice(g,regs); S,n,e=slope_aspect(Z); sn=snap(S,*[a.astype('i4') for a in disk(500)])
    isice=gid>=0; di=ndi.distance_transform_edt(~isice)*RES if isice.any() else np.full(g.shape,1e5)
    dy,dx=disk(250); K=np.zeros((7,7)); K[dy+3,dx+3]=1; fr=ndi.convolve(isice.astype('f4'),K/K.sum(),mode='nearest')
    np.savez(f,Z=Z,gid=gid,ids=np.array(ids),th=th,S=S,N=n,E=e,sn=sn,di=di.astype('f4'),fr=fr,grid=np.array([*map(float,(g.lat0,g.lon0,g.x0,g.y0,g.nx,g.ny))]))
if __name__=='__main__':
    for r in C0:
        t=time.time(); g=region_grid(r); g.lat0,g.lon0=C0[r]
        if r=='GLBA': a=srtm(g,1); b=srtm(g,3); Z=np.where(np.isfinite(a),a,b)
        else: Z=cop(g,OK)
        derive(Z,g,['01'],W/f'{r}.npz'); print(r,g.shape,'missing share of grid',np.isnan(Z).mean().round(3),round(time.time()-t),'s')
