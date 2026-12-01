"""Curated open-access art pack. Preserve downloaded images without resizing."""
import json,csv,re,time,subprocess,hashlib,html
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw,ImageFont
B=Path(__file__).resolve().parent; APP=B.parents[1]; OUT=APP.parent/'Pictures/世界名画';OUT.mkdir(parents=True,exist_ok=True)
def plain(s):return html.unescape(re.sub('<[^>]*>',' ',str(s or ''))).strip()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def tsv(name):return [line.split('\t') for line in (B/name).read_text(encoding='utf-8-sig').strip().splitlines() if line.strip()]
aliases={'Leonardo':'达·芬奇','Vincent van Gogh':'梵高','Johannes Vermeer':'维米尔','Botticelli':'波提切利','Michelangelo Buonarroti':'米开朗基罗','Gustav Klimt':'克里姆特','Edvard Munch':'蒙克','Velázquez':'委拉斯开兹','Velazquez':'委拉斯开兹','Rembrandt':'伦勃朗','Raphael':'拉斐尔','Mary Cassatt':'玛丽·卡萨特','Wassily Kandinsky':'康定斯基','William Merritt Chase':'威廉·梅里特·蔡斯','George Bellows':'乔治·贝洛斯','Thomas Eakins':'托马斯·伊金斯','Frederic Edwin Church':'弗雷德里克·丘奇','Claude Monet':'莫奈','Piet Mondrian':'蒙德里安','Frans Hals':'弗兰斯·哈尔斯','Berthe Morisot':'贝尔特·莫里索','Caravaggio':'卡拉瓦乔','Turner':'透纳','Georges de La Tour':'乔治·德·拉图尔','Ernst Ludwig Kirchner':'基希纳','Corot':'柯罗','Orazio Gentileschi':'奥拉齐奥·真蒂莱斯基','Paul Cezanne':'塞尚','Paul Cézanne':'塞尚','Peter Paul Rubens':'鲁本斯','Juan Gris':'胡安·格里斯','Aniko':'阿尼哥','Katsushika Ōi':'葛饰应为','Sesson':'雪村周继','Kim Si':'金禔','Kano Mitsunobu':'狩野光信','Sakai Hōitsu':'酒井抱一','Yi Ha-eung':'李昰应','Chen Ruyan':'陈汝言','Ni Zan':'倪瓒','Ma Yuan':'马远','Shen Zhou':'沈周','Shitao':'石涛','Dong Qichang':'董其昌','Tang Yin':'唐寅','Edouard Manet':'马奈','Edgar Degas':'德加','Auguste Renoir':'雷诺阿','Paul Gauguin':'高更','Georges Seurat':'修拉','Henri Rousseau':'亨利·卢梭','El Greco':'格列柯','Goya':'戈雅','Jacques Louis David':'雅克·路易·大卫','Jean Auguste Dominique Ingres':'安格尔','Albrecht Dürer':'丢勒','Hans Holbein':'小汉斯·霍尔拜因','Caspar David Friedrich':'弗里德里希','Thomas Cole':'托马斯·科尔','Winslow Homer':'温斯洛·霍默','John Singer Sargent':'萨金特','Rosa Bonheur':'罗莎·博纳尔','Vigée Le Brun':'维热·勒布伦','Clara Peeters':'克拉拉·彼得斯','Gustave Courbet':'库尔贝','Eugène Delacroix':'德拉克洛瓦','Katsushika Hokusai':'葛饰北斋'}
def cn_artist(name):
 hits=[v for k,v in aliases.items() if k.casefold() in name.casefold()]
 return '、'.join(dict.fromkeys(hits)) or name
tips={'人物动态':'观察重心、动作线与人物之间的疏密关系。','肖像与表情':'观察头部体块、眼鼻位置、明暗与神态。','风景与自然':'观察空间层次、冷暖关系与大色块。','建筑与街景':'观察透视、建筑轮廓与光线方向。','植物与花卉':'观察生长方向、花叶节奏和色彩对比。','动物':'观察骨架、重心、体块与动势。','静物与器物':'观察构图、形状组织、材质和色彩。','抽象与构成':'观察线条、色块、比例与视觉节奏。'}
items=[]
icon_specs=[('蒙娜丽莎','Leonardo da Vinci','文艺复兴','肖像与表情','1503–1519'),('星月夜','Vincent van Gogh','后印象派','风景与自然','1889'),('戴珍珠耳环的少女','Johannes Vermeer','荷兰黄金时代','肖像与表情','约1665'),('维纳斯的诞生','Sandro Botticelli','文艺复兴','人物动态','约1484–1486'),('创造亚当','Michelangelo Buonarroti','文艺复兴','人物动态','约1511'),('吻','Gustav Klimt','维也纳分离派','人物动态','1907–1908'),('呐喊','Edvard Munch','象征主义与表现主义','人物动态','1893'),('宫娥','Diego Velazquez','西班牙黄金时代','人物动态','1656'),('夜巡','Rembrandt van Rijn','荷兰黄金时代','人物动态','1642'),('雅典学院','Raphael','文艺复兴','人物动态','1509–1511'),('孩子的沐浴','Mary Cassatt','印象派','人物动态','1893'),('构成第七号','Wassily Kandinsky','表现性抽象','抽象与构成','1913')]
icons=read(B/'icons-candidates.json')
icon_choices={'星月夜':25498286,'呐喊':69541493,'维纳斯的诞生':22507491}
for title,artist,style,cat,date in icon_specs:
 record=next((r for r in icons[title] if r['pageid']==icon_choices.get(title)),icons[title][0]);i=record['imageinfo'][0];m=i['extmetadata'];lic=m['LicenseShortName']['value']
 assert lic=='Public domain'
 items.append({'id':'world-commons-'+str(record['pageid']),'title':title,'title_original':record['title'].removeprefix('File:'),'artist':artist,'artist_zh':cn_artist(artist),'style':style,'cat':cat,'date':date,'museum':'Wikimedia Commons · 开放馆藏图像','source':i['descriptionurl'],'download_url':i.get('thumburl') or i['url'],'alternate_url':i['url'],'license':lic,'license_url':m.get('LicenseUrl',{}).get('value','https://commons.wikimedia.org/wiki/Commons:Reuse_of_PD-Art_photographs'),'medium':'绘画','source_record':record['pageid']})
