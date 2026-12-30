from common import *
from sklearn.linear_model import LogisticRegression
from scipy.special import expit
A=Audit(F)
def get(t):return read(F,t)
frozen=get('cases_frozen')
d=frozen.merge(get('paths'),how='left',validate='1:1')
d['survey']=d['list'].isin(['StElias','Chugach','GlacierBay'])
d['vol']=d.volume_m3.fillna(pd.Series(np.where(d.area_is=='total',10**((np.log10(d.area_m2)-1.9)/.57),.186*d.area_m2**1.35),index=d.index))
d['warm']=d.month.between(5,10).eq(d.lat>0)
d['grade']=d.grade.mask(d.case_id=='L15','C')
d['main']=d.outcome.mask(d.case_id=='L07','excluded')
def eligible(col):
    t=d[d.reaches_river.eq(True)&d[col].isin(['yes','no'])].copy()
    t['y']=t[col].eq('yes')
    return t
X=eligible('main');old=eligible('outcome');wide=eligible('outcome_wide').query("case_id!='L07'")
outside=X[~X.survey];weak=X[~X.case_id.isin(['L09','L15'])]
runs=[X,outside,weak,old,old[~old.survey],X[X.river_at_km<=20]]
def gate(t):
    l=t[t.y];n=t[~t.y]
    return [len(l),l.place.nunique(),l.region.nunique(),len(n),sum(~n.survey),n.region.nunique(),int(len(l)>=15 and l.region.nunique()>=4 and len(n)>=25)]
for (_,r),t in zip(get('gate').iterrows(),[X,runs[-1],X[X.river_at_km<=10],weak,old,X[X.dem_from_before.eq(True)],wide]):
    A.check(r.iloc[0]+' | long places regions short non-surveyShort shortRegions pass',np.array(r.iloc[1:],int),gate(t))
s=X[X.survey]
for (_,r),q in zip(get('survey_shares').iterrows(),[s,s[s.river_at_km<=10],s[s.river_at_km<=20],s[s.area_m2.between(1e5,5e5,inclusive='left')],s[s.area_m2.between(5e5,2e6,inclusive='left')],s[s.area_m2>=2e6],s[s.entry_on_ice.eq(True)],s[s.entry_on_ice.eq(False)],*[s[s['list']==k] for k in ['StElias','Chugach','GlacierBay']]]):
    A.check('survey '+r.kind+' | long n fraction exact95',list(r.iloc[2:]),[sum(q.y),len(q),q.y.mean(),*cp(sum(q.y),len(q))])
toe=get('path_check_st_elias').iloc[:,1]
A.check('St Elias n median m within500 within1000',[220,125,.895,.945],[len(toe),toe.median(),round((toe<=500).mean(),3),round((toe<=1000).mean(),3)])
A.check('Zhong 34 long short unknown',[3,19,12],[(d[d['list']=='Zhong2024'].main==k).sum() for k in ['yes','no','cannot tell']])
A.check('late/undated and remaining unclear',[6,14],[sum(d.main.eq('cannot tell')&d.outcome_wide.eq(k)) for k in ['yes','cannot tell']])
A.unknown('claim 78 whole Zhong table (wider outcome)','29/60 and 14/60','original rows missing, cannot verify >400 or literature search')
A.unknown('verified outcomes, river tracing, times of height acquisition','as reported','no independent imagery, source papers or rasters')
def measures(c,y):
    a,b=c[y].sum(),sum(y)
    return [a,b,a/b,*cp(a,b)]
rr=iter(get('published_thresholds').values)
for t in X,outside:
    for angle in (t.angle500,t.angle1000):
        for c in [(angle<60)&(t.slope5>10),~((angle>60)&(t.slope5<10)),angle<60,t.slope5>10]:
            r=next(rr); A.check(fmt(r[:2])+' | caught n rate CP95 then false',list(r[2:]),measures(c,t.y)+measures(c,~t.y))
