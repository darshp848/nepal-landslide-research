"""look up the title behind every DOI in the case tables. usage: 12_dois.py tablesdir"""
import sys,re,json,time,csv,urllib.request,urllib.parse
T=sys.argv[1]; D=set()
for f in('cases_frozen.csv','left_out.csv'): D|=set(x.rstrip('.,;)') for x in re.findall(r'10\.\d{4,5}/[^\s;,]+',open(f'{T}/{f}').read().replace('"',' ')))
def get(u):
    return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'doi-title-check/1.0'}),timeout=40))
R=[]
for d in sorted(D):
    t=y=a=''
    try: m=get('https://api.crossref.org/works/'+urllib.parse.quote(d,safe='/'))['message']; t=(m.get('title') or [''])[0]; y=(m.get('issued',{}).get('date-parts') or [['']])[0][0]; a=(m.get('author') or [{}])[0].get('family','')
    except Exception as e:
        try: m=get('https://api.datacite.org/dois/'+urllib.parse.quote(d,safe='/'))['data']['attributes']; t=m['titles'][0]['title']; y=m['publicationYear']; a=(m['creators'] or [{}])[0].get('name','')
        except Exception as e2: t='NOT FOUND '+str(e)[:60]
    R.append((d,a,y,re.sub(r'\s+|<[^>]+>',' ',t))); print(*R[-1],sep=' | '); time.sleep(.25)
w=csv.writer(open(T+'/dois.csv','w')); w.writerow(['doi','first_author','year','title']); w.writerows(R)
