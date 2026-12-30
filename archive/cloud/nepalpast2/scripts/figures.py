"""Figures of nepalpast2. usage: figures.py CACHE OUTDIR"""
import os,sys,json; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
exec(open(os.environ["CS_PLUGINS"]+"/claude-science/skills/sci-core-figure-style/kernel.py","rb").read())
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt,numpy as np,pandas as pd,geopandas as gpd,match
from lslib import *; from pyproj import CRS,Transformer; from concurrent.futures import ThreadPoolExecutor
W,out=sys.argv[1:3]; D=pd.read_csv(out+'/nepalpast2_events.csv'); apply_figure_style(sizes=(11,10,9))
# extra numbers
f=gpd.read_file(W+'/lists/roback/Roback_Nepal_final_files/Full20170209.shp').to_crs(32645); f['km2']=f.geometry.area/1e6; f=f[f.km2>=.1]
for n,la,lo in (('Langtang Lirung',28.288,85.527),('Chamar',28.534,84.935)):
    q=gpd.GeoSeries(gpd.points_from_xy([lo],[la]),crs=4326).to_crs(32645).iloc[0]; d=f.geometry.distance(q)/1000; print(n,'nearest mapped 2015 slide >=0.1 km2, km:',round(d.min(),2),'km2',round(f.km2[d.idxmin()],2))
A=pd.read_csv('./work/packet/alaska_cases.csv'); A=A[(A.region=='STE')&(A.first_year_seen.between(1999,2019))&(A.area_km2_if_known>=.5)]
g=gpd.read_file(W+'/lists/ste/StEliasRockAvalanches/StEliasRockAvalanches.shp'); E=pd.read_csv(W+'/ste_blind_events.csv').set_index('id'); hit=[]
for r in A.itertuples():
    j=((g.Lat_hs-r.lat)**2+((g.Long_hs-r.lon)*.5)**2+(g.ImageYear-r.first_year_seen)**2*1e-4).idxmin(); i='STE_'+str(g.RA[j]); hit.append(bool(E.found[i]) if i in E.index else None)
print('packet list >=0.5:',len(A),'matched to survey',sum(h is not None for h in hit),'found',sum(bool(h) for h in hit))
def wil(k,n,z=1.96): p=k/n; c=(p+z*z/2/n)/(1+z*z/n); h=z*np.sqrt(p*(1-p)/n+z*z/4/n/n)/(1+z*z/n); return c-h,c+h
# ---------- figure 1: map
# Shows: Published events near ice in and around Nepal: map, longitude across, latitude up. 22 earthquake slides, 11 of them on the China side, 5 other events in Nepal and 1 in Sikkim.
# Changed: the legend now says how many earthquake slides lie on the China side, names Sikkim, and sits below the map.
# Methods: 1. Take the published lists. 2. Keep events within 3 km of mapped ice and 0.1 km2 or more where the size is given. 3. Draw glaciers and national borders behind.
ne=gpd.read_file('zip://'+W+'/lists/ne.zip'); ne=ne[ne.ADMIN=='Nepal']; ice=gpd.read_file(W+'/rgi/nepal.gpkg')
fig,ax=plt.subplots(figsize=(8,4.6)); ne.boundary.plot(ax=ax,color='#6B6B6B',lw=.9); ice.plot(ax=ax,color='#A9D3E6',lw=0)
q=D[D.earthquake_triggered]; o=D[~D.earthquake_triggered&(D.country!='India')]; s=D[D.country=='India']
ax.scatter(q.lon,q.lat,s=26,marker='^',color='#C46A1B',alpha=.75,lw=0,label=f'April 2015 earthquake ({len(q)}: {(q.country=="Nepal").sum()} in Nepal, {(q.country!="Nepal").sum()} on the China side)'); ax.scatter(o.lon,o.lat,s=60,color='#1B3A6B',label=f'other triggers, Nepal ({len(o)})',zorder=5); ax.scatter(s.lon,s.lat,s=40,facecolor='none',edgecolor='#1B3A6B',label=f'other trigger, Sikkim in India ({len(s)})',zorder=5)
for r,t,dx,dy in zip(o.itertuples(),('Seti 2012','Saldim 2017','Nupchu 2022','Langtang Lirung 2026','Chamar 2026'),(-.35,-.1,-.1,.35,-.45),(.45,.75,.6,.75,.75)): ax.annotate(t,(r.lon,r.lat),(r.lon+dx,r.lat+dy),ha='center',arrowprops=dict(arrowstyle='-',lw=.6,color='#444'),fontsize=10)
ax.set_xlim(79.9,88.7); ax.set_ylim(25.9,30.7); ax.set_aspect(1/np.cos(np.radians(28.3))); ax.set_xlabel('longitude (°E)'); ax.set_ylabel('latitude (°N)'); fig.legend(*ax.get_legend_handles_labels(),loc='upper center',bbox_to_anchor=(.52,-.01),title='glaciers in light blue'); ax.margins(0); ax.set_title('Published collapses near ice in and around Nepal: too few for a history test')
p=out+'/nepalpast2_fig1_map.png'; fig.savefig(p); check_figure(fig,p,8,8,pictures=False); plt.close(fig)
# ---------- figure 2: before and after
def crop(lat,lon,day,km=8):
    f=[x for x in search('landsat-c2-l2',[lon-.01,lat-.01,lon+.01,lat+.01],f'{day}T00:00:00Z/{day}T23:59:59Z') if x['id'].endswith('T1')]; crs=CRS.from_epsg(32645); X,Y=Transformer.from_crs(4326,crs,always_xy=True).transform(lon,lat); H=km*500; tr,h,w=grid((X-H,Y-H,X+H,Y+H))
    b=None
    for x in f:                                             # neighbouring rows of one pass are joined
        n=[read(x['assets'][k]['href'],crs,tr,h,w).astype(np.float32)*2.75e-5-.2 for k in ('swir16','nir08','green')]; b=n if b is None else [np.where(c<=-.199,d,c) for c,d in zip(b,n)]
    return np.sqrt(np.clip(np.stack([b[0]*1.6,b[1],b[2]],-1)/1.05,0,1)),f[0]['properties']['platform'].replace('landsat-','Landsat ')
