from collect_candidates import get,C,B
import urllib.parse,json
searches=[('蒙娜丽莎','Mona Lisa Leonardo da Vinci painting'),('星月夜','Van Gogh Starry Night Google Art Project'),('戴珍珠耳环的少女','Girl with a Pearl Earring Johannes Vermeer'),('维纳斯的诞生','Botticelli Birth of Venus'),('创造亚当','Michelangelo Creation of Adam'),('吻','Gustav Klimt The Kiss'),('呐喊','Edvard Munch The Scream'),('宫娥','Diego Velazquez Las Meninas'),('夜巡','Rembrandt The Nightwatch'),('雅典学院','Raphael School of Athens'),('孩子的沐浴','Mary Cassatt The Childs Bath'),('构成第七号','Kandinsky Composition VII')]
found={}
for title,q in searches:
 params={'action':'query','format':'json','origin':'*','generator':'search','gsrsearch':q+' filetype:bitmap','gsrnamespace':6,'gsrlimit':5,'prop':'imageinfo','iiprop':'url|extmetadata|size|mime','iiurlwidth':2400}
 try:
  data=get('https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(params),C/('commons-'+title+'.json'))
  rows=sorted(data.get('query',{}).get('pages',{}).values(),key=lambda x:x.get('index',0))
  found[title]=rows
  print(title,[(p['pageid'],p['title'],p.get('imageinfo',[{}])[0].get('extmetadata',{}).get('LicenseShortName',{}).get('value')) for p in rows],flush=True)
 except Exception as e:print('Icons error',title,e,flush=True)
 (B/'icons-candidates.json').write_text(json.dumps(found,ensure_ascii=False,indent=2),encoding='utf-8')

