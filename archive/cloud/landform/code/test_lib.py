"""Tests on made-up terrain only; run before the freeze."""
import numpy as np, sys; sys.path.insert(0,'./work/results/landform/code'); from lib import *
y,x=np.mgrid[0:121,0:121]; d=np.hypot(x-60,y-60)*90.
def conehill(deg,h=1500): return np.maximum(0,h-d*np.tan(np.radians(deg))).astype('f4')+100
for a,want in [(30,0),(39,0)]:
    assert np.nanmax(excess(conehill(a),40))<1.0,a
E=excess(conehill(55),40); top=1500-1500/np.tan(np.radians(55))*np.tan(np.radians(40))
assert abs(E[60,60]-top)<.09*1500,(E[60,60],top)
S,n,e=slope_aspect(conehill(35)); assert abs(S[60,45]-35)<1 and e[60,45]<-.95 and n[45,60]>.95 and n[75,60]<-.95
E=np.zeros((21,21)); E[10,10:12]=10; E[7,7]=5; assert abs(primary(E,(10,10),.4)-20/len(patch_cells((10,10),.4,E.shape)[0]))<1e-9
Z=conehill(55); Z[50:55,50:55]=np.nan; assert np.isnan(excess(Z,40)[52,52]) and np.isfinite(excess(Z,40)[60,60])
sn=snap(np.where(d==0,50,10.).astype('f4'),*disk(500)); assert sn[60,64]==60*121+60 and sn[60,70]!=60*121+60
print('all synthetic tests pass; exact cone top',round(top),'found',round(float(excess(conehill(55),40)[60,60])))
