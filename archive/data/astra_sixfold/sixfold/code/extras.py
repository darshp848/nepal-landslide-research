from search import *
from bs4 import BeautifulSoup
for k,t in [('pb','zip'),('hong','txt'),('yut','rar')]:
 a=BeautifulSoup((C/k).read_bytes(),'html.parser')
 get(k+'.'+t,'https://zenodo.org'+next(i['href'] for i in a.select('a[href]') if 'download=1' in i['href']))
for k,i in [('grad',21033260),('ach',7866962),('pl',11349445),('hft',23372251)]:get(k,'https://zenodo.org/records/'+str(i))
