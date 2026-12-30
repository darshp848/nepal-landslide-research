import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from pairs import units
from published import optical,radar
from matplotlib.patches import Rectangle
from matplotlib.ticker import MultipleLocator,StrMethodFormatter
s=units();a=optical().to_crs(4326);b=radar().to_crs(4326)
ink='#183244';muted='#466173'; gold='#CB681D';teal='#087B76'
fig=plt.figure(figsize=(10.6,5.35),facecolor='white')
fig.text(.064,.916,'The published slopes lie below the search area',fontsize=18,weight='bold',color=ink)
fig.text(.064,.851,'The 20 optical candidates reach 3,149 m at most. The lowest estimated unit mean is 3,543 m.',fontsize=11,color=muted)
for i,(pos,l,r,d,u,step) in enumerate([([.066,.222,.522,.526],84.45,86.59,27.73,28.79,.5),([.673,.222,.298,.526],85.685,86.095,27.75,28.07,.1)]):
 ax=fig.add_axes(pos)
 ax.set_facecolor('#F4F7F8')
 ax.scatter(s.lon,s.lat,s=1.45 if not i else 7,edgecolor='none',color='#597686',alpha=.61,label='All 11,401 unit centres')
 ax.add_patch(Rectangle((85.75-99*.2/1039,27.95-616*.1/587),1190*.2/1039,656*.1/587,fc='none',ec=teal,lw=1,ls='--'))
 for ds,marker,col,label in [(b,'x',gold,'11 post-earthquake sites'),(a,'o',teal,'20 optical candidates')]:
  pts=ds.to_crs(32645).centroid.to_crs(4326)
  ax.scatter(pts.x,pts.y,s=[9,28][i],marker=marker,color=col,linewidths=1.2 if marker=='x' else .2,label=label,zorder=4)
 ax.set(xlim=(l,r),ylim=(d,u))
 ax.xaxis.set_major_locator(MultipleLocator(step));ax.yaxis.set_major_locator(MultipleLocator([.25,.1][i]))
 ax.xaxis.set_major_formatter(StrMethodFormatter('{x:.1f}°E'));ax.yaxis.set_major_formatter(StrMethodFormatter('{x:.2f}°N'))
 ax.grid(color='white',lw=1);ax.set_axisbelow(True);ax.tick_params(length=0,pad=4,colors=muted,labelsize=8)
 for sp in ax.spines.values():sp.set_visible(False)
 ax.set_title(['Central Nepal and adjoining terrain','Detail of the outlined area'][i],loc='left',color=ink,weight='bold',fontsize=11,pad=8)
 if not i:ax.add_patch(Rectangle((85.685,27.75),.41,.32,fill=False,ec=ink,lw=1.1))
 else:
  ax.text(85.811,27.816,'No unit centre inside\nthe dashed survey window',color=teal,fontsize=8.5,ha='center',va='center')
  ax.legend(loc='upper center',bbox_to_anchor=(-.53,-.118),frameon=False,ncol=3,fontsize=9,markerscale=1.45,labelcolor=ink)
fig.text(.065,.036,'Approximate centres from Van Wyk de Vries et al. (2024) and Lacroix et al. (2022), CC BY. The studies share a site. Elevation from Copernicus DEM.',color=muted,fontsize=8)
fig.savefig('out/coverage.png',dpi=200)
