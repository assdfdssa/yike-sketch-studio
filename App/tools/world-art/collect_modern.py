from collect_candidates import get,C,B
import urllib.parse,json
for q in ['Kandinsky','Mondrian','Paul Klee','Juan Gris','Henri Rousseau','Mary Cassatt','Berthe Morisot']:
 params={'q':q,'cc0':1,'has_image':1,'type':'Painting','limit':6}
 data=get('https://openaccess-api.clevelandart.org/api/artworks/?'+urllib.parse.urlencode(params),C/('cma-modern-'+q.replace(' ','_')+'.json'))
 print(q,[(x['id'],x['title']) for x in data.get('data',[])],flush=True)
for q in ['Katsushika Hokusai','Utagawa Hiroshige']:
 params={'q':q,'hasImages':'true','artistOrCulture':'true','medium':'Prints','isHighlight':'true','offset':0,'limit':5}
 data=get('https://collectionapi.metmuseum.org/public/collection/v1.1/search?'+urllib.parse.urlencode(params),C/('met-prints-'+q.replace(' ','_')+'.json'))
 for ident in data.get('objectIDs') or []:
  x=get('https://collectionapi.metmuseum.org/public/collection/v1/objects/'+str(ident),C/f'met-{ident}.json')
  print(q,ident,x.get('title'),x.get('isPublicDomain'),bool(x.get('primaryImage')),flush=True)
