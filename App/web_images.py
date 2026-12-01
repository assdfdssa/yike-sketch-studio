"""Bounded, public-web image extraction. No browser cookies or script execution."""
import hashlib, http.client, ipaddress, json, re, socket, ssl, threading, time
from collections import OrderedDict
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, urlunsplit, quote

MAX_IMAGE = 16 * 1024 * 1024

def public_url(value):
    if not isinstance(value, str) or len(value) > 4096:
        raise ValueError('请输入有效的网页或图片地址')
    u = urlsplit(value.strip())
    if u.scheme not in ('http', 'https') or not u.hostname or u.username or u.password:
        raise ValueError('仅支持公开的 HTTP / HTTPS 地址')
    if u.port not in (None, 80, 443):
        raise ValueError('仅支持网站的标准端口')
    host = u.hostname.encode('idna').decode('ascii')
    try: literal=ipaddress.ip_address(host)
    except ValueError: literal=None
    if literal is not None and not literal.is_global:
        raise ValueError('请使用公网网站地址，不能抓取本机或局域网')
    try:
        addresses = socket.getaddrinfo(host, u.port or (443 if u.scheme == 'https' else 80), type=socket.SOCK_STREAM)
    except OSError as e:
        raise ValueError('无法解析这个网站，请检查地址和网络') from e
    # Desktop TUN clients use 198.18/15 as domain-specific DNS aliases. These
    # aliases are pinned just like public DNS answers; literal local IPs stay blocked.
    def permitted(address):
        ip=ipaddress.ip_address(address)
        return ip.is_global or (literal is None and ip.version==4 and ip in ipaddress.ip_network('198.18.0.0/15'))
    if not addresses or any(not permitted(x[4][0]) for x in addresses):
        raise ValueError('请使用公网网站地址，不能抓取本机或局域网')
    path = quote(u.path or '/', safe="/%:@!$&'()*+,;=-._~")
    query = quote(u.query, safe="%=&?/:@!$'()*+,;+-._~")
    return urlunsplit((u.scheme, host + ((':' + str(u.port)) if u.port else ''), path, query, '')), addresses

def fetch_public(url, limit, referer=None):
    """Connect to a validated IP, preserving TLS hostname; revalidate every redirect."""
    for _ in range(6):
        url, addresses = public_url(url)
        u = urlsplit(url); port = u.port or (443 if u.scheme == 'https' else 80)
        connection = http.client.HTTPConnection(u.hostname, port, timeout=12)
        raw = None
        try:
            # Using the resolved sockaddr prevents a second DNS lookup/rebinding.
            family, kind, proto, _, address = addresses[0]
            raw = socket.socket(family, kind, proto); raw.settimeout(12); raw.connect(address)
            connection.sock = ssl.create_default_context().wrap_socket(raw, server_hostname=u.hostname) if u.scheme == 'https' else raw
            headers = {'User-Agent': 'SketchStudio/2.1 (drawing reference importer)', 'Accept': 'text/html,image/*;q=0.9,*/*;q=0.5', 'Accept-Encoding': 'identity'}
            if referer: headers['Referer'] = referer
            connection.request('GET', u.path + (('?' + u.query) if u.query else ''), headers=headers)
            response = connection.getresponse()
            if response.status in (301, 302, 303, 307, 308):
                location = response.getheader('Location')
                if not location: raise ValueError('网站跳转地址无效')
                url = urljoin(url, location); continue
            if response.status != 200:
                raise ValueError(f'网站返回 {response.status}，可能限制自动访问；可换作品详情页或图片直链')
            if response.getheader('Content-Encoding', 'identity') != 'identity':
                raise ValueError('网站返回了暂不支持的压缩内容')
            if int(response.getheader('Content-Length') or 0) > limit:
                raise ValueError('内容太大，请换较小的图片或页面')
            chunks=[]; size=0; deadline=time.monotonic()+25
            while True:
                block=response.read(min(65536, limit-size+1))
                if not block: break
                chunks.append(block); size+=len(block)
                if size>limit or time.monotonic()>deadline: raise ValueError('内容太大或下载超时，请换一个地址')
            return b''.join(chunks), response.getheader('Content-Type', ''), url
        except (OSError, http.client.HTTPException) as e:
            raise ValueError('网站连接超时或不可访问，请检查网络后重试') from e
        finally:
            connection.close()
            if raw: raw.close()
    raise ValueError('网站跳转次数过多')

def image_type(data):
    if data.startswith(b'\xff\xd8\xff'): return 'image/jpeg', '.jpg'
    if data.startswith(b'\x89PNG\r\n\x1a\n'): return 'image/png', '.png'
    if data[:6] in (b'GIF87a', b'GIF89a'): return 'image/gif', '.gif'
    if data[:4]==b'RIFF' and data[8:12]==b'WEBP': return 'image/webp', '.webp'
    if data[4:8]==b'ftyp' and data[8:12] in (b'avif',b'avis'): return 'image/avif', '.avif'
    raise ValueError('该地址没有返回可用图片，或网站不允许外部读取')

