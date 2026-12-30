"""Join the saved 72-96 day InSAR results to the four optical dates per patch."""
from pathlib import Path
import csv, json, math, datetime as dt,statistics
import os
d=Path('data/planet/regional/full')
if os.getenv('NEPAL_SAME')=='1':d=d/'holdout'
sites=json.loads((d/'sites.json').read_text())
def read(f):
 with f.open(encoding='utf-8-sig') as fp:return list(csv.DictReader(fp))
def write(f,rows):
 with (d/f).open('w',newline='') as fp:
  w=csv.DictWriter(fp,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def date(i):return dt.datetime.strptime(i[:8],'%Y%m%d').date()
def rads(k):
 s=sites[k];p=s['patch'];r=s['radar']
 assert p['look_frame'].startswith(r['speed_look']) and p['unit_id']==r['unit_id']
 L='speed_pairs_72_96d'
 return dict(site=k,unit=p['unit_id'],lat=p['centre_lat'],lon=p['centre_lon'],frame=p['look_frame'],pixels=p['n_pixels'],height_m=p['mean_height_m'],slope_deg=float(p['mean_slope_deg']),bearing_deg=float(p['facing_deg']),unit_bearing_deg=float(r['downslope_direction_deg']),ground=r['ground'],unit_rock_glacier_share=float(r['rock_glacier_share']),short_cm_y=float(r['speed_pairs_to_24d']),rate_cm_y=float(r[L]),lo_cm_y=float(r[L+'_low']),hi_cm_y=float(r[L+'_high']),weakest_low=float(r['lowest_bound_leave_one_year_out']),first_period_flag=r['flagged_to_2019'],later_period_flag=r['flagged_from_2020'])
def expect(k,name):
 i,j=dict(first=(0,1),repeat=(2,3),base=(0,2),later=(1,3))[name]
 s=sites[k];a,b=date(s['ids'][i]),date(s['ids'][j])
 x=rads(k)
 years=(b-a).days/365.25
 return dict(**x,start=str(a),end=str(b),years=years,pred_m=x['rate_cm_y']*years*.01*math.cos(math.radians(x['slope_deg'])))
def project(e,n,az):
 a=math.radians(az)
 return float(e)*math.sin(a)+float(n)*math.cos(a)
def merge(root):
 metrics=[];win=[]
 for k in sites:
  f,=root.glob('**/'+k+'_metrics.csv')
  inp=read(f)
  windows=read(f.with_name(k+'_windows.csv'))
  assert len(inp)==24
  for w in windows:
   w['axis_m']=project(w['east'],w['north'],rads(k)['bearing_deg'])
  win.extend(windows)
  for row in inp:
   x=expect(k,row['pair']);az=x['bearing_deg']
   r=dict(**{n:v for n,v in x.items() if n!='site'},**row)
   r.update(axis_m='',cross_m='',plane_axis_m='',unit_axis_m='',ratio_p90='')
   if r['east']!='':
    r.update(axis_m=project(r['east'],r['north'],az),cross_m=project(r['east'],r['north'],az+90),plane_axis_m=project(r['plane_east'],r['plane_north'],az),unit_axis_m=project(r['east'],r['north'],x['unit_bearing_deg']),ratio_p90=float(r['p90'])/abs(x['pred_m']))
   metrics.append(r)
 write('comparison.csv',metrics);write('matches.csv',win)
if __name__=='__main__':
 import sys
 write('radar.csv',[expect(k,'first') for k in sites])
 for k in sites:print(k,round(expect(k,'first')['pred_m']*100,1),'cm')
 if len(sys.argv)>1:merge(Path(sys.argv[1]))

