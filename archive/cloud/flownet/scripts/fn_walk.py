
"""Step 5. Walking time from every 30 m cell to ground above several flood heights (Tobler speed, least-time path)."""
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, time; from numba import njit; from scipy.ndimage import uniform_filter; from fn_core import *
C=sys.argv[1]; g=np.load(C+"/grid.npz"); z=g["z"]; h,w=z.shape; hand=g["hand"]; acc=g["acc"]; node=g["node"]
zs=uniform_filter(np.where(np.isfinite(z),z,0),3).astype(np.float32)
@njit
def walk(zs,hand,block,h,w,L,off,climb):
    n=h*w; T=np.full(n,np.inf,np.float32); done=np.zeros(n,np.uint8); cap=20000000; hk=np.empty(cap,np.float32); hi=np.empty(cap,np.int32); m=0
    dy=(-1,-1,-1,0,0,1,1,1); dx=(-1,0,1,-1,1,-1,0,1); zf=zs.ravel()
    def tcost(a,b,dist):
        s=(b-a)/dist; t=dist/(6.0*np.exp(-3.5*abs(s+0.05))*off/3.6)
        if 0<s<=1.0:
            q=(b-a)/climb+dist/1.1
            if q<t: t=q
        if -1.0<=s<0:
            q=dist/0.5
            if q<t: t=q
        return t
    for i in range(n):
        if hand[i]>=L:
            T[i]=0; y=i//w; x=i%w
            if y==0 or x==0 or y==h-1 or x==w-1: continue
            nb=False
            for q in range(8):
                if hand[(y+dy[q])*w+x+dx[q]]<L: nb=True; break
            if not nb: continue
            c=m; m+=1
            while c>0:
                p=(c-1)//2
                if hk[p]<=0: break
                hk[c]=hk[p]; hi[c]=hi[p]; c=p
            hk[c]=0; hi[c]=i
    while m>0:
        t=hk[0]; i=hi[0]; m-=1
        if m>0:
            kv=hk[m]; iv=hi[m]; c=0
            while True:
                a=2*c+1
                if a>=m: break
                if a+1<m and hk[a+1]<hk[a]: a+=1
                if hk[a]>=kv: break
                hk[c]=hk[a]; hi[c]=hi[a]; c=a
            hk[c]=kv; hi[c]=iv
        if done[i]: continue
        done[i]=1; y=i//w; x=i%w
        if t>7200 or block[i]: continue     # a person in the river cell may leave it, but nobody walks through it
        for q in range(8):
            yy=y+dy[q]; xx=x+dx[q]
            if yy<0 or xx<0 or yy>=h or xx>=w: continue
            j=yy*w+xx
            if done[j] or not (hand[j]<L): continue
            nt=t+tcost(zf[j],zf[i],42.43 if dy[q]*dx[q]!=0 else 30.0)
            if nt<T[j] and m<cap-1:
                T[j]=nt; c=m; m+=1
                while c>0:
                    p=(c-1)//2
                    if hk[p]<=nt: break
                    hk[c]=hk[p]; hi[c]=hi[p]; c=p
                hk[c]=nt; hi[c]=j
    return T
LV=[10,20,30,50,80,120]; NB=26; NW=62   # height bins 0..250 by 10 m is too coarse for low flats: use 5 m bins to 125 m
block=(node>=0)&(acc*9e-4>=100); pop=g["pop"].ravel(); cn=g["cn"]; nn=g["dn"].size; out=[]; maps={}
for L in LV:
    t0=time.time(); W=walk(zs,np.where(np.isfinite(hand),hand,1e9).astype(np.float32),block,h,w,float(L),.6,.15)/60
    m=(cn>=0)&(hand<L)&(pop>0); hb=np.minimum((hand[m]/5).astype(int),NB-1); wb=np.minimum(np.where(np.isfinite(W[m]),np.ceil(W[m]),NW-1),NW-1).astype(int)
    H=np.bincount(cn[m].astype(np.int64)*NB*NW+hb*NW+wb,weights=pop[m],minlength=nn*NB*NW).reshape(nn,NB,NW).astype(np.float32); out.append(np.cumsum(np.cumsum(H,1),2))
    q=(g["uA"]>0)&m; ws=np.where(np.isfinite(W[m]),W[m],999); o=np.argsort(ws); cw=np.cumsum(pop[m][o]); print("below",L,"m: people",round(float(pop[m].sum())),"walk min median",round(float(ws[o][np.searchsorted(cw,.5*cw[-1])]),1),"p90",round(float(ws[o][np.searchsorted(cw,.9*cw[-1])]),1),round(time.time()-t0),"s",flush=True)
    if L in(20,30): maps[f"W{L}"]=W.astype(np.float32)
np.savez(C+"/walk.npz",tab=np.array(out),LV=np.array(LV),**maps); print("DONE")