class ImagePage(HTMLParser):
    def __init__(self, base):
        super().__init__(convert_charrefs=True); self.base=base; self.images=[]; self.title=''; self.in_title=False
    def add(self, value, title=''):
        if value and len(self.images)<300:
            url=urljoin(self.base, value.strip())
            if urlsplit(url).scheme in ('http','https') and url not in {x[0] for x in self.images}:
                self.images.append((url,title[:160]))
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag=='title': self.in_title=True
        if tag=='base' and a.get('href'): self.base=urljoin(self.base,a['href'])
        title=a.get('alt') or a.get('title') or ''
        if tag in ('img','source'):
            for key in ('data-original','data-src','data-lazy-src','data-url','src'):
                self.add(a.get(key),title)
            for key in ('srcset','data-srcset'):
                values=(a.get(key) or '').split(',')
                if values and values[-1].strip(): self.add(values[-1].strip().split()[0],title)
        if tag=='meta' and (a.get('property') or a.get('name')) in ('og:image','og:image:url','twitter:image'):
            self.add(a.get('content'),title)
        if tag=='a' and re.search(r'\.(jpe?g|png|webp|gif|avif)(\?|$)',a.get('href',''),re.I): self.add(a['href'],title)
        for value in re.findall(r'url\([\s\'"]*([^\)\'"\s]+)',a.get('style','')): self.add(value,title)
    def handle_endtag(self, tag):
        if tag=='title': self.in_title=False
    def handle_data(self, data):
        if self.in_title: self.title+=data[:200]

class WebImages:
    def __init__(self):
        self.lock=threading.RLock(); self.slots=threading.BoundedSemaphore(4)
        self.candidates=OrderedDict(); self.cache=OrderedDict()
    def scan(self, urls, category):
        if not isinstance(urls,list) or not 1<=len(urls)<=5: raise ValueError('每次请输入 1–5 个地址，每行一个')
        items=[]; errors=[]; seen=set()
        for address in urls:
            try:
                raw,kind,final=fetch_public(address,MAX_IMAGE)
                if kind.lower().startswith('image/'):
                    image_type(raw); found=[(final,'网页参考图')]
                else:
                    if 'html' not in kind.lower(): raise ValueError('不是图片或网页，请粘贴作品页面地址')
                    if len(raw)>3*1024*1024:raise ValueError('网页内容太大，请换作品详情页或图片直链')
                    charset=re.search(r'charset\s*=\s*["\']?([\w-]+)',kind+' '+raw[:2048].decode('ascii','ignore'),re.I)
                    try: text=raw.decode(charset.group(1) if charset else 'utf-8',errors='replace')
                    except LookupError: text=raw.decode('utf-8',errors='replace')
                    page=ImagePage(final);page.feed(text);found=page.images
                for url,title in found:
                    if url in seen or len(items)>=60: continue
                    seen.add(url); ident='web-'+hashlib.sha256((final+'\n'+url).encode()).hexdigest()[:32]
                    item={'id':ident,'title':title or '网页参考图 '+str(len(items)+1),'cat':category,'src':'/api/web-image/'+ident,'source':final,'image_url':url,'collection':'web','medium':'未分类','credit':'网页参考 · 许可请查看来源页','tags':[]}
                    with self.lock:
                        self.candidates[ident]=(item,time.monotonic());self.candidates.move_to_end(ident)
                        while len(self.candidates)>300:self.candidates.popitem(last=False)
                    items.append(item)
            except (ValueError,TypeError) as e: errors.append({'url':str(address)[:160],'error':str(e)})
        return {'items':items,'errors':errors,'limit':60}
    def get(self, ident):
        with self.slots:
            with self.lock:
                record=self.candidates.get(ident)
                if not record or time.monotonic()-record[1]>7200: raise ValueError('这批结果已过期，请重新抓取网页')
                if ident in self.cache:
                    self.cache.move_to_end(ident);return self.cache[ident]
                item=record[0]
            raw,_,_=fetch_public(item['image_url'],MAX_IMAGE,item['source']);kind,ext=image_type(raw)
            with self.lock:
                self.cache[ident]=(raw,kind,ext)
                while sum(len(x[0]) for x in self.cache.values())>96*1024*1024:self.cache.popitem(last=False)
            return raw,kind,ext
    def save(self, ids, category, pictures):
        if not isinstance(ids,list) or not 1<=len(ids)<=30 or any(not isinstance(x,str) for x in ids): raise ValueError('每次可保存 1–30 张图片')
        saved=[];errors=[]
        for ident in dict.fromkeys(ids):
            try:
                raw,_,ext=self.get(ident)
                with self.lock: item=self.candidates[ident][0]
                folder=pictures/'我的参考图'/category
                if not folder.resolve().is_relative_to(pictures.resolve()): raise ValueError('目标目录无效')
                folder.mkdir(parents=True,exist_ok=True)
                title=re.sub(r'[<>:"/\\|?*\x00-\x1f]','_',item['title']).strip('. ')[:60] or '网页参考'
                path=folder/(title+'_'+ident[4:16]+ext)
                if not path.exists():
                    temp=path.with_suffix(ext+'.part');temp.write_bytes(raw);temp.replace(path)
                path.with_suffix(ext+'.source.json').write_text(json.dumps({key:item[key] for key in ('title','source','image_url','credit')},ensure_ascii=False,indent=2),encoding='utf-8')
                saved.append(str(path))
            except (ValueError,OSError,KeyError) as e: errors.append({'id':ident,'error':str(e)})
        return {'saved':saved,'errors':errors}
