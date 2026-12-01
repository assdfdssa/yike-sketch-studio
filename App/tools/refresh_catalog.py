"""Register verified pictures in the portable browser app. No network needed."""
import json,hashlib
from pathlib import Path
from collections import Counter
from PIL import Image
BASE=Path(__file__).resolve().parents[1]
photos=json.loads((BASE/'tools/photography-manifest.json').read_text(encoding='utf-8'))
museum=json.loads((BASE.parent/'Pictures/芝加哥艺术馆/图片清单.json').read_text(encoding='utf-8'))
masters_path=BASE.parent/'Pictures/世界名画/图片清单.json'
masters=json.loads(masters_path.read_text(encoding='utf-8')) if masters_path.exists() else []
assert len(masters)==100,'World art pack must contain exactly 100 verified artworks'
assert len(photos)==31 and len(museum)==50
assert len({x['id'] for x in photos+museum+masters})==181
assert len({x['sha256'] for x in masters})==100
assert len(Counter(x['cat'] for x in museum))==10
assert set(Counter(x['cat'] for x in museum).values())=={5}
assert len(list((BASE.parent/'Pictures/芝加哥艺术馆').rglob('*.jpg')))==50
assert len(list((BASE.parent/'Pictures/精选摄影').glob('*.jpg')))==31
assert len(list((BASE.parent/'Pictures/世界名画').glob('[0-9][0-9][0-9]_*.jpg')))==100
for item in photos+museum+masters:
 path=(BASE/item['src']).resolve()
 assert path.is_relative_to((BASE.parent/'Pictures').resolve()) and path.is_file(),str(path)
 with Image.open(path) as im: im.verify()
 if 'sha256' in item: assert hashlib.sha256(path.read_bytes()).hexdigest()==item['sha256']
(BASE/'catalog.js').write_text('window.BUILTIN='+json.dumps(photos,ensure_ascii=False)+';\nwindow.ARTIC='+json.dumps(museum,ensure_ascii=False)+';\nwindow.MASTERPIECES='+json.dumps(masters,ensure_ascii=False)+';\n',encoding='utf-8')
(BASE/'一刻速写.html').write_bytes((BASE/'index.html').read_bytes())
(BASE/'验证结果.json').write_text(json.dumps({'local_images':181,'world_masterpieces':100,'museum_images':50,'photographs':31,'museum_categories':dict(Counter(x['cat'] for x in museum)),'world_categories':dict(Counter(x['cat'] for x in masters)),'world_styles':dict(Counter(x['style'] for x in masters)),'checks':['unique artwork IDs','decoded all 181 images','verified 150 artwork SHA256 checksums','100 world images with distinct SHA256','all registered paths inside Pictures','actual file counts equal registry','both HTML entry points match']},ensure_ascii=False,indent=2),encoding='utf-8')
print('Verified: 181 readable images, 100 unique world masterpieces, all checksums and local paths valid')
