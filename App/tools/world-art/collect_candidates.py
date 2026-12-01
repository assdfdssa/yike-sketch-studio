import json,subprocess,time,urllib.parse
from pathlib import Path
B=Path(__file__).resolve().parent;C=B/'metadata';C.mkdir(exist_ok=True)
def get(url,path):
 if path.exists():
  try:return json.loads(path.read_text(encoding='utf-8'))
  except:pass
 for attempt in range(3):
  time.sleep(1.1)
  r=subprocess.run(['curl.exe','--silent','--show-error','--location','--max-time','25','-w','%{http_code}','-o',str(path),url],capture_output=True,text=True)
  if r.stdout.strip()=='429':time.sleep(60);continue
  if r.returncode==0 and r.stdout.strip()=='200':return json.loads(path.read_text(encoding='utf-8'))
  print('Retry metadata',path.name,r.stdout,flush=True);time.sleep(3)
 raise RuntimeError('Metadata unavailable '+url)
if __name__=='__main__':
 queries=['Vermeer','Rembrandt','Vincent van Gogh','Claude Monet','Edouard Manet','Edgar Degas','Auguste Renoir','Paul Cezanne','Paul Gauguin','Georges Seurat','Henri Rousseau','Gustav Klimt','Henri Matisse','Wassily Kandinsky','Paul Klee','Piet Mondrian','El Greco','Diego Velazquez','Francisco Goya','Jacques Louis David','Ingres','Caravaggio','Botticelli','Raphael','Durer','Hans Holbein','Turner','John Constable','Caspar David Friedrich','Thomas Cole','Winslow Homer','John Singer Sargent','Mary Cassatt','Berthe Morisot','Rosa Bonheur','Vigee Le Brun','Rachel Ruysch','Clara Peeters','Frederic Edwin Church','Gustave Courbet','Delacroix','Hokusai','Hiroshige']
 records={}
 for q in queries:
  try:
   params={'isHighlight':'true','hasImages':'true','medium':'Paintings','artistOrCulture':'true','q':q,'limit':4,'offset':0}
   search=get('https://collectionapi.metmuseum.org/public/collection/v1.1/search?'+urllib.parse.urlencode(params),C/('search-'+q.replace(' ','_')+'.json'))
   ids=(search.get('objectIDs') or [])[:4]
   print('Search',q,search.get('total'),ids,flush=True)
   for ident in ids:
    x=get('https://collectionapi.metmuseum.org/public/collection/v1/objects/'+str(ident),C/f'met-{ident}.json')
    if x.get('isPublicDomain') and x.get('primaryImage'):
     records[str(ident)]=x
   (B/'met-candidates.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
  except Exception as e:print('Skip',q,str(e),flush=True)
 print('COMPLETE Met candidates:',len(records),flush=True)