R=[('Langtang 2015',28.236,85.50,'Langtang village avalanche'),('Seti 2012',28.5304,84.051,'Seti'),('Nupchu 2022',27.7743,87.9411,'Nupchu'),('Langtang Lirung 2026',28.288,85.527,'Langtang Lirung'),('Chamar 2026',28.534,84.935,'Chamar')]
J=[(r[1],r[2],str(D[D.place.str.startswith(r[3])].iloc[0][c])) for c in ('last_image_without_it','first_image_with_it') for r in R]
J[7]=(*J[7][:2],'2022-10-28')   # Nupchu: the first image with it is striped, this one is clear
with ThreadPoolExecutor(5) as ex: I=list(ex.map(lambda j:crop(*j),J))
# Shows: Five published events before and after: ten Landsat pictures, 8 km wide, before in the top row and after below.
# Methods: 1. Take the last clear and first clear Landsat picture around each published date. 2. Colour by shortwave infrared, near infrared and green. 3. Centre each on the published point.
fig,ax=plt.subplots(2,5,figsize=(10,4.7))
for k,(im,sat) in enumerate(I):
    a=ax[k//5,k%5]; a.imshow(im); a.set_xticks([]); a.set_yticks([]); a.set_xlabel(J[k][2]+'\n'+sat); n=im.shape[0]
    if k<5: a.set_title(R[k][0])
    if k==0: a.plot([10,10+2000/30],[n-14]*2,color='w',lw=3); a.text(10,n-24,'2 km',color='w')
ax[0,0].set_ylabel('before'); ax[1,0].set_ylabel('after'); fig.tight_layout(); p=out+'/nepalpast2_fig2_before_after.png'; fig.savefig(p,dpi=135); check_figure(fig,p,10,8,pictures=False); plt.close(fig)
# ---------- figure 3: the test
# Shows: The test against its pass marks: points with 95 % intervals, share across, one row per test, pass marks as ticks. Found 33 of 59, 56 of 100 and 1 of 4.
# Methods: 1. Count events found and candidates confirmed, both on known events. 2. Give each share a 95 % Wilson interval. 3. Mark the pass level fixed in advance.
T=[('Saint Elias events of 0.5 km² or more:\nfound',33,59,.6),('Saint Elias kept candidates:\nin the survey',56,100,2/3),('Known Nepal events:\nfound',1,4,.75),('Saint Elias events of 0.1 to 0.5 km²:\nfound',30,85,None)]
fig,ax=plt.subplots(figsize=(6.2,3.2))
for y,(t,k,n,m) in enumerate(T[::-1]):
    lo,hi=wil(k,n); print(t,k,n,round(k/n,3),'95%',round(lo,2),round(hi,2)); ax.plot([lo*100,hi*100],[y,y],color='#1B3A6B',lw=2); ax.scatter(100*k/n,y,s=60,color='#1B3A6B',zorder=4,label='measured, with 95 % interval' if y==0 else None); ax.text(102,y,f'{k} of {n}',va='center')
    if m: ax.plot([m*100]*2,[y-.3,y+.3],color='#C46A1B',lw=3,label='pass mark' if y==1 else None)
ax.set_yticks(range(4),[t[0] for t in T[::-1]]); ax.set_xlim(0,101); ax.set_ylim(-.5,3.5); ax.set_xlabel('share (%)'); ax.set_title('All three pass marks were missed'); fig.legend(*ax.get_legend_handles_labels(),loc='upper center',bbox_to_anchor=(.55,.0),ncols=2)
p=out+'/nepalpast2_fig3_test.png'; fig.savefig(p); check_figure(fig,p,7.2,8,pictures=False)
