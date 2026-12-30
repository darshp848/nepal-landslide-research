"""Pilot artificial test. Move only a 300m footprint 0.12m east and 0.09m north."""
import numpy as np,runpy,sys,csv
from scipy.ndimage import gaussian_filter,shift
rng=np.random.default_rng(123)
a=gaussian_filter(rng.normal(size=(400,400)),1.5)*3000+2500
mask=np.zeros_like(a,bool);mask[150:250,150:250]=True
b=np.where(mask,shift(a,[-.03,.04]),a)
x=np.array([a,b,a,b])
np.savez('pilot.npz',patch=mask,red=x,nir=x,flags=np.full(x.shape,9,'uint8'))
sys.argv=['seven_match.py','pilot']
runpy.run_path('seven_match.py')
m=next(csv.DictReader(open('pilot_metrics.csv')))
assert m['quality']=='OK' and abs(float(m['east'])-.12)<.035 and abs(float(m['north'])-.09)<.035,m
print('pilot passed')
