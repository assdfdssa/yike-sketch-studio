"""Local-only file browser bridge for Sketch Studio. Standard library only."""
import argparse,hashlib,hmac,json,mimetypes,os,secrets,subprocess,threading,time
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote,urlsplit,quote
from web_images import WebImages

WEB_IMAGES=WebImages()

APP=Path(__file__).resolve().parent
ROOT=APP.parent
PICTURES=ROOT/'Pictures'
RUNTIME=APP/'.runtime'
TOKEN=secrets.token_urlsafe(32)
LOCK=threading.RLock()
REGISTRY={}
EXTENSIONS={'.jpg','.jpeg','.png','.webp','.gif','.avif'}
CATEGORIES={'人物动态','肖像与表情','手部','足部','动物','静物与器物','风景与自然','建筑与街景','植物与花卉','雕塑与形体','抽象与构成'}
FOLDERS={'project':ROOT,'app':APP,'pictures':PICTURES,'photos':PICTURES/'精选摄影','world':PICTURES/'世界名画','artic':PICTURES/'芝加哥艺术馆','mine':PICTURES/'我的参考图'}

def contained(path,root):
    path=path.resolve()
    if not path.is_relative_to(root.resolve()):raise ValueError('路径不在软件目录内')
    return path

def read_catalog():
    source=(APP/'catalog.js').read_text(encoding='utf-8-sig')
    decoder=json.JSONDecoder();groups={}
    for name in ['BUILTIN','ARTIC','MASTERPIECES']:
        marker='window.'+name+'='
        start=source.find(marker)
        groups[name]=decoder.raw_decode(source[start+len(marker):].lstrip())[0] if start>=0 else []
    overrides_path=APP/'file-overrides.json'
    overrides=json.loads(overrides_path.read_text(encoding='utf-8')) if overrides_path.exists() else {}
    for items in groups.values():
        for item in items:
            if item['id'] in overrides:
                contained(APP/unquote(overrides[item['id']]),PICTURES)
                item['src']=overrides[item['id']]
    return groups

def library(persist=False):
    with LOCK:
        groups=read_catalog();known=set();missing=[];registry={};pending={};relinked=0
        index_path=APP/'file-index.json';overrides_path=APP/'file-overrides.json'
        index=json.loads(index_path.read_text(encoding='utf-8')) if index_path.exists() else {}
        overrides=json.loads(overrides_path.read_text(encoding='utf-8')) if overrides_path.exists() else {}
        for name,items in groups.items():
            existing=[]
            for item in items:
                path=contained(APP/unquote(item['src']),PICTURES)
                known.add(path)
                digest=item.get('sha256') or index.get(item['id'])
                if path.is_file():
                    existing.append(item);registry[item['id']]=path
                    if not digest:digest=hashlib.sha256(path.read_bytes()).hexdigest()
                    index[item['id']]=digest
                else:
                    pending[item['id']]=(name,item,path,digest)
            groups[name]=existing
        extra=[]
        for path in sorted(PICTURES.rglob('*')):
            if path.suffix.lower() not in EXTENSIONS or not path.is_file():continue
            try:resolved=contained(path,PICTURES)
            except ValueError:continue
            if resolved in known:continue
            relative=path.relative_to(PICTURES)
            if pending:
                digest=hashlib.sha256(path.read_bytes()).hexdigest()
                match=next((ident for ident,(_,_,_,expected) in pending.items() if expected==digest),None)
                if match:
                    group,item,old_path,_=pending.pop(match)
                    item['src']='../Pictures/'+quote(relative.as_posix(),safe='/')
                    overrides[match]=item['src'];groups[group].append(item);registry[match]=resolved;known.add(resolved);relinked+=1
                    continue
            collection={'精选摄影':'photos','芝加哥艺术馆':'artic','世界名画':'world'}.get(relative.parts[0],'personal')
            category=next((part for part in relative.parts[:-1] if part in CATEGORIES),'静物与器物')
            ident='user-'+hashlib.sha256(relative.as_posix().encode()).hexdigest()[:24]
            item={'id':ident,'title':path.stem,'src':'../Pictures/'+quote(relative.as_posix(),safe='/'),'cat':category,'collection':collection,'medium':'未分类','style':'未分类','artist_zh':'个人图片','credit':'个人新增图片 · 本地文件','tags':[path.name,*relative.parts[:-1]],'is_user_added':True}
            sidecar=path.with_suffix(path.suffix+'.source.json')
            if sidecar.is_file():
                try:
                    metadata=json.loads(sidecar.read_text(encoding='utf-8'))
                    for key in ('title','source','credit'):
                        if isinstance(metadata.get(key),str):item[key]=metadata[key][:4096]
                except (OSError,ValueError,AttributeError):pass
            extra.append(item);registry[ident]=resolved
        missing=[{'id':item['id'],'title':item['title'],'path':str(path)} for _,item,path,_ in pending.values()]
        REGISTRY.clear();REGISTRY.update(registry)
        labels_path=APP/'image-categories.json'
        labels=json.loads(labels_path.read_text(encoding='utf-8')) if labels_path.exists() else {}
        for item in [item for items in groups.values() for item in items]+extra:
            if labels.get(item['id']) in CATEGORIES:item['cat']=labels[item['id']]
        if persist:
            index_path.write_text(json.dumps(index,ensure_ascii=False,indent=2),encoding='utf-8')
            overrides_path.write_text(json.dumps(overrides,ensure_ascii=False,indent=2),encoding='utf-8')
            target=APP/'user-catalog.js';temp=target.with_suffix('.js.tmp')
            temp.write_text('window.USER_LIBRARY='+json.dumps(extra,ensure_ascii=False)+';\nwindow.FILE_OVERRIDES='+json.dumps(overrides,ensure_ascii=False)+';\nfor(const group of [window.BUILTIN,window.ARTIC,window.MASTERPIECES]){for(const item of group||[]){if(window.FILE_OVERRIDES[item.id])item.src=window.FILE_OVERRIDES[item.id]}}\n',encoding='utf-8');temp.replace(target)
        return {'collections':groups,'extra':extra,'missing':missing,'relinked':relinked,'total':len(registry),'token':TOKEN,'folders':[{'key':key,'path':str(path),'name':{'project':'软件总目录','app':'程序与代码','pictures':'全部图库','photos':'精选摄影','world':'世界名画','artic':'芝加哥艺术馆','mine':'我的参考图'}[key]} for key,path in FOLDERS.items()]}

