# Same as na_quiet.py, with one download change made after the start: EarthScope channels of one network-day come in one request (POST) instead of one request each.
# Days, stations, software and counting are those of na_quiet.py. Checked: identical results on days already done. Run from results/.
SRC=open('netalarm/scripts/na_quiet.py').read()
exec(SRC.split("\nif __name__")[0])
import requests
_rec=record; BAG={}
def record(s,a,b):
    k=(s['net'],s['sta'],s['loc'],s['cha']); return BAG[k] if s['dc']=='EARTHSCOPE' and k in BAG else _rec(s,a,b)
def bulk(st,a,b):
    BAG.clear(); E=[s for s in st if s['dc']=='EARTHSCOPE']
    if len(E)<2: return
    f=lambda t:str(U(t))[:23]; body='\n'.join(f"{s['net']} {s['sta']} {s['loc'] or '--'} {s['cha']} {f(a)} {f(b)}" for s in E)
    for i in range(3):
        try:
            with NF.SEM['EARTHSCOPE']: r=requests.post(DC['EARTHSCOPE']+'/fdsnws/dataselect/1/query',data=body,timeout=300,headers={'User-Agent':'netalarm research, polite'})
            if r.status_code in (200,204):
                S=obspy.read(io.BytesIO(r.content)) if len(r.content)>=512 else obspy.Stream()
                for s in E: BAG[(s['net'],s['sta'],s['loc'],s['cha'])]=S.select(network=s['net'],station=s['sta'],location=s['loc'],channel=s['cha'])
                return
        except Exception: pass
        time.sleep(3*2**i)
_day=one_day
def one_day(a):
    bulk(a[0]['stations'],float(a[1])-4500,float(a[1])+86400); return _day(a)
if __name__=='__main__': exec(SRC.split("if __name__=='__main__':\n",1)[1].replace('ctx.Pool(3,','ctx.Pool(4,') .join(['if 1:\n','']))
