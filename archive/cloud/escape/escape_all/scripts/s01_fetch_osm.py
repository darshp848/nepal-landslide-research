"""OpenStreetMap now and as of 25 Aug 2026, for each settlement window, from the public OSM API (no login).
Now = /map. Before = every element changed since is walked back version by version; deleted ones come from the
changesets since 26 Aug that deleted something. Output: data/osm_{now,before}_<i>.pkl = {'nodes':{id:(lat,lon,tags)},'ways':{id:(refs,tags,version,ts)},'rels':...}"""
import datetime as dt,json,os,time,math,pickle,requests,xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
R=__import__('os').environ.get('ESCAPE_DIR','./work/escape'); C=json.load(open(R+'/escape_config.json')); CUT=C['osm_before']; API='https://api.openstreetmap.org/api/0.6/'
S=requests.Session(); S.headers['User-Agent']='escape-planning-study/1.0 (small-area history rebuild)'
def get(path,**p):
    for k in range(10):
        try:
            r=S.get(API+path,params=p,timeout=180)
            if r.status_code==200: return ET.fromstring(r.content)
            if r.status_code in(400,403,404,410): return r.status_code
            print(path[:30],r.status_code,r.headers.get('retry-after'),flush=True); time.sleep(max(int(r.headers.get('retry-after') or 0),15*(k+1)))
        except (requests.RequestException,ET.ParseError): time.sleep(5*(k+1))
    raise RuntimeError(path)
def parse(e):
    t={x.get('k'):x.get('v') for x in e.findall('tag')}
    b=dict(v=int(e.get('version')),ts=e.get('timestamp'),vis=e.get('visible','true')!='false',tags=t,cs=e.get('changeset'))
    if e.tag=='node': b['lat']=float(e.get('lat',0)); b['lon']=float(e.get('lon',0))
    if e.tag=='way': b['refs']=[int(x.get('ref')) for x in e.findall('nd')]
    if e.tag=='relation': b['mem']=[(m.get('type'),int(m.get('ref')),m.get('role')) for m in e.findall('member')]
    return b
def bbox(la,lo,h):
    dy=h/110850.; dx=h/(111320*math.cos(math.radians(la))); return lo-dx,la-dy,lo+dx,la+dy
def mapq(b,out,d=0):
    r=get('map',bbox=','.join('%.6f'%x for x in b))
    if isinstance(r,int):
        if d>4: raise RuntimeError(b)
        mx,my=(b[0]+b[2])/2,(b[1]+b[3])/2
        for q in((b[0],b[1],mx,my),(mx,b[1],b[2],my),(b[0],my,mx,b[3]),(mx,my,b[2],b[3])): mapq(q,out,d+1)
        return
    for e in r:
        if e.tag in out: out[e.tag][int(e.get('id'))]=parse(e)
def multi(kind,idv):
    """idv: list of (id,version or None)"""
    res={}
    def one(ch):
        q=','.join(str(i) if v is None else '%dv%d'%(i,v) for i,v in ch)
        r=get(kind+'s',**{kind+'s':q})
        if isinstance(r,int):
            if len(ch)==1: return []
            m=len(ch)//2; return one(ch[:m])+one(ch[m:])
        return [(int(e.get('id')),parse(e)) for e in r]
    ch=[idv[i:i+400] for i in range(0,len(idv),400)]
    with ThreadPoolExecutor(2) as ex:
        for o in ex.map(one,ch): res.update(o)
    return res
def back(kind,el):
    """state at CUT: walk versions back until timestamp<=CUT; drop if created after or not visible"""
    out={i:e for i,e in el.items() if e['ts']<=CUT}; todo=[(i,e['v']-1) for i,e in el.items() if e['ts']>CUT and e['v']>1]; n=len(el)-len(out); it=0
    while todo:
        r=multi(kind,todo); nx=[]
        for i,v in todo:
            e=r.get(i)
            if e is None: continue        # redacted version
            if e['ts']<=CUT: out[i]=e
            elif e['v']>1: nx.append((i,e['v']-1))
        todo=nx; it+=1
    return {i:e for i,e in out.items() if e['vis']},n
