"""River km of each settlement and minutes of arrival, by the frozen rule. River lines: OSM waterways (HOT export, Dec 2026)."""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from geo import *
import networkx as nx, pandas as pd
def chain(names,bb,places):
    q=duckdb.connect(); q.execute('load spatial') 
    g=q.execute("select id,name,name_en,ST_AsWKB(geom) from '%s/data/waterways.parquet' where waterway='river' and bbox.xmin<%f and bbox.xmax>%f and bbox.ymin<%f and bbox.ymax>%f"%(R,bb[2],bb[0],bb[3],bb[1])).fetchall()
    G=nx.Graph(); 
    for i,n,e,w in g:
        geo=shapely.from_wkb(bytes(w)); 
        for l in(geo.geoms if hasattr(geo,'geoms') else [geo]):
            if l.geom_type!='LineString': continue
            a=np.array(l.coords); a=np.column_stack(TR.transform(a[:,0],a[:,1])); main=bool(names.search((n or '')+' '+(e or '')))
            for u,v in zip(a[:-1],a[1:]): d=math.dist(u,v); G.add_edge(tuple(np.round(u,1)),tuple(np.round(v,1)),d=d,w=d*(1 if main else 4))
    N=np.array(list(G.nodes)); kd=cKDTree(N); K=[]
    for p in places:
        k=min(kd.query(TR.transform(p[2],p[1]),30)[1],key=lambda k:0 if any(G[tuple(N[k])][m]['w']<=G[tuple(N[k])][m]['d']*1.01 for m in G[tuple(N[k])]) else 1); K.append(tuple(N[k]))
    out=[0]
    for a,b in zip(K[:-1],K[1:]):
        pth=nx.shortest_path(G,a,b,weight='w'); out.append(out[-1]+sum(G[u][v]['d'] for u,v in zip(pth[:-1],pth[1:]))/1000)
    return out
S={s['name']:s for s in C['settlements']+C['other_places']}
A=pd.read_csv(__import__('os').environ.get('PACKET_DIR','./work/packet')+'/flownet_test_2026_arrivals.csv'); rep={'Rasuwagadhi (border)':(22.9,7.7),'Timure':(25.1,12.0),'Syabrubesi':(37.8,18.0),'Betrawati':(70.3,48.0),'Devighat':(88.2,88.0),'Galchhi':(106.6,108.0),'Devghat':(208.2,358.0)}
for k,v in rep.items(): assert (A.km.eq(v[0])&A.reported_min.eq(v[1])).any(),k
pa=[(n,S[n]['lat'],S[n]['lon']) for n in('Betrawati','Trishuli Bazar / Bidur','Devighat','Galchhi','Malekhu','Mugling')]+[('Devghat',27.7330,84.4260)]
ca=dict(zip([p[0] for p in pa],chain(re.compile('trish|tris|narayani|त्रिशु',re.I),(84.3,27.65,85.3,28.05),pa)))
pb=[(n,S[n]['lat'],S[n]['lon']) for n in('Philim / Salleri','Jagat','Machha Khola','Soti Khola','Arughat')]
cb=dict(zip([p[0] for p in pb],chain(re.compile('gandaki|budhi|buri|गण्डकी',re.I),(84.7,28.0,85.0,28.45),pb)))
print('A measured km',ca); print('B measured km',cb)
def between(n,a,b,c): f=(c[n]-c[a])/(c[b]-c[a]); return tuple(rep[a][j]+f*(rep[b][j]-rep[a][j]) for j in(0,1))
arr={k:v+('reported',) for k,v in rep.items() if k!='Devghat'}
arr['Trishuli Bazar / Bidur']=between('Trishuli Bazar / Bidur','Betrawati','Devighat',ca)+('inferred',)
for n in('Malekhu','Mugling'): arr[n]=between(n,'Galchhi','Devghat',ca)+('inferred',)
b=C['arrivals']['B']; tot=cb['Arughat']-cb['Philim / Salleri']
for n in('Jagat','Machha Khola','Arughat'):
    d=cb[n]-cb['Philim / Salleri']; arr[n]=(b['Salleri_km']+d,b['Salleri_min']+d/tot*(b['Arughat_min']-b['Salleri_min']),'reported' if n=='Arughat' else 'inferred')
fast={n:b['Salleri_min']+(cb[n])*(48-18)/(70.3-37.8) for n in('Jagat','Machha Khola','Arughat')}
json.dump(dict(arrival={k:dict(km=round(v[0],1),min=round(v[1],1),kind=v[2]) for k,v in arr.items()},budhi_gandaki_fast={k:round(v,1) for k,v in fast.items()}),open(R+'/data/arrivals.json','w'),indent=1); print(open(R+'/data/arrivals.json').read())
