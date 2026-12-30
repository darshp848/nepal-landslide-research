from web import *
def search(eng,qs):
 for k,q in qs.items():
  u={'dc':'https://api.datacite.org/dois?page[size]=100&query=','cr':'https://api.crossref.org/works?rows=12&query.bibliographic=','oa':'https://api.openalex.org/works?per_page=12&search='}[eng]
  get(eng+k,u+url.quote(q))
def hits(f):
 a=json.loads(f.read_bytes())
 for x in a.get('data',a.get('results',a.get('message',{}).get('items',[]))):
  d=x.get('attributes',x);t=d.get('title') or d.get('titles',[{}])[0].get('title','')
  yield d.get('DOI') or d.get('doi') or '',(t[0] if type(t)==list else t),d
if __name__=='__main__':
 for k in sys.argv[1:]:
  for f in sorted(C.glob(k)):
   try:
    for doi,t,d in hits(f): print(f.name,doi,t[:165])
   except: pass
