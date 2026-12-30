"""s6: joins the readings by eye (tables/eye_reads.csv: no, start, last; five signs each, 1 ice, 0 none, ? unreadable) with the outlines and the key"""
import sys; sys.path.insert(0,'./work/icefoot/code')
from icelib import *
PT=[(0,0),(0,300),(300,0),(0,-300),(-300,0)]
if __name__=='__main__':
    Y=pd.read_csv(FZ/'eye_key.csv').merge(pd.read_csv(TB/'eye_reads.csv',dtype=str).astype({'no':int}),on='no'); rows=[]
    for e in Y.itertuples():
        g=json.load(open(W/f'grid_{e.region}.json')); a,b,d=[outline(e.region,g,y,k) for y,k in ((e.y_start,'overall'),(e.y_last,'overall'),(e.y_last,'debris'))]
        for i,(u,v) in enumerate(PT):
            r=int(e.fr-round(v/R)); c=int(e.fc+round(u/R)); f=lambda s:np.nan if s[i]=='?' else float(s[i]); rows.append(dict(no=e.no,kind=e.kind,owner=e.owner,region=e.region,point=i+1,eye_start=f(e.start),eye_last=f(e.last),out_start=float(a[r,c]>0),out_last=float(b[r,c]>0),rubble=float(d[r,c]>0)))
    T=pd.DataFrame(rows); T.to_csv(TB/'eye_points.csv',index=False); k=T.dropna(subset=['eye_last']); ok=k.eye_last==k.out_last; g=ok.groupby(k.kind).mean(); J=dict(points=len(k),unreadable=int(T.eye_last.isna().sum()),agreement=float(ok.mean()),collapse=float(g['collapse']),like=float(g['like']),difference=float(g['collapse']-g['like']))
    J['pass']=bool(J['agreement']>=.8 and abs(J['difference'])<=.15); q=T.dropna(subset=['eye_start']); J['agreement_start']=float((q.eye_start==q.out_start).mean())
    for n,z in k.groupby('kind'): J[n+'_eye_ice_outline_none']=float(((z.eye_last==1)&(z.out_last==0)).mean()); J[n+'_eye_none_outline_ice']=float(((z.eye_last==0)&(z.out_last==1)).mean())
    z=T.dropna(subset=['eye_start','eye_last'])
    for n,x in z.groupby('kind'): J[n+'_points_lost_by_eye']=float(((x.eye_start==1)&(x.eye_last==0)).mean()); J[n+'_points_lost_in_outlines']=float(((x.out_start==1)&(x.out_last==0)).mean())
    json.dump(J,open(TB/'eye_result.json','w'),indent=1); print(json.dumps(J,indent=1))
