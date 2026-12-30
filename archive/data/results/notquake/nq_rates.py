# Step 4: false alarms a year on the random days and share of quakes flagged, before and after the list check. Run from results/. Writes days.csv, false_alarms.csv, quakes.csv, rates.json
import sys; sys.path.insert(0,'notquake/scripts')
exec(open('notquake/scripts/nq_days.py').read().split("\nif __name__")[0])
from scipy.stats import chi2
W=pd.read_csv(C+'/world.csv'); W['ts']=[U(t).timestamp for t in W.time]; W=W.sort_values('ts').reset_index(drop=True); ts=W.ts.values
D={d['name']:d for d in pairs()}; L=[json.loads(l) for l in open(C+'/days.jsonl')]; L=[x for x in L if x['live_h']>=20]
def pois(k,y,a=.05): return k/y,(chi2.ppf(a/2,2*k)/2 if k else 0)/y,chi2.ppf(1-a/2,2*k+2)/2/y
LC={(x['pair'],x['day']):x for x in map(json.loads,open(C+'/days_c.jsonl')) if x['ok']}
def who(a,s,m):
    i,j=np.searchsorted(ts,[a-3600-1500,a+120]); w=W.iloc[i:j]; w=w[w.mag>=m]
    if not len(w): return None
    p=np.pi/180; h=np.sin((w.latitude.values-s['lat'])*p/2)**2+np.cos(s['lat']*p)*np.cos(w.latitude.values*p)*np.sin((w.longitude.values-s['lon'])*p/2)**2; d=12742*np.arcsin(np.sqrt(h)); P=w.ts.values+ptime(d/111.19)
    ok=np.flatnonzero((P-90<=a)&(a<=P+3600))
    if not len(ok): return None
    k=ok[np.argmax(w.mag.values[ok])]; r=w.iloc[k]; return dict(mag=float(r.mag),km=float(d[k]),after_origin=a-float(r.ts),after_P=a-float(P[k]),place=r.place)
