import unittest
from score import *
import simulation as sim
class Rules(unittest.TestCase):
 def test_jump(self):
    a=pd.DataFrame({'x':[0,0,0,0,70,70,70,70,70,70,70,70]})
    v,g=speeds(a)
    self.assertEqual(v[7],10);np.testing.assert_array_equal(g[7:],0)
    a.loc[2]=np.nan;self.assertTrue(np.isnan(speeds(a)[1][7]))
 def test_history(self):
    t=np.arange(2500);v=np.random.default_rng(3).uniform(size=len(t))
    for lo in [np.zeros(len(t),int),t-730]:
        m,q=histories(t,v,lo)
        self.assertTrue(np.isnan(m[:90]).all())
        for j in [90,91,900,1230,2499]:
            i=np.where((t<=j-90)&(t>=lo[j]))[0];i=i[np.argsort(v[i])]
            w=np.cumsum(2.**((t[i]-j)/1826.25))
            self.assertEqual(m[j],v[i[-1]]);self.assertEqual(q[j],v[i[np.searchsorted(w,.995*w[-1])]])
 def test_future(self):
    x=pd.DataFrame({'x':np.arange(1500.)},index=pd.date_range('2015-01-01',periods=1500))
    for step in [1,12]:
        b=features(x,step);c=features(x.iloc[:1251],step)
        pd.testing.assert_frame_equal(c,b.loc[c.index])
        self.assertFalse(c.valid.iloc[:600].any());self.assertTrue(c.valid.iloc[-1])
        self.assertFalse(features(x,step,1).valid.any())
    self.assertFalse(features(x.iloc[:600]).valid.any())
 def test_limits(self):
    a=pd.DataFrame(dict(C=[3.,3.,4.],B=[1.5,2.,2.1],Q=[0.,0.,1.],F=[1.,2.,3.]))
    self.assertEqual(sum(flags(a,'B1.5')),2);self.assertEqual(sum(flags(a,'F',2)),1)
    self.assertEqual(sum(flags(a,'A')),3)
    self.assertEqual(runs(np.array([0,30,61]))[0].tolist(),[0,61])
    d=D['Veslemannen']
    self.assertEqual(assess('Veslemannen',[d-91,d-90,d-1],d,'major'),(1,[90]))
    self.assertEqual(assess('Veslemannen',[d-7],d,'original'),(1,[]))
 def test_curve(self):
    for step in [1,6]:
        for rule in ['C','F']:
            a=pd.DataFrame({rule:[1.,3.,4.,4.,8.,9.,1.]},index=np.array([0,18,36,72,78,90,96]))
            a.loc[18,rule]=1.
            for r in curve('x',a,rule,300,step).itertuples():
                self.assertEqual(r.false_major,sum(len(b) for b,_ in starts(a,rule,r.k,step)))
 def test_pair(self):
    def b(g,m,u):return pd.DataFrame([dict(g=g,m=m,u=u,q=m,t=100,valid=True)])
    z=combine({'a':b(9,10,1),'b':b(2,1,1),'c':b(10,1,2)},2)
    self.assertTrue(flags(z,'A').iloc[0]);self.assertFalse(flags(z,'B1.5').iloc[0])
    self.assertEqual(z.F.iloc[0],9)
 def test_sim_prefix(self):
    x=np.cumsum(np.exp(np.random.default_rng(41).normal(size=1095)))
    grid=np.array([1.,2.,3.])
    s,c,e=sim.detector(x,grid);t,d,f=sim.detector(x[:900],grid)
    for j in range(3):
        for k in range(3):self.assertEqual([i for i in s[j,k,:c[j,k]] if i<900],list(t[j,k,:d[j,k]]))
 def test_match(self):
    a=fit([(np.array([1.,2.,np.inf]),np.array([2.,4.,0.]))],3.)
    self.assertEqual(a['prob_high'],.5)
if __name__=='__main__':unittest.main()
