# Station metadata within 300 km from every open data centre (no waveforms). Needs env CS_WORKDIR.
import requests,os,json,math,time,concurrent.futures as cf
C=os.environ['CS_WORKDIR']+'/.cache/nq'
DC={'EARTHSCOPE':'https://service.iris.edu','GEOFON':'https://geofon.gfz.de','ORFEUS':'https://www.orfeus-eu.org','ETH':'https://eida.ethz.ch','INGV':'https://webservices.ingv.it','RESIF':'https://ws.resif.fr','BGR':'https://eida.bgr.de','LMU':'https://erde.geophysik.uni-muenchen.de','NIEP':'https://eida-sc3.infp.ro','NOA':'https://eida.gein.noa.gr','KOERI':'https://eida.koeri.boun.edu.tr','UIB':'https://eida.geo.uib.no','ICGC':'https://ws.icgc.cat','GEONET':'https://service.geonet.org.nz','IPGP':'https://ws.ipgp.fr','SCEDC':'https://service.scedc.caltech.edu','NCEDC':'https://service.ncedc.org','TEXNET':'http://rtserve.beg.utexas.edu','USP':'http://sismo.iag.usp.br','AUSPASS':'http://auspass.edu.au','ISC':'http://www.isc.ac.uk'}
def km(a,b,c,d):
    p=math.pi/180; x=math.sin((c-a)*p/2)**2+math.cos(a*p)*math.cos(c*p)*math.sin((d-b)*p/2)**2; return 12742*math.asin(math.sqrt(x))
def one(dc,lat,lon,t0,t1,r=300):
    u=DC[dc]+'/fdsnws/station/1/query'
    for i in range(3):
        try:
            q=requests.get(u,params=dict(latitude=lat,longitude=lon,maxradius=round(r/111.0,3),channel='BHZ,HHZ',starttime=t0,endtime=t1,level='channel',format='text'),timeout=60)
            if q.status_code in (204,404): return []
            if q.status_code==200:
                o=[]
                for l in q.text.splitlines():
                    if l.startswith('#') or l.count('|')<16: continue
                    v=l.split('|')
                    try: d=km(lat,lon,float(v[4]),float(v[5]))
                    except ValueError: continue
                    if d<=r and float(v[14] or 0)>=20: o.append(dict(dc=dc,net=v[0],sta=v[1],loc=v[2],cha=v[3],lat=float(v[4]),lon=float(v[5]),km=round(d,1),sensor=v[10],gain=float(v[11] or 0),gfreq=float(v[12] or 0),unit=v[13],rate=float(v[14]),start=v[15],end=v[16]))
                return o
            if q.status_code in (400,403,501): return []
        except Exception: pass
        time.sleep(3*2**i)
    return None
def centres(lat,lon):
    L=['EARTHSCOPE','GEOFON','RESIF','IPGP']
    if 25<lat<82 and -30<lon<50: L+=['ORFEUS','ETH','INGV','BGR','LMU','NOA','KOERI','UIB','ICGC']   # NIEP did not answer
    if lon>160 and lat<-20: L+=['GEONET']                                                          # AUSPASS answered 429
    if -85<lon<-30 and lat<15: L+=['USP']
    if 30<lat<45 and -126<lon<-110: L+=['NCEDC','SCEDC']
    return L
def near(lat,lon,t0,t1,dcs=None):
    dcs=dcs or centres(lat,lon)
    with cf.ThreadPoolExecutor(12) as ex: R=dict(zip(dcs,ex.map(lambda d:one(d,lat,lon,t0,t1),dcs)))
    fail=[d for d,v in R.items() if v is None]; seen=set(); out=[]
    for d in dcs:
        for s in (R[d] or []):
            k=(s['net'],s['sta'],s['loc'],s['cha'],s['dc'])   # every centre that lists it is kept as a second source
            if k not in seen: seen.add(k); out.append(s)
    return sorted(out,key=lambda s:s['km']),fail
