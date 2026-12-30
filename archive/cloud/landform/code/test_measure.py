"""Made-up slopes only: does the cut measure have the right sign, does the walk find the foot?"""
import sys; sys.path.insert(0,'./work/results/landform/code'); from l3_measure import *
x=np.arange(0,120)*90.; 
def prof(hi,lo): # valley wall falling east: upper gradient hi for 1000 m of drop, lower gradient lo for 500 m, then flat
    z=np.where(x<1000/hi,1500-hi*x,np.maximum(0,500-lo*(x-1000/hi))); return np.tile(z,(41,1)).astype('f4')
s=fall(prof(.8,.8),20,8)[0]; cutin=fall(prof(.6,1.2),20,8)[0]; apron=fall(prof(1.2,.6),20,5)[0]; print('straight',round(s,3),'cut-in foot',round(cutin,3),'gentle foot',round(apron,3)); assert abs(s)<.08 and cutin>.1 and apron<-.1
(c,(i,j))=fall(prof(.8,.8),20,8); assert abs(j*90-1500/.8)<300
print('ok')
