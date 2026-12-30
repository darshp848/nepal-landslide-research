"""Known-answer checks for the walking solver on made-up ground."""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from geo import *
z=np.zeros((NY,NX),'f4'); ok=np.ones((NY,NX),bool); ok[:,300]=False                     # flat, a river along column 300
safe=np.zeros((NY,NX),bool); safe[:,340:]=True                                             # safe ground 400 m east of the river
cols=np.arange(280,351); n=len(cols); cell=(300*NX+cols).astype('i4')                     # one road, row 300, with a bridge over the river
src=np.r_[np.arange(n-1),np.arange(1,n)].astype('i4'); adj=np.r_[np.arange(1,n),np.arange(n-1)].astype('i4'); o=np.argsort(src,kind='stable'); src,adj=src[o],adj[o]
off=np.r_[0,np.cumsum(np.bincount(src,minlength=n))].astype('i4'); br=((cols[src]==300)|(cols[adj]==300)).astype('u1')
net=dict(cell=cell,z=np.zeros(n,'f4'),off=off,adj=adj,len=np.full(len(adj),10.,'f4'))
up=math.exp(-.175)/math.exp(-3.5*.05)                                                     # flat Tobler = 1 m/s by construction
b=solve(z,ok,safe,20,net,br,0); c=solve(z,ok,safe,20,net,br,1); a=solve(z,ok,safe,-1,net,br,0)
at=lambda q,r,cc:float(q[0][r*NX+cc])
print('b road house, 500 m east by road: expect 500 s, got',round(at(b,300,290),1),'crossed flag',int(b[1][300*NX+290])); assert abs(at(b,300,290)-500)<1 and b[1][300*NX+290]==1
print('b house 50 m off the road: expect 450 on the road + 70.7 m cut across at 0.6 = 567.9 s, got',round(at(b,305,290),1)); assert abs(at(b,305,290)-567.9)<1
print('b house 150 m off the road: beyond 100 m, expect none, got',at(b,315,290)); assert np.isinf(at(b,315,290))
print('c with the bridge gone: expect none, got',at(c,300,290)); assert np.isinf(at(c,300,290))
print('a west bank, river not crossable: expect none, got',at(a,300,290)); assert np.isinf(at(a,300,290))
print('a east bank 200 m: expect 333 s, got',round(at(a,300,320),1)); assert abs(at(a,300,320)-333.3)<1
print('climb 10 m in 10 m off path at 1 m/s: floor 540 m/h x 1/1.4 -> 93.3 s, got',round(cost(10,10),1)); assert abs(cost(10,10)-93.33)<.1
print('all solver checks passed')