def open_folder(key):
    if not isinstance(key,str) or key not in FOLDERS:raise ValueError('未知图库')
    path=contained(FOLDERS[key],ROOT)
    if not path.is_dir():raise FileNotFoundError('文件夹不存在，请恢复原文件夹后重试')
    os.startfile(str(path))
    return str(path)

def reveal_image(ident):
    if not isinstance(ident,str):raise ValueError('图片编号无效')
    with LOCK:path=REGISTRY.get(ident)
    if path is None:raise ValueError('请刷新图库后，再定位这张图片')
    path=contained(path,PICTURES)
    if not path.is_file():raise FileNotFoundError('图片已移动，请刷新图库')
    # The filename is a separate argument; never invoke a command shell.
    subprocess.Popen(['explorer.exe','/select,',str(path)])
    return str(path)

class Handler(BaseHTTPRequestHandler):
    server_version='SketchStudio/2.0'
    def log_message(self,*args):pass
    def allowed_host(self):return self.headers.get('Host')==f'127.0.0.1:{self.server.server_port}'
    def headers_base(self,status,kind,size):
        self.send_response(status);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(size));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Cross-Origin-Resource-Policy','same-origin');self.end_headers()
    def json(self,data,status=200):
        raw=json.dumps(data,ensure_ascii=False).encode();self.headers_base(status,'application/json; charset=utf-8',len(raw));self.wfile.write(raw)
    def do_GET(self):
        if not self.allowed_host():return self.json({'error':'访问地址不匹配'},403)
        route=unquote(urlsplit(self.path).path)
        if route=='/api/status':return self.json({'app':'sketch-studio','project_root':str(ROOT),'pid':os.getpid()})
        if route=='/api/library':
            try:return self.json(library())
            except Exception as e:return self.json({'error':str(e)},500)
        if route.startswith('/api/web-image/'):
            try:
                raw,kind,_=WEB_IMAGES.get(route.rsplit('/',1)[-1]);self.headers_base(200,kind,len(raw));self.wfile.write(raw);return
            except (ValueError,OSError) as e:return self.json({'error':str(e)},400)
        if route=='/favicon.ico':return self.headers_base(204,'image/x-icon',0)
        if route=='/':route='/App/index.html'
        try:
            path=contained(ROOT/route.lstrip('/'),ROOT)
            relative=path.relative_to(ROOT)
            if not relative.parts or relative.parts[0] not in ['App','Pictures']:raise ValueError()
            if relative.parts[0]=='App' and len(relative.parts)!=2:raise ValueError()
            if path.suffix.lower() not in EXTENSIONS|{'.js','.css','.html','.svg'}:raise ValueError()
            if not path.is_file():return self.json({'error':'文件不存在'},404)
            size=path.stat().st_size;kind=mimetypes.guess_type(str(path))[0] or 'application/octet-stream'
            self.headers_base(200,kind,size)
            with path.open('rb') as stream:
                while block:=stream.read(256*1024):self.wfile.write(block)
        except (ValueError,OSError):return self.json({'error':'文件不可访问'},404)
    def do_POST(self):
        origin=f'http://127.0.0.1:{self.server.server_port}'
        if not self.allowed_host() or self.headers.get('Origin')!=origin or not hmac.compare_digest(self.headers.get('X-Sketch-Token',''),TOKEN):return self.json({'error':'请从软件自己的页面操作'},403)
        if self.headers.get('Content-Type','').split(';')[0]!='application/json':return self.json({'error':'请求格式不正确'},415)
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=32768:raise ValueError('请求大小不正确')
            data=json.loads(self.rfile.read(size));route=urlsplit(self.path).path
            if not isinstance(data,dict):raise ValueError('请求格式不正确')
            if route in ('/api/web-scan','/api/web-save'):
                category=data.get('category')
                if not isinstance(category,str) or category not in CATEGORIES:raise ValueError('请选择有效的图片分类')
                if route=='/api/web-scan':return self.json(WEB_IMAGES.scan(data.get('urls'),category))
                return self.json(WEB_IMAGES.save(data.get('ids'),category,PICTURES))
            if route=='/api/open-folder':return self.json({'ok':True,'path':open_folder(data.get('key'))})
            if route=='/api/reveal':return self.json({'ok':True,'path':reveal_image(data.get('id'))})
            if route=='/api/refresh':return self.json(library(persist=True))
            if route=='/api/classify':
                ids=data.get('ids');category=data.get('category')
                if not isinstance(category,str) or category not in CATEGORIES:raise ValueError('请选择有效分类')
                if not isinstance(ids,list) or not 1<=len(ids)<=200 or any(not isinstance(x,str) or x not in REGISTRY for x in ids):raise ValueError('请选择已登记的本地图片，临时图片可在导入时分类')
                with LOCK:
                    target=APP/'image-categories.json'
                    labels=json.loads(target.read_text(encoding='utf-8')) if target.exists() else {}
                    labels.update({ident:category for ident in ids})
                    temp=target.with_suffix('.json.tmp');temp.write_text(json.dumps(labels,ensure_ascii=False,indent=2),encoding='utf-8');temp.replace(target)
                return self.json({'ok':True,'count':len(ids)})
            if route=='/api/stop':
                self.json({'ok':True});threading.Thread(target=self.server.shutdown,daemon=True).start();return
            return self.json({'error':'未知操作'},404)
        except (ValueError,TypeError,FileNotFoundError,OSError) as e:return self.json({'error':str(e)},400)
    def do_OPTIONS(self):self.json({'error':'不允许跨站访问'},403)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=0);args=parser.parse_args()
    RUNTIME.mkdir(exist_ok=True);library(persist=True)
    server=ThreadingHTTPServer(('127.0.0.1',args.port),Handler);server.daemon_threads=True
    info={'app':'sketch-studio','project_root':str(ROOT),'pid':os.getpid(),'url':f'http://127.0.0.1:{server.server_port}'}
    status=RUNTIME/'server.json';status.write_text(json.dumps(info,ensure_ascii=False),encoding='utf-8')
    print(info['url']+'/App/index.html',flush=True)
    try:server.serve_forever(poll_interval=.3)
    finally:
        server.server_close()
        try:
            if json.loads(status.read_text(encoding='utf-8')).get('pid')==os.getpid():status.unlink(missing_ok=True)
        except (OSError,ValueError):pass

if __name__=='__main__':main()
