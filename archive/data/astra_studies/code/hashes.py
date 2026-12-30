from common import *
import hashlib
a=Audit('')
for s in O,H,L,F:
    a.s=s;d=root/s;phase=''
    for i,line in enumerate((d/'frozen.txt').read_text().splitlines(),1):
        m=re.match('([a-f0-9]{64}) +([^ ]+)',line)
        if not m:
            if re.search('UTC|^Stage|^NOT frozen|hashes of the results',line):phase=line[:75]
            continue
        h,p=m.groups()
        q={'packet_new/cases_all.json':'frozen/cases_all.json','order.txt':'frozen/order.txt','dispositions.csv':'tables/dispositions.csv','out/aspect.csv':'tables/survey_slope_directions.csv'}.get(p,p.replace('out/','tables/'))
        item=f'SHA256 frozen.txt L{i} {phase} | {p}'+(' -> '+q if p!=q else '')
        if (d/q).is_file():a.check(item,h,hashlib.sha256((d/q).read_bytes()).hexdigest())
        else:a.unknown(item,h,'original bytes absent'+(' (CSV export only)' if p.startswith('frozen/') and p.endswith('parquet') else ''))
a.save('hashes')
for r in a.r:
    if r[-1]!='matches':print(r[0],r[1],r[-1])
print(pd.crosstab([r[0] for r in a.r],[r[-1] for r in a.r]))
