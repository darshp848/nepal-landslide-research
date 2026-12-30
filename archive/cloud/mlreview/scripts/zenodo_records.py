import json,urllib.request,sys,time,re
for i in sys.argv[1:]:
    try:
        r=json.load(urllib.request.urlopen(f"https://zenodo.org/api/records/{i}",timeout=40));m=r['metadata']
        sz=sum(f.get('size',0) for f in r.get('files',[]))/1e6
        d=re.sub('<[^>]+>',' ',m.get('description',''));d=re.sub(r'\s+',' ',d)
        print(f"{i} | {m['title'][:150]} | {m.get('license',{}).get('id')} | {m.get('access_right')} | {sz:.1f} MB, {len(r.get('files',[]))} files | {m.get('publication_date')} | {m.get('creators')[0]['name']}\n    {d[:450]}")
    except Exception as e: print(i,'ERR',e)
    time.sleep(1)
