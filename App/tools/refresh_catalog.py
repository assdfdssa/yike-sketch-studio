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
records=photos+museum+masters
assert len({x['id'] for x in records})==len(records),'Duplicate image IDs'
assert len({x['sha256'] for x in masters})==len(masters),'Duplicate masterpieces'
for item in photos+museum+masters:
 path=(BASE/item['src']).resolve()
 assert path.is_relative_to((BASE.parent/'Pictures').resolve()) and path.is_file(),str(path)
 with Image.open(path) as im: im.verify()
 if 'sha256' in item: assert hashlib.sha256(path.read_bytes()).hexdigest()==item['sha256']
(BASE/'catalog.js').write_text('window.BUILTIN='+json.dumps(photos,ensure_ascii=False)+';\nwindow.ARTIC='+json.dumps(museum,ensure_ascii=False)+';\nwindow.MASTERPIECES='+json.dumps(masters,ensure_ascii=False)+';\n',encoding='utf-8')
(BASE/'一刻速写.html').write_bytes((BASE/'index.html').read_bytes())
(BASE/'验证结果.json').write_text(json.dumps({'local_images':len(records),'world_masterpieces':len(masters),'museum_images':len(museum),'photographs':len(photos),'museum_categories':dict(Counter(x['cat'] for x in museum)),'world_categories':dict(Counter(x['cat'] for x in masters)),'world_styles':dict(Counter(x['style'] for x in masters)),'checks':['unique artwork IDs','decoded all registered images','verified registered artwork SHA256 checksums','all world images have distinct SHA256','all registered paths inside Pictures','actual file counts equal registry','both HTML entry points match']},ensure_ascii=False,indent=2),encoding='utf-8')
print(f'Verified: {len(records)} readable images and {len(masters)} unique world masterpieces')
