"""Apply the frozen rules to the river list in ordinary time.
usage: python 04_count.py MADIS_DIR rivers.csv storms.csv weather.csv OUT_DIR"""
import sys,os,glob,importlib.util,pickle,numpy as np,pandas as pd
HERE=os.path.dirname(os.path.abspath(__file__))
sp=importlib.util.spec_from_file_location('rules',HERE+'/03_rules.py'); R=importlib.util.module_from_spec(sp); sp.loader.exec_module(R); SET=R.SET
E0=pd.Timestamp('2023-10-01'); M0=E0.value/6e10; NH=157*168
def hours(MD):
    h=[pd.to_datetime(os.path.basename(f)[:11],format='%Y%m%d_%H') for f in glob.glob(MD+'/*.npz')]
    return sorted(h)
def runs_of(h):
    m=np.array([x.value/6e10 for x in h]); cut=np.flatnonzero(np.diff(m)>60.5)
    a=m[np.r_[0,cut+1]]; b=m[np.r_[cut,len(m)-1]]+60
    return [(x,y) for x,y in zip(a,b) if y-x>=48*60]
def load(MD,h,targets,near=None):
    """arrivals of target gauges, and for all gauges in `near` a bitmask of quarter hours with an arrival"""
    T=np.array(sorted(targets)).astype('S11'); rows=[]; ix={}; loc={}
    pres=np.zeros((len(near) if near else 0,NH+3),np.uint8); N=np.array(near).astype('S11') if near else None
    for t in h:
        z=np.load(f'{MD}/{t:%Y%m%d_%H}.npz'); st=z['stage']; ok=np.isfinite(st)&np.isfinite(z['rec']); i=z['id'][ok]; rec=z['rec'][ok]/60; obs=z['obs'][ok]/60; st=st[ok]
        k=np.searchsorted(T,i); k[k==len(T)]=0; m=T[k]==i
        rows.append(np.c_[k[m],rec[m],obs[m],st[m]])
        if near:
            k=np.searchsorted(N,i); k[k==len(N)]=0; m=N[k]==i; q=np.floor((rec[m]-M0)/15).astype(int); g=(q>=0)&(q<(NH+3)*4)
            np.bitwise_or.at(pres,(k[m][g],q[g]//4),(1<<(q[g]%4)).astype(np.uint8))
    a=np.vstack(rows); out={}
    o=np.argsort(a[:,0],kind='stable'); a=a[o]; c=np.searchsorted(a[:,0],np.arange(len(T)+1))
    for j,g in enumerate(T): out[g.decode()]=R.arrivals(a[c[j]:c[j+1],1],a[c[j]:c[j+1],2],a[c[j]:c[j+1],3])
    return out,pres
def heard(pres,rowsel,t,back):
    q1=int(np.floor((t-M0)/15)); q0=int(np.floor((t-back-M0)/15))+1; r=np.zeros(len(rowsel),bool)
    for q in range(max(q0,0),q1+1): r|=(pres[rowsel,q//4]>>(q%4)&1).astype(bool)
    return r
def main(MD,riv,storms,weather,OUT):
    riv=pd.read_csv(riv); st=pd.read_csv(storms); h=[x for x in hours(MD) if x>=E0]; runs=runs_of(h)
    win=[(pd.Timestamp(a).value/6e10,pd.Timestamp(b).value/6e10) for a,b in zip(st.first_day,st.day_after_last)]
    instorm=lambda t:any(a<=t<b for a,b in win)
    # gauge places, from a sample of files
    loc={}
    for t in h[::97]:
        z=np.load(f'{MD}/{t:%Y%m%d_%H}.npz'); k=np.isfinite(z['stage'])
        for i,la,lo in zip(z['id'][k],z['lat'][k],z['lon'][k]): loc.setdefault(i.decode(),(la,lo))
    ids=np.array(sorted(loc)); P=np.array([loc[i] for i in ids]); hv=lambda a,b,c,d:12742*np.arcsin(np.sqrt(np.sin(np.radians(c-a)/2)**2+np.cos(np.radians(a))*np.cos(np.radians(c))*np.sin(np.radians(d-b)/2)**2))
    nb={r.river_id:[i for i in ids[hv(r.up_lat,r.up_lon,P[:,0],P[:,1])<=SET['radius_km']] if i not in(r.up,r.dn)] for r in riv.itertuples()}
    near=sorted(set(sum(nb.values(),[]))); pos={g:i for i,g in enumerate(near)}
    A,pres=load(MD,h,set(riv.up)|set(riv.dn),near); print('files',len(h),'runs',len(runs),'neighbour gauges',len(near),flush=True)
    W=None
    if os.path.exists(weather): W=pd.read_csv(weather,parse_dates=['day']).set_index(['river_id','day'])
    rings=[];expo=[];sil=[]
    # storm windows are cut out of the runs for exposure; a ring inside one is dropped
    def cut(runs):
        o=[]
        for a,b in runs:
            seg=[(a,b)]
            for x,y in win: seg=[s for (p,q) in seg for s in ((p,min(q,x)),(max(p,y),q)) if s[1]-s[0]>60] if y>a and x<b else seg
            o+=seg
        return o
    for r in riv.itertuples():
        idx=np.array([pos[g] for g in nb[r.river_id]],int); a={g:A[g] for g in(r.up,r.dn)}
        sl={g:R.silences(*a[g],runs) for g in a}
        full=R.exposure([a[r.up][0],a[r.dn][0]],runs); inside=0.
        for x,y in win:
            for p,q in runs:
                lo,hi=max(p,x),min(q,y)
                if hi>lo: inside+=R.exposure([v[0][(v[0]>=lo)&(v[0]<hi)] for v in a.values()],[(lo,hi)])
        net=max(full-inside,0)/1440/365.25
        # exposure by season
        ex=dict(river_id=r.river_id,river_years=net,up_reports=len(a[r.up][0]),dn_reports=len(a[r.dn][0]),neighbours=len(idx))
        for s_,ms in dict(DJF=(12,1,2),MAM=(3,4,5),JJA=(6,7,8),SON=(9,10,11)).items():
            rs=[]
            for p,q in cut(runs):
                e=pd.date_range(pd.Timestamp(int(p*6e10)).floor('D'),pd.Timestamp(int(q*6e10)),freq='MS').tolist(); b_=[p]+[x.value/6e10 for x in e if p<x.value/6e10<q]+[q]
                rs+=[(u,v) for u,v in zip(b_[:-1],b_[1:]) if pd.Timestamp(int(u*6e10)).month in ms]
            ex['ry_'+s_]=sum(R.exposure([v[0] for v in a.values()],[z]) for z in rs)/1440/365.25
        for g,k in((r.up,'up'),(r.dn,'dn')): ex['I_'+k]=float(np.nanmedian(R.interval(a[g][0]))) if len(a[g][0])>30 else np.nan
        expo.append(ex)
        def describe(t,rule,parts,onset):
            hi=[]
            for g,s in parts:
                rr=[x for x in runs if x[0]<=s['rec']<x[1]][0]; hi.append(R.rise72(a[g][1],a[g][2],s['i'],rr[0])>=SET['flood_rise'])
            before=heard(pres,idx,t-SET['others_window'],24*60-SET['others_window']); now=heard(pres,idx,t,SET['others_window'])
            share=float((before&~now).sum()/max(before.sum(),1)); e=[(s['end'] if s['end']==s['end'] else s['run_end'])-s['rec'] for g,s in parts]
            ts=pd.Timestamp(int(onset*6e10)); loc_h=(ts+pd.Timedelta(hours=r.up_lon/15)); cause='unknown'; wet=cold=None
            if W is not None:
                d=[ts.normalize(),ts.normalize()-pd.Timedelta(days=1)]; w=[W.loc[(r.river_id,x)] for x in d if (r.river_id,x) in W.index]
                if w: wet=any(x.rain_mm>=SET['rain_mm'] or x.gust_kmh>=SET['gust_kmh'] for x in w); cold=w[0].tmean_c<SET['frost_c']
            if share>=SET['net_share']: cause='network'
            elif wet: cause='storm'
            elif cold: cause='frost'
            elif loc_h.weekday()<5 and 8<=loc_h.hour<16 and min(e)<1440: cause='maintenance possible'
            rings.append(dict(river_id=r.river_id,rule=rule,alarm_utc=pd.Timestamp(int(t*6e10)),last_arrival_utc=ts,cause=cause,neighbours_silent_share=round(share,3),others_reporting=int(now.sum()),high_water=bool(all(hi)) if rule!='a' else bool(any(hi)),shortest_silence_min=round(min(e)),in_storm_window=instorm(t),gauges='+'.join(g for g,_ in parts)))
            return now.sum()
        for g in(r.up,r.dn): sil+=[dict(river_id=r.river_id,gauge=g,I=s['I'],rec=s['rec'],length=(s['end']-s['rec']),open=np.isnan(s['end'])) for s in sl[g]]
        al=[dict(s,g=g) for g in sl for s in sl[g]]
        for m in R.merge(al): describe(m['alarm'],'a',[(s['g'],s) for s in m['parts'][:1]],m['parts'][0]['rec'])
        for p in R.pair_rings(sl[r.up],sl[r.dn],r.river_km):
            n=describe(p['alarm'],'b',[(r.up,p['u']),(r.dn,p['d'])],p['u']['rec'])
            if n>=SET['others_min']:
                rings.append(dict(rings[-1],rule='c'))
                if R.rising(*a[r.up],p['u']['i']): rings.append(dict(rings[-1],rule='d'))
    os.makedirs(OUT,exist_ok=True); X=pd.DataFrame(rings); X.to_csv(OUT+'/rings.csv',index=False); pd.DataFrame(expo).to_csv(OUT+'/exposure.csv',index=False); pd.DataFrame(sil).to_csv(OUT+'/silences.csv',index=False)
    pickle.dump({k:v for k,v in A.items()},open(OUT+'/arrivals.pkl','wb')); print('written')
if __name__=='__main__': main(*sys.argv[1:6])
