# Steps 3 and 5: causes of misses by the fixed order, shares with exact intervals. Run from results/. Writes notquake/cases_scored.csv
import sys; sys.path.insert(0,'notquake/scripts')
exec(open('notquake/scripts/nq_score.py').read().split("\nif __name__")[0])
A=pd.read_csv('notquake/cases_sealed.csv'); S=pd.read_csv('notquake/case_scores.csv').drop(columns=['place','time_utc','volume']); M=A.merge(S,on='case',how='left'); E=pd.read_csv(C+'/Events.csv',skiprows=[1]).set_index('Eid')
def cause(r,n='second_rule'):
    if r.usable!=True: return ''
    v=r[n]
    if v<=180: return 'caught'
    if isinstance(r.quake_same_time,str): return 'earthquake at the same time'
    if r.clipped==True: return 'clipped'
    if not r.slow_near>=10: return 'too weak in slow waves, near station'
    if r.second==r.second and not r.slow_second>=10: return 'too weak in slow waves, second station only'
    if not r.fast_near>=10: return 'fast shaking too weak'
    if v==v: return 'in time but late'
    return 'ratio too low (looks like a quake)'
M['result']=M.apply(cause,axis=1); M['result_variant']=M.apply(lambda r:cause(r,'low_limit_variant'),axis=1); M['result_rival']=M.apply(lambda r:('caught' if r.rival<=180 else 'missed') if r.usable==True else '',axis=1)
def pushangle(r):
    """degrees between the mapped slide direction (crown to tip) and the direction to the near station, folded to 0-90; 90 = side-on"""
    if not str(r.sid).startswith('U') or r.usable!=True: return np.nan
    e=E.loc[int(r.sid[1:])]; c=[pd.to_numeric(e[k],errors='coerce') for k in ('Crown_lat','Crown_lon','Tip_lat','Tip_lon')]
    if any(pd.isna(c)): return np.nan
    st=next(s for s in R[r.case]['stations'] if s['net']+'.'+s['sta']==r.near); az=lambda a,b,p,q:np.degrees(np.arctan2((q-b)*np.cos(np.radians(a)),p-a))
    d=abs(az(c[0],c[1],c[2],c[3])-az(c[0],c[1],st['lat'],st['lon']))%180; return round(min(d,180-d))
M['side_on_deg']=M.apply(pushangle,axis=1); M.to_csv('notquake/cases_scored.csv',index=False)
if __name__=='__main__':
    u=M[M.usable==True]; print(len(M),'listed',len(u),'usable'); print(u.result.value_counts().to_string()); print(u.result_variant.value_counts().to_string())
    big=u[(u.volume_Mm3>=10)&(u.near_km<=150)]; print('mark group causes'); print(big.result.value_counts().to_string())
    def sh(d,lab):
        o=[lab]
        for n in ('second_rule','low_limit_variant','rival'):
            k=int(d[n].le(180).sum()); K=len(d); kk=int((d[n].le(180)&d[n+'_struck'].isna()).sum()); o.append(f'{n} {k}/{K}={100*k/max(K,1):.0f}% ({100*cp(k,K)[0]:.0f}-{100*cp(k,K)[1]:.0f}), after check {kk}={100*kk/K:.0f}% ({100*cp(kk,K)[0]:.0f}-{100*cp(kk,K)[1]:.0f})' if K else 'none')
        print(' | '.join(o))
    sh(u,'all'); sh(big,'mark group')
    for a,b in ((4.5,10),(10,25),(25,60),(60,400)): sh(u[(u.volume_Mm3>=a)&(u.volume_Mm3<b)],f'vol {a}-{b}')
    for a,b in ((0,20),(20,50),(50,100),(100,150),(150,300)): sh(u[(u.near_km>=a)&(u.near_km<b)],f'km {a}-{b}')
    x=u.copy(); x['site']=x.place.str.replace(' 2','').replace({'Taoyuan (near Butangbunasi)':'Butangbunasi / Fuxing'}); f=x.sort_values('time_utc').groupby('site').head(1); sh(f,'first case per place'); g=f[(f.volume_Mm3>=10)&(f.near_km<=150)]; sh(g,'first per place, mark group')
    ow=u[u.volume_low.ge(10)] if 'volume_low' in u else u[u.vol_low.fillna(u.volume_Mm3).ge(10)&u.near_km.le(150)]; sh(ow,'mark group, low volume estimate >=10')
    nb=big[big.volume_basis=='volume']; sh(nb,'mark group, volume not from mass')
    sa=big['second_rule_alone'].le(180); print('near station alone, mark group',int(sa.sum()),len(big),'all',int(u.second_rule_alone.le(180).sum()),len(u))
    from scipy.stats import spearmanr
    z=u[u.quake_same_time.isna()&(u.slow_near>=10)]; print('ratio at peak v distance',spearmanr(z.near_km,z.ratio_at_peak),len(z))
    print('median km: ratio too low',u[u.result.str.startswith('ratio')].near_km.median(),'caught',u[u.result=='caught'].near_km.median())
    print(u[['place','near_km','volume_Mm3','result','second_rule','rival','rival_struck','side_on_deg','ratio_at_peak']].assign(place=u.place.str[:22],result=u.result.str[:30],rival_struck=u.rival_struck.str[:12]).sort_values('near_km').to_string(index=False))
