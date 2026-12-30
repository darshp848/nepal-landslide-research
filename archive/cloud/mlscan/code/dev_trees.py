"""Leave-one-region-out trees on the 8 development regions. usage: dev_trees.py WORK"""
import os,sys,pickle,time; W=sys.argv[1]; os.environ['FEAT']=W+'/feat'; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import evalu as ev,mlcore as m,pandas as pd,numpy as np
DEV=['PAMR','TIBE','HENG','TIEN','NEPA','KUNL','NZSA','CAUC']; MV=pickle.load(open(W+'/movers_dev.pkl','rb')); RT=(.5,1.,2.); CA={n:ev.rows(n) for n in DEV}; ALL=CA['PAMR'][3]; NOT=[c for c in ALL if c not in m.TERR]; mean=lambda d,ff:d[d.ff==ff].groupby('region').hit.mean(); t=time.time()
os.makedirs(W+'/loro',exist_ok=True)
for tag,cols,reg in (('l5',ALL,5.),('l50',ALL,50.),('noterr',NOT,5.),('terronly',m.TERR,5.)):
    f=f'{W}/loro/{tag}.pkl'
    if os.path.exists(f): continue
    a=[];b=[];th={}
    for n in DEV:
        B=ev.fit([r for r in DEV if r!=n],cols,CA,reg); B.save_model(f'{W}/loro/{tag}_{n}.txt'); q=ev.evaluate(n,lambda A,nm,S,g:ev.pmap(B,A,nm,g['ok']),range(100,104),MV.get(n),RT); a.append(q[0]);b.append(q[1]);th[n]=q[2]
    a=pd.concat(a);b=pd.concat(b); pickle.dump((a,b,th),open(f,'wb')); c=b[b.ff==1]
    print(tag,'planted',{r:round(mean(a,r).mean(),3) for r in RT},'real',mean(b,1.).round(3).to_dict(),round(mean(b,1.).mean(),3),'chance',round(c.groupby('region').chance.mean().mean(),3),round(time.time()-t),'s',flush=True)
print('DONE')
