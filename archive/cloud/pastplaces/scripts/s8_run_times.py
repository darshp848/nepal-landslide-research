# Step 8: run Part B as frozen, and check the Langtang heat ranking in two weather datasets.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import warnings; warnings.filterwarnings('ignore')
import numpy as np, pandas as pd, io, s5_times as s, s4_models as m
print('hashes match; frozen at', m.check()); pd.set_option('display.width', 220)
T = s.table(); T.to_csv(s.O+'partB_years.csv', index=False, float_format='%.4g'); M = s.table(mid=True)
r = []
for reg, d in T.groupby('region', sort=False):
    for w in ('T0', 'T1', 'T3', 'T5'):
        for tr in (False, True): r.append(dict(s.test(d, w, trend=tr), dating='first visible'))
    if reg in ('STE', 'CHU'):
        for tr in (False, True): r.append(dict(s.test(d, 'T3', img='img_usgs', trend=tr), dating='first visible'))
    if reg != 'HMA':
        for tr in (False, True): r.append(dict(s.test(M[M.region == reg], 'T3', trend=tr), dating='middle of window'))
r = pd.DataFrame(r); r.to_csv(s.O+'partB_temperature.csv', index=False, float_format='%.4g'); print(r.round(4).to_string())
q = [s.rise(d) for _, d in T.groupby('region', sort=False)]+[s.rise(T[T.region == x], img='img_usgs') for x in ('STE', 'CHU')]
q = pd.DataFrame(q); q.to_csv(s.O+'partB_rise.csv', index=False, float_format='%.4g'); print(q.round(3).T.to_string())
# Langtang: how warm were the 7 and 30 days before 26 August 2026?
e = pd.read_csv(s.R+'lt_era5.csv', skiprows=3); e.columns = ['t', 'T']; e = e.set_index(pd.to_datetime(e.t))['T']
t = open(s.R+'lt_power.csv').read(); p = pd.read_csv(io.StringIO(t[t.index('YEAR'):])); p.index = pd.to_datetime(p.YEAR.astype(str)+p.DOY.astype(str).str.zfill(3), format='%Y%j'); p = p.T2M.where(p.T2M > -900)
o = []
for nm, x in (('ERA5', e), ('MERRA-2 (NASA POWER)', p)):
    for a in (1950, 1980, 1981):
        for w in (7, 30, 56):
            v = pd.Series({y: x[pd.Timestamp(y, 8, 26)-pd.Timedelta(days=w):pd.Timestamp(y, 8, 25)].mean() for y in range(max(a, x.index[0].year), 2027)}).dropna()
            if len(v) < 40 or (nm != 'ERA5' and a < 1981): continue
            f = np.polyfit(v.index[:-1], v.values[:-1], 1); d = v-np.polyval(f, v.index)
            o.append(dict(data=nm, since=v.index[0], years=len(v), days=w, rank_warmest=int((v > v.iloc[-1]).sum()+1), rank_after_removing_trend=int((d > d.iloc[-1]).sum()+1), above_mean_degC=v.iloc[-1]-v.iloc[:-1].mean(), above_trend_degC=d.iloc[-1], trend_degC_per_decade=f[0]*10))
o = pd.DataFrame(o); o.to_csv(s.O+'langtang_heat_check.csv', index=False, float_format='%.4g'); print(o.round(2).to_string())