def changesets(b):
    """all changesets created since 26 Aug 2026 that touch the window, one day-block at a time (the plain time= query times out)"""
    seen={}; t0=dt.datetime(2026,8,26); fin=dt.datetime.utcnow()
    def block(a,z):
        r=get('changesets',bbox=','.join('%.6f'%x for x in b),**{'from':a.strftime('%FT%TZ'),'to':z.strftime('%FT%TZ')}); L=[] if isinstance(r,int) else r.findall('changeset')
        if len(L)>=100 and (z-a).total_seconds()>120:
            m=a+(z-a)/2; return block(a,m)+block(m,z)
        return [dict(c.attrib) for c in L]
    while t0<fin:
        t1=min(t0+dt.timedelta(days=8),fin)
        for c in block(t0,t1): seen[c['id']]=c
        t0=t1
    return seen
def deleted(cs):
    o={'node':{},'way':{},'relation':{}}
    r=get('changeset/%s/download'%cs)
    if isinstance(r,int): return o
    for a in r.findall('delete'):
        for e in a: o[e.tag][int(e.get('id'))]=int(e.get('version'))
    return o
def use(t):
    # only what the study reads: ways that are paths, water or buildings (any prefix, e.g. destroyed:highway)
    return any(k.split(':')[-1] in('highway','waterway','building') or k=='building:part' for k in t) or t.get('natural')=='water'
def run(i,s):
    f=R+'/data/osm_%02d.pkl'%i
    if os.path.exists(f): return s['name']+' cached'
    b=bbox(s['lat'],s['lon'],C['window_half_m']); now={'node':{},'way':{},'relation':{}}; mapq(b,now)
    cs=changesets(b); dl=[c for c,a in cs.items() if int(a.get('deleted_count',1))>0]
    D={'way':{},'relation':{}}
    with ThreadPoolExecutor(2) as ex:
        for o in ex.map(deleted,dl):
            for k in D:
                for q,v in o[k].items(): D[k][q]=max(v,D[k].get(q,0))
    bef={}; stat={}
    now['relation']={q:e for q,e in now['relation'].items() if use(e['tags'])}
    for k in('way','relation'):
        base,n=back(k,now[k]); stat[k]=(len(now[k]),n)
        td=[(q,v-1) for q,v in D[k].items() if q not in now[k] and v>1]
        dd=multi(k,td) if td else {}
        dd,_=back(k,dd); stat['deleted_'+k]=len(dd); base.update(dd); bef[k]=base
    bef['way']={q:w for q,w in bef['way'].items() if use(w['tags'])}
    need={r for w in bef['way'].values() for r in w['refs']}
    cur={q:now['node'][q] for q in need if q in now['node']}; miss=[(q,None) for q in need if q not in now['node']]
    if miss: cur.update(multi('node',miss))
    # visible=false nodes: version v is the deletion; back() handles (ts>CUT). tagged nodes in window too
    
    bef['node'],nn=back('node',cur); stat['node']=(len(cur),nn); stat['changesets']=(len(cs),len(dl))
    x0,y0,x1,y1=b   # deleted ways far outside: drop
    bef['way']={q:w for q,w in bef['way'].items() if any(r in bef['node'] and x0<=bef['node'][r]['lon']<=x1 and y0<=bef['node'][r]['lat']<=y1 for r in w['refs'])}
    pickle.dump(dict(now=now,before=bef,stat=stat,bbox=b,changesets=cs,fetched=time.strftime('%FT%TZ',time.gmtime())),open(f,'wb')); return s['name']+' '+str(stat)
if __name__=='__main__':
    for i,s in enumerate(C['settlements']): print(run(i,s),time.strftime('%T'),flush=True)