names='angle slope narrow ice water season size fall'.split()
def design(t):
    return np.stack((t.angle500,t.slope5,np.log10(t.width_m),t.ice_share,np.log10(t.water_km2),t.warm,np.log10(t.vol),t.fall_m/1000),1).astype(float)
def fit(x,y,train,features,C=1):
    z=x[:,features].copy()
    if np.isnan(z).any():
        j=np.isnan(z);z[j]=np.broadcast_to(np.nanmedian(z[train],0),z.shape)[j]
    z=(z-z[train].mean(0))/np.maximum(1e-10,z[train].std(0))
    m=LogisticRegression(C=C,class_weight='balanced',max_iter=500).fit(z[train],y[train])
    return m.decision_function(z),m.coef_[0]
def learn(t,C=1,limit=4,omit=(),clean=False):
    x=design(t);y=t.y.to_numpy();reg=t.region.to_numpy();groups=t['list'].to_numpy()
    # replicate reported pooling only for the published runs
    if not clean:x[:,1]=np.where(np.isnan(x[:,1]),X.slope5.median() if 'L07' not in set(t.case_id) else old.slope5.median(),x[:,1])
    regs=t.region.unique()
    cache={}
    def choose(held):
        tr=reg!=held
        def loss(fs):
            v=np.zeros(len(t));keep=np.zeros(len(t),bool)
            for r in regs:
                if r==held:continue
                a=tr&(reg!=r)
                if np.unique(y[a]).size<2:continue
                key=(frozenset((held,r)),tuple(sorted(fs)))
                if key not in cache:cache[key]=fit(x,y,a,fs,C)[0]
                b=tr&~a;v[b]=cache[key][b];keep|=b
            err=-np.log(expit(np.where(y,v,-v)).clip(1e-6,1-1e-6))
            return np.mean([err[keep&(y==g)].mean() for g in (0,1)])
        fs=[];best=np.log(2)
        for _ in range(limit):
            val,k=min((loss(fs+[k]),k) for k in range(8) if k not in fs and k not in omit)
            if val>=best:break
            fs.append(k);best=val
        return fs or [6]
    ranks=np.zeros((3,len(t)));left=ranks.copy();right=ranks.copy();used={}
    for r in regs:
        te=reg==r;tr=~te;neg=tr&~y;fs=choose(r)
        z,coef=fit(x,y,tr,fs,C);used[r]={names[k]:round(v,2) for k,v in zip(fs,coef)}
        zz=fit(x,y,tr,[6,7],C)[0]
        p=np.full(len(t),y[tr].mean())
        for g in np.unique(groups[tr]):p[groups==g]=y[tr&(groups==g)].mean()
        for j,u in enumerate((z,zz,p)):
            base=np.sort(u[neg])
            left[j,te]=np.searchsorted(base,u[te])/len(base)
            right[j,te]=np.searchsorted(base,u[te],'right')/len(base)
    if t is X and C==1 and limit==4 and not omit and not clean:
        e=get('events_2026');e['vol']=e.volume_m3;e['warm']=[1,1]
        fs=choose(None);z,coef=fit(np.vstack((x,design(e))),np.r_[y,False,False],np.arange(len(t)+2)<len(t),fs)
        A.check('full model coefficients '+fmt([names[i] for i in fs]),json.loads((root/F/'tables/final_model.json').read_text())['coef'],coef)
        A.check('2026 ranks in event order',e.rank_among_short_cases.values,np.searchsorted(np.sort(z[:-2][~y]),z[-2:])/sum(~y))
        A.check('2026 published flow calls',[0,1],((e.angle500<60)&(e.slope5>10)).astype(int).values)
    return (left+right)/2,used,left,right
def weights(t,B):
    rng=np.random.default_rng(1);reg=t.region.unique();ri=pd.Index(reg).get_indexer(t.region)
    W=np.zeros((B,len(t)),np.int16);R=np.empty((min(2000,B),len(t)),np.int16)
    parts=[]
    for mask in [t.y,~t.y]:
        j,k=np.unique(t.place[mask],return_inverse=True);parts.append((mask.values,k,len(j)))
    for i in range(B):
        for mask,k,n in parts:W[i,mask]=np.bincount(rng.integers(n,size=n),minlength=n)[k]
        if i<len(R):R[i]=np.bincount(rng.integers(len(reg),size=len(reg)),minlength=len(reg))[ri]
    return W,R[(R[:,t.y].sum(1)>0)&(R[:,~t.y].sum(1)>0)]
