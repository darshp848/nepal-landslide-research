import csv,sys,os,time,requests
C=sys.argv[1]
for k,a,b in csv.reader(open(C+'/jobs.csv')):
    f=f'{C}/{k}.ms'
    if os.path.exists(f): continue
    for i in range(4):
        try:
            r=requests.get('https://service.iris.edu/fdsnws/dataselect/1/query',params=dict(net='NK',sta='KKN',loc='*',cha='BHZ',starttime=a,endtime=b),timeout=300)
            if r.status_code==200: open(f+'.t','wb').write(r.content); os.replace(f+'.t',f); break
            if r.status_code in (204,404): open(f,'wb').close(); break
        except Exception as e: pass
        time.sleep(5*2**i)
print('DONE')
