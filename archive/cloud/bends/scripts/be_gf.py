"""Ground motion made by a 1e12 N*s push at the surface, for five layered crusts, on a grid of distances (pyprop8, O'Toole & Woodhouse 2011).
Saved per model: G[distance, k, time] with k = Z from up, R from up, Z from radial, R from radial, T from transverse; metres; 1 s."""
import numpy as np,pyprop8 as pp,time,sys,io,requests
W="./work/work_bends"; NT=720
M={ # thickness km, vp, vs, density
"template":[(18,6.0,3.45,2.70),(16,6.3,3.65,2.80),(16,6.8,3.85,2.95),(np.inf,8.05,4.48,3.35)],
"thin_slow":[(15,5.8,3.31,2.68),(13,6.05,3.50,2.78),(14,6.55,3.70,2.92),(np.inf,7.9,4.40,3.32)],
"thick_fast":[(20,6.2,3.55,2.72),(19,6.5,3.76,2.82),(19,7.0,3.97,2.98),(np.inf,8.15,4.55,3.36)],
"slow_top":[(4,5.0,2.85,2.55),(16,6.0,3.45,2.70),(15,6.3,3.65,2.80),(15,6.8,3.85,2.95),(np.inf,8.05,4.48,3.35)],
"ak135":[(20,5.8,3.46,2.72),(15,6.5,3.85,2.92),(np.inf,8.04,4.48,3.32)]}
DN=np.arange(6,260,3.0); DF=np.arange(540,801,10.0); D=np.concatenate([DN,DF])
F=np.zeros((3,3,1)); F[0,2,0]=1; F[1,0,0]=1; F[2,1,0]=1
def gf(m,d,nk):
    s=pp.PointSource(0.,0.,1.0,np.zeros((3,3,3)),F,0.); r=pp.ListOfReceivers(np.asarray(d,float),np.zeros(len(d)))
    _,u=pp.compute_seismograms(pp.LayeredStructureModel(m),s,r,NT,1.0,xyz=True,show_progress=False,squeeze_outputs=False,stencil_kwargs=dict(kmin=0,kmax=2.04,nk=nk),source_time_function=lambda w:np.exp(-(w/1.6)**4))
    g=np.stack([u[0,:,2],u[0,:,0],u[1,:,2],u[1,:,0],u[2,:,1]],1)   # pyprop8 answers a force that is switched on and stays on
    return np.diff(g,axis=2,prepend=0)                              # its time derivative answers a brief push of 1e12 N*s
if __name__=="__main__":
    t=time.time(); out={"D":D}
    for n,m in M.items():
        out[n]=np.concatenate([gf(m,DN,1200),gf(m,DF,2600)]).astype(np.float32); print(n,out[n].shape,round(time.time()-t),flush=True)
    np.savez(W+"/cache/gf.npz",**out)
    # check against an independent code: IRIS Syngine (Instaseis), ak135f, same forces
    from obspy import read; from scipy.signal import butter,sosfilt
    sos=butter(2,[1/80,1/15],"band",fs=1,output="sos"); m=[(20,5.8,3.46,2.449),(15,6.5,3.85,2.7142),(42.5,8.04,4.48,3.2976),(np.inf,8.045,4.49,3.2994)]
    for d in (60.,150.):
        a=gf(m,[d],1600)[0]
        o=[]
        for fo in ("1e12,0,0","0,0,1e12","0,1e12,0"): # up, south, east -> receiver due east of the source: radial=east, transverse=north
            r=requests.get("https://service.iris.edu/irisws/syngine/1/query",params=dict(model="ak135f_5s",sourcelatitude=0,sourcelongitude=0,sourcedepthinmeters=1000,receiverlatitude=0,receiverlongitude=d/111.195,sourceforce=fo,units="displacement",dt="1",format="miniseed",starttime="0",endtime=str(NT-1),kernelwidth="8"),timeout=90)
            st=read(io.BytesIO(r.content)); o.append({x.stats.channel[-1]:x.data[:NT-5] for x in st})
        b=[o[0]["Z"],o[0]["E"],o[1]["Z"],o[1]["E"],-o[2]["N"]]
        for k,nm in enumerate(["Z from up","R from up","Z from radial","R from radial","T from transverse"]):
            x=sosfilt(sos,a[k][:len(b[k])]); y=sosfilt(sos,b[k]); c=[np.corrcoef(np.roll(x,s)[20:400],y[20:400])[0,1] for s in range(-8,9)]; j=int(np.argmax(np.abs(c))); print(d,nm,"corr",round(c[j],3),"lag",j-8,"amplitude ratio",round(np.std(x[:400])/np.std(y[:400]),3),flush=True)
    print("DONE")
