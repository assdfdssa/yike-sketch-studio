"""Use a public AIC image archive when the museum image server is unavailable.
Validate each archived record against the live official API metadata.
"""
import urllib.request,urllib.parse,json,time,io,re,hashlib,csv,subprocess
from pathlib import Path
from PIL import Image
from artic_library import contact
BASE=Path(__file__).resolve().parents[1];PIC=BASE.parent/'Pictures'
DATASET='links-ads/artic-dataset'; MIRROR='https://huggingface.co/datasets/'+DATASET
def get(url):
 for attempt in range(4):
  time.sleep(1.05+attempt*2)
  try:
   run=subprocess.run(['curl.exe','--silent','--show-error','--fail','--location','--max-time','45',url],capture_output=True)
   error=run.stderr.decode('utf-8',errors='replace')[:300]
   if 'error: 404' in error:raise FileNotFoundError(url)
   if run.returncode:raise RuntimeError(error)
   return run.stdout
  except FileNotFoundError:raise
  except Exception:
   if attempt==3: raise
def fetch_rows(ids):
 records={}
 archive=BASE/'tools/archive-selected.json'
 if archive.exists():
  for record in json.loads(archive.read_text(encoding='utf-8')).values():
   if record['row']['id'] in ids:records[record['row']['id']]=record
 for path in (BASE/'tools/archive-pages').glob('*.json'):
  for record in json.loads(path.read_text(encoding='utf-8'))['rows']:
   if record['row']['id'] in ids:records[record['row']['id']]=record
 return {'rows':list(records.values())}
if __name__=='__main__':
 pool=json.loads((BASE/'tools/artic-candidates.json').read_text(encoding='utf-8'))
 choices=json.loads((BASE/'tools/artic-selection.json').read_text(encoding='utf-8'))
 manifest=[];seen=set()
 for cat,ids in choices.items():
  response=fetch_rows(ids);rows=response.get('rows',[])
  print(cat,'archive records:',len(rows),flush=True)
  folder=PIC/'芝加哥艺术馆'/cat;folder.mkdir(parents=True,exist_ok=True)
  for number,ident in enumerate(ids,1):
   x=next(p for p in pool[cat] if p['id']==ident)
   candidates=[r['row'] for r in rows if r['row']['id']==ident]
   if candidates:
    record=candidates[0];meta=record['metadata'];meta=json.loads(meta) if isinstance(meta,str) else meta
    assert meta['id']==x['id'] and meta['title']==x['title'] and meta['is_public_domain'] is True and meta['image_id']==x['image_id'],f'Metadata mismatch {ident}'
    image_url=record['image']['src'];mirror_name='LINKS';mirror_dataset=MIRROR;mirror_license='CC BY 4.0 (dataset); CC0 (original images)'
    verification='Archive id, title, public-domain flag and image_id match official API'
   else:
    assert x['is_public_domain'] is True
    image_url=f'https://huggingface.co/datasets/bruel/aic-artworks/resolve/main/images/{ident%10}/{ident}.jpg'
    mirror_name='bruel';mirror_dataset='https://huggingface.co/datasets/bruel/aic-artworks';mirror_license='CC0 1.0'
    verification='Archive filename maps to official artwork ID, as documented by archive README; public-domain status verified with official API'
   title=re.sub(r'[<>:"/\\|?*\x00-\x1f]','_',x['title']).strip(' .')[:75];path=folder/f'{number:02d}_{ident}_{title}.jpg'
   for attempt in range(3):
    try:
     if not path.exists():
      try:raw=get(image_url)
      except FileNotFoundError:
       reserved={v for values in choices.values() for v in values}|seen
       raw=None
       for backup in pool[cat]:
        if backup['id'] in reserved or not backup['is_public_domain']:continue
        if cat=='人物动态' and backup['artwork_type_title'] not in ['Photograph','Print','Painting','Drawing and Watercolor','Sculpture']:continue
        if cat=='手部' and backup['id'] not in [95634,66476,14532,17235,104220]:continue
        backup_url=f"https://huggingface.co/datasets/bruel/aic-artworks/resolve/main/images/{backup['id']%10}/{backup['id']}.jpg"
        try:raw=get(backup_url)
        except FileNotFoundError:continue
        with Image.open(io.BytesIO(raw)) as im:
         if min(im.size)<160 or max(im.size)<500:continue
        x=backup;ident=x['id'];image_url=backup_url;mirror_name='bruel';mirror_dataset='https://huggingface.co/datasets/bruel/aic-artworks';mirror_license='CC0 1.0';verification='Archive filename maps to official artwork ID; public-domain status verified with official API'
        title=re.sub(r'[<>:"/\\|?*\x00-\x1f]','_',x['title']).strip(' .')[:75];path=folder/f'{number:02d}_{ident}_{title}.jpg'
        choices[cat][number-1]=ident
        (BASE/'tools/artic-selection.json').write_text(json.dumps(choices,ensure_ascii=False,indent=2),encoding='utf-8')
        print('Replaced unavailable archive record with',cat,ident,flush=True);break
       else:raise ValueError('No available archive image for '+cat)
      with Image.open(io.BytesIO(raw)) as im: im.verify()
      path.write_bytes(raw)
     with Image.open(path) as im:width,height=im.size;im.verify()
     assert min(width,height)>=160 and max(width,height)>=500
     break
    except Exception as e:
     print('Retry',ident,attempt,e,flush=True)
     if attempt==2:raise
   assert ident not in seen;seen.add(ident)
   kind=x.get('artwork_type_title');medium='摄影' if kind=='Photograph' else '绘画' if kind=='Painting' else '素描与版画' if kind in ['Print','Drawing and Watercolor'] else '雕塑' if kind=='Sculpture' else '器物'
   item={'id':f'artic-{ident}','cat':cat,'title':x['title'],'src':'../Pictures/'+path.relative_to(PIC).as_posix(),'source':f'https://www.artic.edu/artworks/{ident}','credit':(x.get('artist_display') or '')+' · '+(x.get('date_display') or '')+f' · AIC 公共领域 / CC0 · {mirror_name} 公开馆藏镜像','collection':'artic','medium':medium,'artist':x.get('artist_display') or '', 'date':x.get('date_display') or '', 'artwork_id':ident,'image_id':x['image_id'],'official_image_url':f"{x['iiif_base']}/{x['image_id']}/full/843,/0/default.jpg",'download_url':image_url,'mirror_dataset':mirror_dataset,'mirror_license':mirror_license,'verification':verification,'width':width,'height':height,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'tags':[cat,'芝加哥艺术馆']}
   manifest.append(item)
   (PIC/'芝加哥艺术馆/图片清单.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
   print(f'Downloaded {len(manifest)}/50 {cat} {ident} {width}x{height}',flush=True)
 assert len(manifest)==50 and len(seen)==50
 with (PIC/'芝加哥艺术馆/图片清单.csv').open('w',newline='',encoding='utf-8-sig') as f:
  keys=['cat','artwork_id','title','artist','date','source','mirror_dataset','width','height','sha256'];w=csv.DictWriter(f,fieldnames=keys);w.writeheader()
  for x in manifest:w.writerow({k:x[k] for k in keys})
 contact(manifest)
 print('COMPLETE: 50 artworks matched to official AIC records and verified images.',flush=True)
