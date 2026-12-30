import re
for l in open('nv'):
 l=re.split('Drift|Målekom|[Oo]vervåkingssys',l)[0].strip()
 l=re.sub(r'Det har v[æo]r[et] (grønt farenivå (og )?|normale bevegelser og grønt farenivå )(normale (bevegelser|rørsler) )?(ved fjellpartiet )?(denne (uka|veka|uken))?\.?','',l)
 if re.search('ø[k]|auka|auke|hastig|aksel|fortare|avta|rask|mink|meir|over norm|større|redus|lågare|mindre enn|litt mer|steg|stabiliser|synk|høy|stor rørs|stor beveg|[Gg]ul|[Ff]orh',l,re.I) and 'steinbre' not in l and 'periodisk' not in l.lower():print(l[:157])
