"""COVERAGE (added at freeze 2): `present` holds the gauges found at least once in each of the first five weeks fetched (Oct 2023, May 2024, Dec 2024, Aug 2025, Mar 2026).
Build the candidate river pairs from directories only (no report is counted).
Inputs: HADS directories (transmission interval, USGS number), USGS site service (drainage area, altitude), one early week of MADIS (is the gauge listed at all?)"""
import re,io,time,os,glob,numpy as np,pandas as pd,requests
C=os.environ['SIL_CACHE']; S=requests.Session()
STATES='NC TN VA WV KY GA SC AL AR MO OK TX NM AZ CO UT WY MT ID WA OR CA NV SD VT NH ME NY PA MD MA CT AK HI PR'.split()
def dcp():
    rows=[]
    for l in open(C+'/all_dcp_defs.txt',encoding='latin1'):
        p=[x.strip() for x in l.split('|')]
        if len(p)<12 : continue
        pes=p[11::5]; rows.append((p[1],p[2],p[3],p[7],p[8],p[9],'HG' in p))
    return pd.DataFrame(rows,columns='lid owner st init txmin loc hasHG'.split()).drop_duplicates('lid')
def usgs():
    r=[]
    for l in open(C+'/ALL_USGS-HADS_SITES.txt',encoding='latin1').read().splitlines()[4:]:
        p=[x.strip() for x in l.split('|')]
        if len(p)>=7: r.append((p[0],p[1]))
    return pd.DataFrame(r,columns=['lid','site']).drop_duplicates('lid')
def sites():
    f=C+'/usgs_sites.csv'
    if os.path.exists(f): return pd.read_csv(f,dtype={'site_no':str})
    o=[]; os.makedirs(C+'/sites',exist_ok=True); drops=0
    for s in STATES:
        g=f'{C}/sites/{s}.csv'
        if os.path.exists(g): o.append(pd.read_csv(g,dtype=str)); continue
        for k in range(2):   # a dropped line gets one more try; a refusal gets none
            try: r=requests.get('https://waterservices.usgs.gov/nwis/site/',params=dict(format='rdb',stateCd=s,siteOutput='expanded',siteType='ST',hasDataTypeCd='iv',siteStatus='active'),timeout=120); break
            except requests.ConnectionError as e: drops+=1; print(s,'line dropped'); time.sleep(10)
        else: raise SystemExit('USGS line dropped twice running: stopped')
        if r.status_code in(403,429): raise SystemExit(f'USGS refused {r.status_code}')
        if r.status_code!=200: print(s,r.status_code); continue
        t='\n'.join(l for l in r.text.splitlines() if not l.startswith('#')); d=pd.read_csv(io.StringIO(t),sep='\t',dtype=str).iloc[1:]; d['state']=s
        o.append(d[['site_no','station_nm','dec_lat_va','dec_long_va','alt_va','drain_area_va','huc_cd','state']]); o[-1].to_csv(g,index=False); time.sleep(2)
    d=pd.concat(o); d.to_csv(f,index=False); return d
SEP=r"\b(AT|NEAR|NR|ABOVE|ABV|AB|BELOW|BLW|BL|BELO|ABOV|UPSTREAM|DOWNSTREAM|D/S|U/S|ON|IN|NO|BY|TRIBUTARY|HWY|SITE|UPSTR|DNSTR|N[RN])\b|,|@|\("
AB=[(r'\bRV\b|\bR\b|\bRIV\b','RIVER'),(r'\bCR\b|\bCK\b|\bC\b|\bCRK\b','CREEK'),(r'\bFK\b','FORK'),(r'\bN\b|\bNO\b','NORTH'),(r'\bS\b|\bSO\b','SOUTH'),(r'\bE\b','EAST'),(r'\bW\b','WEST'),(r'\bM\b|\bMID\b|\bMF\b','MIDDLE'),(r'\bBR\b','BRANCH'),(r'\.','')]
def stem(n):
    n=n.upper(); n=re.split(SEP,n)[0]
    for a,b in AB: n=re.sub(a,b,n)
    return re.sub(r'\s+',' ',n).strip()
def hav(a,b,c,d):
    a,b,c,d=map(np.radians,(a,b,c,d)); return 12742*np.arcsin(np.sqrt(np.sin((c-a)/2)**2+np.cos(a)*np.cos(c)*np.sin((d-b)/2)**2))