def catches(v,y,w,fa):
    # columns count draws at each tied rank, sorted highest first
    _,idx=np.unique(-v,return_inverse=True)
    def summed(b):
        out=np.zeros((len(w),idx.max()+1),np.int32)
        for i in np.flatnonzero(b):out[:,idx[i]]+=w[:,i]
        return out.cumsum(1,dtype=np.int32)
    n=summed(~y);k=summed(y);target=n[:,-1]*fa;j=(n>=target[:,None]).argmax(1);i=np.arange(len(w))
    below=np.where(j,k[i,j-1],0);before=np.where(j,n[i,j-1],0)
    return (below+(k[i,j]-below)*(target-before)/(n[i,j]-before))/k[:,-1]
def judge(t,ranks,title,ref=None,fa=.4,region=False,eq=False):
    y=t.y.to_numpy();w,b=weights(t,4000 if ref else 2000)
    allw=np.vstack([np.ones(len(t),np.int16),w,b])
    c=np.stack([catches(v,y,allw,fa) for v in ranks],1)
    diff=c[:,[0]]-c[:,1:]
    g=ci(diff[1:len(w)+1]);h=ci(diff[len(w)+1:]);call=ranks>=1-fa if eq else ranks>1-fa
    sen=call[:,y].mean(1);fpr=call[:,~y].mean(1);best=c[0,1:].argmax()
    u=h if region else g
    v='useful' if min(c[0,0],sen[0])>=.85 and fpr[0]<=fa and min(u[0])>0 else 'drop' if u[1,best]<.10 else 'undecided'
    if not gate(t)[-1]:v='undecided (gate fails)'
    A.choice(title,f'{sum(y)}/{sum(~y)} long/short, catch path/size/list {fmt(c[0])}, train catch/false {fmt([sen[0],fpr[0]])}, gain vs best {fmt([diff[0,best],*u[:,best]])}',('no, ' if v.startswith('undecided') else 'yes, ')+v)
    if ref:
        for i,(_,r) in enumerate(get('model_scores').query('run==@ref').iterrows()):
            auc=st.mannwhitneyu(ranks[i,y],ranks[i,~y]).statistic/sum(y)/sum(~y)
            A.check(ref+' '+r.what+' | equal catch, training catch/false, AUC, equal 95',list(r.iloc[2:]),[c[0,i],sen[i],fpr[i],auc,*ci(c[1:len(w)+1,i])])
        for i,(_,r) in enumerate(get('model_gains').query('run==@ref').iterrows()):
            A.check(ref+' gain vs '+r.against+' place95 region95',list(r.iloc[2:]),[diff[0,i],*g[:,i],*h[:,i]])
        A.check(ref+' verdict',get('verdicts').query('run==@ref').iloc[0].verdict,v.split()[0])
def detail(t,ranks,title):
    u=t.copy();u['call']=ranks[0]>.60
    for r,b in u.groupby('region'):
        A.choice(title+' '+r,'training threshold hit '+rate(b[b.y].call.sum(),sum(b.y))+' false '+rate(b[~b.y].call.sum(),sum(~b.y)))
    return u
for t,ref in zip(runs,get('verdicts').run):
    print(ref,flush=True)
    ranks,used,lo,hi=learn(t)
    A.check(ref+' fold choices and rounded weights (unequal regions)',0,sum(v!=json.loads((root/F/'tables/measures_chosen.json').read_text())[ref][r] for r,v in used.items()))
    judge(t,ranks,ref,ref)
    if t is X:
        main=ranks;ml=lo;mh=hi
        q=get('scores_unseen_region').set_index('case_id').loc[t.case_id].iloc[:,-3:].values
        A.check('unseen rank cells different',0,int((~np.isclose(q,ranks.T)).sum()))
        u=detail(t,ranks,ref);other=u[~u.survey&~u.y]
        A.check('outside survey false % with main fit',87,round(100*other.call.mean()))
        A.check('Himalaya and Alps outside false (main fit)',1,other[other.region.isin(['Himalaya','Alps'])].call.mean())
        u[['case_id','call']].assign(rank=ranks[0]).to_csv('flow_calls.tmp',index=False)
    if t is outside:
        v=detail(t,ranks,ref);A.check('outside false % if retrained without surveys',87,round(100*v[~v.y].call.mean()))
    A.save()
