# Real publication delay of the USGS list: first origin product of each quake (superseded versions included). Writes notquake/list_delay.csv
import requests,os,time,numpy as np,pandas as pd,concurrent.futures as cf
C=os.environ['CS_WORKDIR']+'/.cache/nq'; W=pd.read_csv(C+'/world.csv'); W=W[W.time>='2025-01-01']; rng=np.random.default_rng(7)
A=W[W.mag>=5.5].sample(150,random_state=1).assign(g='M5.5+'); B=W[(W.mag>=4.5)&(W.mag<5.5)].sample(100,random_state=2).assign(g='M4.5-5.4'); Q=pd.concat([A,B])
def f(e):
    for i in range(4):
        try:
            r=requests.get('https://earthquake.usgs.gov/fdsnws/event/1/query',params=dict(eventid=e.id,format='geojson',includesuperseded='true'),timeout=60)
            if r.status_code==200:
                j=r.json(); t0=j['properties']['time']; O=[(p['updateTime'],p['source'],float(p['properties'].get('magnitude') or 'nan')) for p in j['properties']['products'].get('origin',[])]
                O=sorted(O); any_=O[0] if O else (None,None,None); big=[o for o in O if o[2]>=5.5]
                return dict(id=e.id,g=e.g,mag=e.mag,place=e.place,first_min=(any_[0]-t0)/60000 if O else None,first_source=any_[1],first_mag=any_[2],first_m55_min=(big[0][0]-t0)/60000 if big else None,versions=len(O))
        except Exception as x: pass
        time.sleep(3*2**i)
    return dict(id=e.id,g=e.g,mag=e.mag)
with cf.ThreadPoolExecutor(4) as ex: R=pd.DataFrame(list(ex.map(f,Q.itertuples())))
R.to_csv('notquake/list_delay.csv',index=False)
