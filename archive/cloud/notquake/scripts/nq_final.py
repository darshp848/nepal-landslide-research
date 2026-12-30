# Final tables: summary.csv (all rules against the marks) and cases.csv (all cases, for the reader). Run from results/.
import json,numpy as np,pandas as pd
from scipy.stats import beta
def cp(k,n,a=.05): return (0. if k==0 else beta.ppf(a/2,k,n-k+1), 1. if k==n else beta.ppf(1-a/2,k+1,n-k))
M=pd.read_csv('notquake/cases_scored.csv').merge(pd.read_csv('notquake/rulec_cases.csv'),on='case',how='left').merge(pd.read_csv('notquake/rulec_misses.csv')[['case','why']].rename(columns={'why':'rulec_result'}),on='case',how='left')
J=json.load(open('notquake/rates.json')); u=M[M.usable==True]; big=u[(u.volume_Mm3>=10)&(u.near_km<=150)]; R=[]
NAME=dict(second_rule='Second rule (frozen)',low_limit_variant='Lower limit (-0.2)',rival='Rival: slow waves only',rulec='Rule C with filter',rulec_noveto='Rule C without filter')
for n in NAME:
    st=(n if n!='rulec_noveto' else 'rulec')+'_struck'; o=dict(rule=NAME[n])
    for lab,d in (('all',u),('mark',big)):
        k=int(d[n].le(180).sum()); N=len(d); o.update({f'{lab}_caught':k,f'{lab}_n':N,f'{lab}_pct':round(100*k/N),f'{lab}_lo':round(100*cp(k,N)[0]),f'{lab}_hi':round(100*cp(k,N)[1]),f'{lab}_lo4':round(100*cp(k,N,.0125)[0]),f'{lab}_hi4':round(100*cp(k,N,.0125)[1])})
        o[f'{lab}_after_check']=int((d[n].le(180)&d[st].isna()).sum()) if n!='rulec_noveto' else None
    v=u[n][u[n].le(180)]; o['median_s']=float(v.median()); o['max_s']=float(v.max())
    for l,k in (('raw','raw'),('after_M55','checked'),('after_M45','checked45')): o.update({f'fa_{k}':J[n][l]['per_year'],f'fa_{k}_lo':J[n][l]['lo'],f'fa_{k}_hi':J[n][l]['hi'],f'fa_{k}_lo4':J[n][l]['lo4'],f'fa_{k}_hi4':J[n][l]['hi4'],f'fa_{k}_n':J[n][l]['n']})
    o.update({'q_'+a:b for a,b in J[n]['quakes'].items()}); R.append(o)
S=pd.DataFrame(R); S.to_csv('notquake/summary.csv',index=False)
K=M.rename(columns=dict(near='near_station',near_km='near_station_km',second='second_station',second_km='second_station_km',second_rule='second_rule_alarm_s',low_limit_variant='low_limit_alarm_s',rival='rival_alarm_s',rulec='rule_c_alarm_s',rulec_result='rule_c_result',result='second_rule_result',result_variant='low_limit_result',slow_near='slow_rise_near',slow_second='slow_rise_second',fast_near='fast_rise_near',ratio_at_peak='log10_slow_over_fast_at_peak',second_rule_struck='second_rule_cancelled_by',low_limit_variant_struck='low_limit_cancelled_by',rival_struck='rival_cancelled_by',rulec_struck='rule_c_cancelled_by'))
K['tested']=np.where(K.usable==True,'yes',np.where(K.status=='count','no: no open usable record within 300 km','no: '+K.reason.fillna('')))
cols=['case','place','time_utc','time_error_s','lat','lon','volume_Mm3','vol_low','vol_high','volume_basis','type','source','tested','near_station','near_station_km','second_station','second_station_km','second_rule_alarm_s','second_rule_result','low_limit_alarm_s','low_limit_result','rival_alarm_s','result_rival','rule_c_alarm_s','rule_c_result','second_rule_cancelled_by','low_limit_cancelled_by','rival_cancelled_by','rule_c_cancelled_by','quake_same_time','slow_rise_near','slow_rise_second','fast_rise_near','log10_slow_over_fast_at_peak','side_on_deg']
K[cols].round(2).to_csv('notquake/cases.csv',index=False)