if __name__=='__main__':
    A=[]
    for x in L:
        s=D[x['pair']]['near']
        for n in ('second_rule','low_limit_variant','rival'):
            for a in x[n]:
                q5=who(a,s,5.5); q4=who(a,s,4.5); A.append(dict(rule=n,pair=x['pair'],day=x['day'],alarm_utc=str(U(a))[:19],struck_M55=q5 is not None,struck_M45=q4 is not None,mag=q4 and q4['mag'],km=q4 and round(q4['km']),after_origin_s=q4 and round(q4['after_origin']),after_P_s=q4 and round(q4['after_P']),place=q4 and q4['place']))
        c=LC.get((x['pair'],x['day']))
        for v in (c['alarms'] if c else []):
            for n in (['rulec_noveto','rulec'] if v['kept'] else ['rulec_noveto']):
                a=v['issued'] if n=='rulec' else v['alarm']; q5=who(a,s,5.5); q4=who(a,s,4.5); h=int((v['alarm']-(U(x['day']).timestamp-4500))//3600)
                A.append(dict(rule=n,pair=x['pair'],day=x['day'],alarm_utc=str(U(a))[:19],struck_M55=q5 is not None,struck_M45=q4 is not None,mag=q4 and q4['mag'],km=q4 and round(q4['km']),after_origin_s=q4 and round(q4['after_origin']),after_P_s=q4 and round(q4['after_P']),place=q4 and q4['place'],hf_rise=v['hf_rise'],hour=h))
    A=pd.DataFrame(A); A.to_csv('notquake/false_alarms.csv',index=False)
    pd.DataFrame([dict(pair=x['pair'],day=x['day'],live_h=x['live_h'],**{n:len(x[n]) for n in ('second_rule','low_limit_variant','rival','second_rule_alone')}) for x in L]).to_csv('notquake/days.csv',index=False)
    y=sum(x['live_h'] for x in L)/24/365.25; ya=sum(x['live_alone_h'] for x in L)/24/365.25; J=dict(days=len(L),live_days=y*365.25,pairs=len(set(x['pair'] for x in L)),first=min(x['day'] for x in L),last=max(x['day'] for x in L)); print(J)
    print('season',pd.Series([int(x['day'][5:7])%12//3 for x in L]).value_counts().sort_index().to_dict(),'(0 = Dec-Feb)')
    yc=sum(x['live_h'] for x in LC.values())/24/365.25; J['rulec_days']=len(LC); J['rulec_live_days']=yc*365.25; print('Rule C days',len(LC),'live',round(yc*365.25,1))
    for n in ('second_rule','low_limit_variant','rival','rulec_noveto','rulec'):
        a=A[A.rule==n]; J[n]={}; Y=yc if n.startswith('rulec') else y
        for lab,k in (('raw',len(a)),('after_M55',int((~a.struck_M55).sum())),('after_M45',int((~a.struck_M45).sum()))): J[n][lab]=dict(n=k,**dict(zip(('per_year','lo','hi'),[round(v,1) for v in pois(k,Y)])),**dict(zip(('_','lo4','hi4'),[round(v,1) for v in pois(k,Y,.0125)]))); print(n,lab,J[n][lab])
        z=a[~a.struck_M55].groupby('pair').size(); print('   pairs with leftovers',len(z),'most on one pair',z.max() if len(z) else 0,'days with leftovers',a[~a.struck_M55].day.nunique())
    k=sum(len(x['second_rule_alone']) for x in L); J['near_alone_raw']=dict(n=k,rate=[round(v,1) for v in pois(k,ya)]); print('near station alone raw',J['near_alone_raw'])
    a=A[(A.rule=='second_rule')]; print(a[~a.struck_M55].drop(columns=['rule']).to_string())
    s=a[a.struck_M55]; print('alarm after quake origin, min, second rule struck:',(s.after_origin_s/60).describe().round(1).to_dict())
    s=A[(A.rule=='rival')&A.struck_M55]; print('rival:',(s.after_origin_s/60).describe().round(1).to_dict())
    Q=[json.loads(l) for l in open(C+'/quakes.jsonl')] if os.path.exists(C+'/quakes.jsonl') else []
    if Q:
        Q=pd.DataFrame(Q).drop_duplicates(['id','pair']); 
        for n in ('second_rule','low_limit_variant','rival','rulec_noveto','rulec'): Q[n+'_flag']=[len(v)>0 for v in Q[n]]; Q[n]=[';'.join(map(str,v)) for v in Q[n]]
        Q['dist']=pd.cut(Q.km,[-1,300,1000,3000,20100],labels=['<300','300-1000','1000-3000','>3000']); Q['size']=pd.cut(Q.mag,[4.4,4.99,5.49,5.99,7.1],labels=['4.5-4.9','5.0-5.4','5.5-5.9','6.0-7.0']); Q.to_csv('notquake/quakes.csv',index=False); print(len(Q),'quakes',Q.pair.nunique(),'pairs')
        for n in ('second_rule','low_limit_variant','rival','rulec_noveto','rulec'):
            f=n+'_flag'; print(n,int(Q[f].sum()),len(Q),[round(100*v) for v in cp(int(Q[f].sum()),len(Q))],'below M5.5:',int(Q[Q.mag<5.5][f].sum()),int((Q.mag<5.5).sum()),[round(100*v) for v in cp(int(Q[Q.mag<5.5][f].sum()),int((Q.mag<5.5).sum()))]); print(Q.pivot_table(index='dist',columns='size',values=f,aggfunc=['sum','count'],observed=False).to_string())
            J[n]['quakes']=dict(flagged=int(Q[f].sum()),n=len(Q),flagged_below55=int(Q[Q.mag<5.5][f].sum()),n_below55=int((Q.mag<5.5).sum()))
    # station health
    H={}
    for (p,d),x in LC.items():
        n=D[p]['near']; g=H.setdefault(n['net']+'.'+n['sta'],dict(lp=[],sp=[],days=0)); g['lp']+=x['hours_lp']; g['sp']+=x['hours_sp']; g['days']+=1
    rows=[]
    for k,g in H.items():
        a,b=[np.array([v if v else np.nan for v in g[z]],float) for z in ('lp','sp')]; ma,mb=np.nanmedian(a),np.nanmedian(b); o=(a>5*ma)|(b>5*mb); m=np.isfinite(a)
        rows.append(dict(station=k,days=g['days'],hours=int(m.sum()),normal_slow_nm_s=round(1e9*ma,1),normal_fast_nm_s=round(1e9*mb,1),slow_above5=round(100*np.mean(a[m]>5*ma),1),fast_above5=round(100*np.mean(b[m]>5*mb),1),either_above5=round(100*np.mean(o[m]),1)))
    H=pd.DataFrame(rows).sort_values('either_above5',ascending=False); H.to_csv('notquake/station_health.csv',index=False); w=H.hours/H.hours.sum()
    J['health']=dict(stations=len(H),slow=float((H.slow_above5*w).sum()),fast=float((H.fast_above5*w).sum()),either=float((H.either_above5*w).sum()),median_station=float(H.either_above5.median()),over10=int((H.either_above5>10).sum())); print(J['health']); print(H.to_string(index=False))
    ref={r['station']:(r['normal_slow_nm_s'],r['normal_fast_nm_s']) for r in rows}
    for n in ('rulec_noveto','rulec'):
        a=A[(A.rule==n)&~A.struck_M55]; z=0
        for r in a.itertuples():
            x=LC[(r.pair,r.day)]; e=D[r.pair]['near']; k=ref[e['net']+'.'+e['sta']]; i=int(r.hour); v=[x[q][i] if i<len(x[q]) else None for q in ('hours_lp','hours_sp')]; z+=bool((v[0] or 0)*1e9>5*k[0] or (v[1] or 0)*1e9>5*k[1])
        print(n,'left after list check',len(a),'of them in hours above 5x normal',z)
    a=A[A.rule=='rulec']; print(a.drop(columns=['rule']).to_string())
    json.dump(J,open('notquake/rates.json','w'),indent=1,default=float)
