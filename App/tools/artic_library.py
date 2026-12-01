"""Download a small public-domain drawing library from the AIC official API.
One request at a time, with a one-second delay, following museum guidelines.
"""
import urllib.request, urllib.parse, json, time, re, hashlib, csv, io, sys
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw

BASE = Path(__file__).resolve().parents[1]
PICTURES = BASE.parent / 'Pictures'
GROUPS = {
 '人物动态': ['dancer', 'dancing', 'standing figure', 'seated figure', 'bather'],
 '肖像与表情': ['portrait', 'self-portrait'],
 '手部': ['hand', 'hands'],
 '足部': ['foot', 'feet'],
 '动物': ['horse', 'cat', 'dog', 'lion', 'bird'],
 '静物与器物': ['still life', 'vase', 'bowl', 'pitcher'],
 '风景与自然': ['landscape', 'mountain', 'river', 'lake'],
 '建筑与街景': ['street', 'bridge', 'cathedral', 'temple', 'architecture'],
 '植物与花卉': ['flowers', 'flower', 'peony', 'chrysanthemum', 'iris'],
 '雕塑与形体': ['bust', 'torso', 'statue', 'statuette'],
}
FIELDS='id,title,artist_display,date_display,image_id,thumbnail,is_public_domain,artwork_type_title,classification_title'
def request(url):
    time.sleep(1.1)
    req=urllib.request.Request(url,headers={'User-Agent':'SketchStudio-PersonalPractice/2.0 (small public-domain reference library)'})
    with urllib.request.urlopen(req,timeout=50) as r: return r.read()

def candidates():
    pool={}
    for cat,keywords in GROUPS.items():
        query={'bool':{'filter':[{'term':{'is_public_domain':True}},{'exists':{'field':'image_id'}}], 'should':[{'match_phrase':{'title':k}} for k in keywords], 'minimum_should_match':1}}
        params={'query':query,'fields':FIELDS,'limit':60}
        data=json.loads(request('https://api.artic.edu/api/v1/artworks/search?'+urllib.parse.urlencode({'params':json.dumps(params,separators=(',',':'))})))
        pool[cat]=[dict(x,iiif_base=data.get('config',{}).get('iiif_url','https://www.artic.edu/iiif/2')) for x in data.get('data',[]) if x.get('image_id') and x.get('is_public_domain')]
        print(cat,len(pool[cat]),flush=True)
        for x in pool[cat][:15]: print(x['id'],x['title'], '|',x.get('artwork_type_title'),flush=True)
    (BASE/'tools/artic-candidates.json').write_text(json.dumps(pool,ensure_ascii=False,indent=2),encoding='utf-8')

def download():
    pool=json.loads((BASE/'tools/artic-candidates.json').read_text(encoding='utf-8'))
    choices=json.loads((BASE/'tools/artic-selection.json').read_text(encoding='utf-8'))
    manifest=[];seen=set()
    for cat,ids in choices.items():
        folder=PICTURES/'芝加哥艺术馆'/cat;folder.mkdir(parents=True,exist_ok=True)
        for number,ident in enumerate(ids,1):
            x=next(p for p in pool[cat] if p['id']==ident)
            if ident in seen: raise ValueError('Duplicate artwork ID')
            seen.add(ident)
            title=re.sub(r'[<>:"/\\|?*\x00-\x1f]','_',x['title']).strip(' .')[:75]
            path=folder/f'{number:02d}_{ident}_{title}.jpg'
            image_url=f"{x['iiif_base']}/{x['image_id']}/full/1686,/0/default.jpg"
            for attempt in range(3):
                try:
                    if not path.exists():
                        content=request(image_url)
                        with Image.open(io.BytesIO(content)) as im: im.verify()
                        path.write_bytes(content)
                    with Image.open(path) as im: width,height=im.size;im.verify()
                    break
                except Exception as e:
                    print('Retry',ident,attempt,str(e),flush=True)
                    if attempt==2: raise
                    time.sleep(3)
            item={'id':f'artic-{ident}','cat':cat,'title':x['title'],'src':'../Pictures/'+path.relative_to(PICTURES).as_posix(),'source':f'https://www.artic.edu/artworks/{ident}','credit':x.get('artist_display','')+' · '+x.get('date_display','')+' · AIC 公共领域 / CC0','collection':'artic','artist':x.get('artist_display',''),'date':x.get('date_display',''),'artwork_id':ident,'image_id':x['image_id'],'download_url':image_url,'width':width,'height':height,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
            manifest.append(item)
            (PICTURES/'芝加哥艺术馆/图片清单.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
            print(f'Downloaded {len(manifest)}/50 {cat} {ident} {width}x{height}',flush=True)
    assert len(manifest)==50 and all(sum(x['cat']==cat for x in manifest)==5 for cat in GROUPS)
    with (PICTURES/'芝加哥艺术馆/图片清单.csv').open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.DictWriter(f,fieldnames=['cat','artwork_id','title','artist','date','source','download_url','width','height','sha256']);writer.writeheader()
        for x in manifest:writer.writerow({k:x[k] for k in writer.fieldnames})
    contact(manifest)
    print('COMPLETE: 50 unique verified images, 5 per category',flush=True)

def contact(items):
    out=Image.new('RGB',(1200,10*220),'#f7f7f2');d=ImageDraw.Draw(out)
    for i,x in enumerate(items):
        im=ImageOps.contain(Image.open(PICTURES/x['src'].removeprefix('../Pictures/')).convert('RGB'),(225,182))
        xx=(i%5)*240;yy=(i//5)*220;out.paste(im,(xx+(225-im.width)//2,yy+(182-im.height)//2));d.text((xx+5,yy+185),f"{x['artwork_id']} {x['title'][:26]}",fill='black')
    out.save(BASE/'芝加哥艺术馆-50张总览.jpg',quality=90)

if __name__=='__main__':
    if sys.argv[1]=='search':candidates()
    elif sys.argv[1]=='download':download()
