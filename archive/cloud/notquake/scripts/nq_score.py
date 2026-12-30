# Score every usable case with the frozen rules. Run from results/. Writes notquake/case_scores.csv
import sys; sys.path.insert(0,'notquake/scripts')
exec(open('notquake/scripts/nq_cases.py').read().split("\nif __name__")[0])
from scipy.stats import beta
Z=[0,5,10,20,30,40,50,60,70,80,90,100,120,180]; TT=[0,1.3,2.4,4.6,6.2,7.6,8.9,10.1,11.2,12.2,13.0,13.8,18.9,20.2]   # P travel time, degrees to minutes, as in track frontier
def ptime(deg): return 60*np.interp(deg,Z,TT)
def cp(k,n):
    return (0. if k==0 else beta.ppf(.025,k,n-k+1), 1. if k==n else beta.ppf(.975,k+1,n-k))
def quakes(t0,t1,m=4.5):
    fn=f'{C}/q_{U(t0).strftime("%Y%m%dT%H%M%S")}_{int(U(t1)-U(t0))}_{m}.csv'
    if not os.path.exists(fn):
        r=requests.get('https://earthquake.usgs.gov/fdsnws/event/1/query',params=dict(format='csv',starttime=str(U(t0))[:19],endtime=str(U(t1))[:19],minmagnitude=m),timeout=90); r.raise_for_status(); open(fn,'w').write(r.text)
    q=pd.read_csv(fn); return q[q.type.eq('earthquake')] if len(q) else q
def struck(alarm,q,lat,lon,m=5.5):
    """the frozen list check: alarm (epoch s) within 90 s before to 60 min after the P arrival of a listed quake"""
    for e in q[q.mag>=m].itertuples():
        p=U(e.time).timestamp+ptime(km(lat,lon,e.latitude,e.longitude)/111.19)
        if p-90<=alarm<=p+3600: return e
    return None
def first(q,ru,i0,terr,upto=600):
    al=[i for i in T.alarms(q,*ru,start=int(4500-max(60,terr))) if i<=4500+upto]; return al[0]-4500 if al else None
if __name__=='__main__':
    P=pickle.load(open(C+'/picks.pkl','rb')); rows=[]
    for r in X.itertuples():
        p=P[r.case]; o=dict(case=r.case,place=r.place,time_utc=r.time_utc,volume=r.volume_Mm3)
        if p['near'] is None: rows.append(dict(o,usable=False)); continue
        s,f=p['near']; k=tofeat(f); e=tofeat(p['sec'][1]) if p['sec'] else None; q=T.combine(k,e); a=T.combine(k,None); terr=r.time_error_s
        o.update(usable=True,near=s['net']+'.'+s['sta'],near_km=s['km'],near_cha=s['cha'],second=p['sec'] and p['sec'][0]['net']+'.'+p['sec'][0]['sta'],second_km=p['sec'] and p['sec'][0]['km'])
        for n in ('second_rule','low_limit_variant','rival'): o[n]=first(q,rule(n),4500,terr); o[n+'_alone']=first(a,rule(n),4500,terr)
        w=slice(int(4500-max(60,terr)),4500+181)
        with np.errstate(all='ignore'):
            m=q['ok'][w]; g=lambda x:float(np.nanmax(np.where(m,x[w],np.nan))) if m.any() else np.nan
            o.update(slow_near=g(q['sLK']),slow_second=g(q['sLE']) if e else np.nan,fast_near=g(q['sHK']))
            j=(q['sLK'][w]>=10)&(q['sLE'][w]>=10)&(q['sHK'][w]>=10)&m; o['ratio_best_when_loud']=float(q['R'][w][j].max()) if j.any() else np.nan
            jj=int(np.nanargmax(np.where(m,q['LK'][w],0))); o['ratio_at_peak']=float(q['R'][w][jj])
        o['raw_max']=float(f['raw'][w].max()); top=f['raw'][4440:5400].max(); o['clipped']=bool(top>1.5e6 and (f['raw'][4440:5400]>=.98*top).sum()>=3 and top>7.5e6)
        o['raw_top']=float(top); o['raw_flat_s']=int((f['raw'][4440:5400]>=.98*top).sum())
        t=U(r.time_utc).timestamp; L=quakes(t-5400,t+1200)
        for n in ('second_rule','low_limit_variant','rival'):
            x=struck(t+o[n],L,s['lat'],s['lon']) if o[n] is not None else None; o[n+'_struck']=None if x is None else f'M{x.mag} {x.place}'
        same=[]
        for z in L.itertuples():
            d=km(s['lat'],s['lon'],z.latitude,z.longitude); pz=U(z.time).timestamp+ptime(d/111.19)
            if (z.mag>=5.5 and pz-90<=t+180 and t-60<=pz+3600) or (d<1000 and abs(U(z.time).timestamp-t)<=600): same.append(f'M{z.mag} {z.place} {U(z.time).strftime("%H:%M:%S")} {d:.0f} km')
        o['quake_same_time']='; '.join(same); rows.append(o)
    S=pd.DataFrame(rows); S.to_csv('notquake/case_scores.csv',index=False)