def candidates(present):
    d=dcp().merge(usgs(),on='lid').merge(sites().rename(columns={'site_no':'site'}),on='site')
    for c in ['dec_lat_va','dec_long_va','alt_va','drain_area_va','txmin']: d[c]=pd.to_numeric(d[c],errors='coerce')
    d=d[d.hasHG&(d.txmin<=60)&(d.txmin>0)&d.lid.isin(present)&d.alt_va.notna()&d.drain_area_va.notna()].drop_duplicates('site')
    d['stem']=d.station_nm.map(stem); d['huc4']=d.huc_cd.astype(str).str.zfill(8).str[:4]
    out=[]
    for (s,h),g in d.groupby(['stem','huc4']):
        if len(g)<2 or len(s)<4: continue
        g=g.sort_values('drain_area_va').to_dict('records')
        for u,v in zip(g[:-1],g[1:]):
            km=hav(u['dec_lat_va'],u['dec_long_va'],v['dec_lat_va'],v['dec_long_va']); dz=(u['alt_va']-v['alt_va'])*.3048
            if v['drain_area_va']<=u['drain_area_va'] or dz<=0 or not 4<=km<=50: continue
            out.append(dict(river=s.title(),state=u['state'],huc4=h,up=u['lid'],dn=v['lid'],up_site=u['site'],dn_site=v['site'],up_name=u['station_nm'],dn_name=v['station_nm'],up_lat=u['dec_lat_va'],up_lon=u['dec_long_va'],dn_lat=v['dec_lat_va'],dn_lon=v['dec_long_va'],up_area_mi2=u['drain_area_va'],dn_area_mi2=v['drain_area_va'],drop_m=round(dz,1),line_km=round(km,1),up_tx=u['txmin'],dn_tx=v['txmin'],rough_slope=dz/km))
    return d,pd.DataFrame(out)

RES=r"\b(RES|RESERVOIR|LAKE|LK|DAM|CANAL|DITCH|TUNNEL|LAGO|POWERPLANT|PP|FLUME|POND|TAILRACE|HATCHERY|DIVERSION|DIV|LAGUNA|WASH)\b"
def river_km(up_site,dn_lat,dn_lon,cache):
    """length along the main river from the upper to the lower gauge, USGS NLDI flowlines"""
    import json
    f=f'{cache}/nldi_{up_site}.json'
    if not os.path.exists(f):
        r=requests.get(f'https://api.water.usgs.gov/nldi/linked-data/nwissite/USGS-{up_site}/navigation/DM/flowlines?distance=90&f=json',timeout=90); time.sleep(1)
        if r.status_code in(403,429): raise SystemExit(f'NLDI refused {r.status_code}: stopped')
        open(f,'w').write(r.text if r.status_code==200 else '{}')
    fs=json.load(open(f)).get('features',[])
    segs=[np.array(x['geometry']['coordinates'],float) for x in fs if x['geometry']['type']=='LineString']
    if not segs: return np.nan,np.nan
    ends={tuple(np.round(s[0],5)):i for i,s in enumerate(segs)}; starts=set(tuple(np.round(s[-1],5)) for s in segs)
    first=[i for i,s in enumerate(segs) if tuple(np.round(s[0],5)) not in starts]; i=first[0] if first else 0; path=[]; seen=set()
    while i is not None and i not in seen: seen.add(i); path.append(segs[i]); i=ends.get(tuple(np.round(segs[i][-1],5)))
    p=np.vstack(path); d=np.r_[0,np.cumsum(hav(p[:-1,1],p[:-1,0],p[1:,1],p[1:,0]))]; o=hav(p[:,1],p[:,0],dn_lat,dn_lon); k=int(o.argmin())
    return float(d[k]),float(o[k])
def choose(cand,cache,n=60,cap=6):
    """steepest first, one pair a river, at most `cap` rivers a state, 5-60 km along the river, no reservoir named at either gauge"""
    c=cand[~(cand.up_name+' '+cand.dn_name).str.upper().str.contains(RES)&(cand.up_area_mi2.between(10,3000))&cand.rough_slope.between(3,60)]
    c=c.sort_values('rough_slope',ascending=False); out=[]; used=set(); st={}
    for r in c.to_dict('records'):
        k=(r['river'],r['huc4'])
        if k in used or st.get(r['state'],0)>=cap or r['line_km']<4: continue
        km,off=river_km(r['up_site'],r['dn_lat'],r['dn_lon'],cache)
        if not (5<=km<=60) or off>1.5: continue
        r.update(river_km=round(km,1),slope_m_per_km=round(r['drop_m']/km,1)); 
        if r['slope_m_per_km']<2: continue
        out.append(r); used.add(k); st[r['state']]=st.get(r['state'],0)+1
        if len(out)>=n: break
    return pd.DataFrame(out).drop(columns='rough_slope')