for fa in (.3,.35,.45,.5):judge(X,main,'false budget '+str(fa),fa=fa)
judge(X,main,'region intervals for marks',region=True)
judge(X,main,'include rank .60',eq=True)
for m,label in [(ml,'ties low in training'),(mh,'ties high in training')]:judge(X,m,label)
for title,t,k in [('river within 10 km',X[X.river_at_km<=10],{}),('wide',wide,{}),('omit width',X,dict(omit=[2])),('angle 1 km',X.assign(angle500=X.angle1000),{}),('2 features max',X,dict(limit=2)),('ridge C=.1',X,dict(C=.1)),('ridge C=10',X,dict(C=10)),('fold median',X,dict(clean=True)),('require 5 km reach',X[X.below_km>=5],{}),('combine North America',X.assign(region=X.region.replace({'W Canada-W USA':'Alaska-Yukon'})),{}),('combine Asian ranges',X.assign(region=X.region.replace({'SE Tibet-Hengduan':'Himalaya','Karakoram-Pamir-Tien Shan':'Himalaya'})),{}),('one per named place earliest',X.sort_values('date').drop_duplicates('place'),{}),('exclude short traces >=10',X[X.y|(X.checked_to_km<10)],{}),('size >=1M or .2 km2',X[(X.volume_m3>=1e6)|(X.area_m2>=2e5)],{}),('width only removed + no surveys',outside,dict(omit=[2]))]:
    print(title,flush=True)
    if gate(t)[-1]:judge(t,learn(t,**k)[0],title)
    else:A.choice(title,'long places regions short etc '+fmt(gate(t)),'no, undecided (gate fails)')
    A.save()
for name,t in [('older heights',X[X.dem_from_before.eq(True)]),('no disputed kind',X[X.kind_disputed.isna()]),('A/B grades',X[X.grade!='C']),('long strictly >10 km',X[~X.y|(X.flow_ran_km>10)]),('long >=15 km',X[~X.y|(X.flow_ran_km>=15)]),('measured volume',X[X.volume_m3.notna()])]+[('exclude '+k,X[X.case_id!=k]) for k in X[X.y].case_id]:
    if not gate(t)[-1]:A.choice(name,'long places regions short etc '+fmt(gate(t)),'no, undecided (gate fails)')
    else:judge(t,learn(t)[0],name)
A.save()
# Test grouping of spatially close repeats in place resampling, leaving all folds fixed.
from scipy.cluster.hierarchy import fclusterdata
for radius in [1,2,4]:
    lat,lon=np.radians(X[['lat','lon']].values).T
    points=6371*np.c_[np.cos(lat)*np.cos(lon),np.cos(lat)*np.sin(lon),np.sin(lat)]
    labels=fclusterdata(points,radius,criterion='distance',method='single')
    judge(X.assign(place=labels),main,f'group within {radius} km (single linkage), {len(set(labels))} clusters')
for label,q in [('keep only full 500m and 5km lengths',X[(X.entry_at_km>=.5)&(X.below_km>=5)]),('omit incomplete slope',X.dropna(subset=['slope5'])),('exclude one uncertain long L09 and reinstate L07',old[old.case_id!='L09']),('exclude frozen weak pair L07 and L09',X[X.case_id!='L09'])]:
    if gate(q)[-1]:judge(q,learn(q,clean=True)[0],label)
    else:A.choice(label,fmt(gate(q)),'no, undecided (gate fails)')
A.save()