pool={}
for path in [B/'cma-highlights.json',*(B/'metadata').glob('cma-*.json')]:
 for x in read(path).get('data',[]):pool[str(x['id'])]=x
for ident,title,cat,style in tsv('cma-selection.tsv'):
 x=pool[ident];assert x['share_license_status']=='CC0' and x['type']=='Painting'
 artist='; '.join(('归于 ' if a.get('qualifier')=='attributed to' else (a['qualifier']+' ' if a.get('qualifier') else ''))+a['description'] for a in x.get('creators',[])) or '佚名 · '+' / '.join(x.get('culture',[]))
 items.append({'id':'world-cma-'+ident,'title':title,'title_original':x['title'],'artist':artist,'artist_zh':cn_artist(artist),'style':style,'cat':cat,'date':x['creation_date'],'museum':'克利夫兰艺术博物馆','source':x.get('url') or 'https://www.clevelandart.org/art/'+x['accession_number'],'download_url':x['images']['print']['url'],'license':'CC0','license_url':'https://www.clevelandart.org/open-access','medium':'绘画','source_record':x['id'],'culture':x.get('culture',[])})
for ident,title,cat,style in tsv('met-selection.tsv'):
 x=read(B/'metadata'/f'met-{ident}.json');assert x['isPublicDomain'] and x['primaryImage']
 items.append({'id':'world-met-'+ident,'title':title,'title_original':x['title'],'artist':x['artistDisplayName'],'artist_zh':cn_artist(x['artistDisplayName']),'style':style,'cat':cat,'date':x['objectDate'],'museum':'大都会艺术博物馆','source':x['objectURL'],'download_url':x['primaryImage'],'license':'CC0 / Public Domain','license_url':'https://www.metmuseum.org/hubs/open-access','medium':'素描与版画' if ident=='39799' else '绘画','source_record':x['objectID'],'culture':x.get('culture') or x.get('artistNationality')})
assert len(items)==100 and len({x['id'] for x in items})==100
(B/'selection.json').write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding='utf-8')
manifest=[]
for n,item in enumerate(items,1):
 name=re.sub(r'[<>:"/\\|?*\x00-\x1f]','_',item['title'])[:48]
 path=OUT/f'{n:03d}_{name}_{item["id"].replace("world-","")}.jpg'
 if not path.exists():
  temp=path.with_suffix('.part')
  success=False
  for attempt in range(4):
   time.sleep(1.2+attempt*2)
   r=subprocess.run(['curl.exe','--silent','--show-error','--location','--max-time','70','-w','%{http_code}','-o',str(temp),item['download_url']],capture_output=True,text=True)
   if r.stdout.strip()=='429':print('Rate limit; waiting 60s',flush=True);time.sleep(60);continue
   if r.returncode==0 and r.stdout.strip()=='200':
    try:
     with Image.open(temp) as im: im.verify()
     temp.replace(path);success=True;break
    except Exception as e:print('Invalid image',n,str(e),flush=True)
   else:print('Retry image',n,r.stdout,r.stderr[:120],flush=True)
  if not success:raise RuntimeError('Image download failed '+item['title'])
 with Image.open(path) as im:
  width,height=im.size;im.verify()
 assert max(width,height)>=1600 and min(width,height)>=500,(item['title'],width,height)
 item.update({'width':width,'height':height,'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'src':'../Pictures/世界名画/'+path.name,'collection':'world','credit':item['artist_zh']+' · '+item['date']+' · '+item['museum']+' · '+item['license'],'tags':[item['artist_zh'],item['artist'],item['title_original'],item['style'],'世界名画'],'practice_tip':tips[item['cat']]})
 manifest.append(item)
 (OUT/'图片清单.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
 print(f'{n}/100 {item["title"]} {width}x{height}',flush=True)
assert len({x['sha256'] for x in manifest})==100
with (OUT/'图片清单.csv').open('w',newline='',encoding='utf-8-sig') as f:
 keys=['title','title_original','artist_zh','artist','date','style','cat','museum','license','source','license_url','width','height','src','sha256'];w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows({k:x.get(k,'') for k in keys} for x in manifest)
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
for sheet in range(4):
 canvas=Image.new('RGB',(1500,1900),'#f7f7f2');draw=ImageDraw.Draw(canvas)
 for j,x in enumerate(manifest[sheet*25:(sheet+1)*25]):
  with Image.open(APP/x['src']) as im: thumb=ImageOps.contain(im.convert('RGB'),(280,325))
  left=(j%5)*300;top=(j//5)*380;canvas.paste(thumb,(left+(300-thumb.width)//2,top+(325-thumb.height)//2));draw.text((left+8,top+329),f'{sheet*25+j+1:03d} {x["title"][:15]}',fill='#25332d',font=font);draw.text((left+8,top+353),x['artist_zh'][:17],fill='#737b70',font=font)
 canvas.save(APP/f'世界名画-作品总览-{sheet+1}.jpg',quality=90)
print('COMPLETE: 100 unique, decoded, high-resolution open-access artworks',flush=True)
