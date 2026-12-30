"""Dry run with random numbers in place of the landform measures (written to a scratch folder)."""
import sys; sys.path.insert(0,'./work/results/landform/code'); import l4_tests as t4; from l4_tests import *
O=W/'dry'; O.mkdir(exist_ok=True); rng=np.random.default_rng(1)
C=pd.read_csv(F/'cases_frozen.csv'); C=C[C.reason=='used']; L=pd.read_parquet(F/'like_slopes.parquet'); DC=pd.read_csv(F/'decoys.csv'); DL=pd.read_parquet(F/'decoy_like_slopes.parquet')
for n,t in dict(cases=C,likes=L,decoys=DC,decoy_likes=DL).items():
    t=t.copy()
    for k in ['E30','E35','E40','E45','cut','low']: t[k]=rng.normal(size=len(t))
    t.to_parquet(O/f'{n}.parquet')
t,td,R_,dec,sec=test_a(O); print(R_[['what','score','n','above','share','lo','hi','median_rank']].round(3).to_string()); print(dec.round(3).to_string()); print(sec)
for r in REG: Z=load(r)[1]['Z']; np.savez(W/f'E_{r}.npz',E40=rng.gamma(1.,50.,Z.shape))
import time; a=time.time(); rows,g,co,_=test_b(20); print(rows.round(3).to_string(),g,co,time.time()-a,'s')
for r in REG: (W/f'E_{r}.npz').unlink()
