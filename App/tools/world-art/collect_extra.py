from collect_candidates import get,C,B
import urllib.parse,json
# This script is separate to permit independent collection research.
for q in ['Ni Zan','Ma Yuan','Shen Zhou','Bada Shanren','Shitao','Zhao Mengfu','Dong Qichang','Xu Wei','Tang Yin','Mughal','Persian']:
 params={'q':q,'cc0':1,'has_image':1,'type':'Painting','limit':8}
 data=get('https://openaccess-api.clevelandart.org/api/artworks/?'+urllib.parse.urlencode(params),C/('cma-'+q.replace(' ','_')+'.json'))
 print(q,[(x['id'],x['title']) for x in data.get('data',[])],flush=True)
