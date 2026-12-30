import glob,re,os,collections
names='Gámanjunni|Jettan|Indre Nordnes|Mannen|Åknes|Hegguraksla|Joasetbergi|Tussafoten|Stiksmoen|Skutshorn|Periodisk overvåkede objekt'
c=collections.defaultdict(list)
for f in sorted(glob.glob('work/w2[456]??.txt')):
 t=open(f).read().replace('\f','\n')
 p=re.split('(?m)^('+names+') *\n',t)
 if len(p)!=23:print(f,len(p),p[1::2])
 for n,r in zip(p[1::2],p[2::2]):
  s=' '.join(re.split('Måledata| Målinger|Drift[ae] |Målingar ',r)[0].split())
  if re.search(r'aksel|fortare|avta|rask|[øa]k|hastig|avvik|mink|meir|au[k]|over norm|større|redus|lågare|tilbake|mindre enn|litt mer|steg|fortsatt|stabiliser|synk|høy|stor rørs|stor beveg|[Gg]ul|[Ff]orh',s,re.I):c[n,s].append(f[6:10])
for (n,s),w in sorted(c.items(),key=lambda x:(x[0][0],x[1][0])):print(n,','.join(w),s[:440])
