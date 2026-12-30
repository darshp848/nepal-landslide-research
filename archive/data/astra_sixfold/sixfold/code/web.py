import requests,urllib.robotparser as rob,urllib.parse as url,os,hashlib,datetime as dt,json,time,sys,pathlib as pl,threading
C=pl.Path('cache')
def get(k,u,red=0):
 p=C/k
 if p.exists():return p.read_bytes()
 o=url.urlsplit(u); h=o.netloc
 if (C/('STOP'+h)).exists():return b''
 def log(v,code,data):
  s=[dt.datetime.now(dt.timezone.utc).isoformat(),k,v,code,len(data),hashlib.sha256(data).hexdigest()]
  with open(C/'repeat_access.jsonl','a') as f:print(json.dumps(s),file=f)
  print(k,h,code,len(data),flush=True)
 def req(v):
  try:
   r=requests.get(v,headers={'User-Agent':'SixfoldResearch/1.0'},timeout=35,allow_redirects=False)
   log(v,r.status_code,r.content)
   if r.status_code in (401,403,429,451) or any(i in r.content[:2000].lower() for i in [b'captcha',b'just a moment...',b'access denied']): (C/('STOP'+h)).touch();return
   return r
  except Exception as e:log(v,str(e)[:150],b'')
 rp=C/('robots'+h)
 if not rp.exists():
  r=req('https://'+h+'/robots.txt')
  if r is None or r.status_code not in [200,404,410]:return b''
  rp.write_bytes(r.content if r.ok else b'')
 a=rob.RobotFileParser();a.parse(rp.read_text(errors='ignore').splitlines())
 if not a.can_fetch('SixfoldResearch',u):log(u,'robots',b'');return b''
 time.sleep(max(1,a.crawl_delay('SixfoldResearch') or 0))
 r=req(u)
 if r is None:return b''
 if r.is_redirect and red<5:return get(k,url.urljoin(u,r.headers['Location']),red+1)
 if r.status_code==200:p.write_bytes(r.content);return r.content
 return b''
if __name__=='__main__':
 for s in sys.argv[1:]:
  k,u=s.split('=',1);get(k,u)
