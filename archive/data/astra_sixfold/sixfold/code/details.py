from search import *
for f in sorted(C.glob("dc*")):
 for doi,t,d in hits(f):
  if any(q.lower() in doi for q in sys.argv[1:]):print(doi,d['url'],d['rightsList'][:1],str(d['descriptions'])[:900])
