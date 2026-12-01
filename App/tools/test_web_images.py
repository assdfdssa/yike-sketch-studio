"""Parser, public network boundaries, image validation and saved-source checks."""
import json, socket, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import web_images as web

JPEG=b'\xff\xd8\xff'+b'fixture'
class WebImageTests(unittest.TestCase):
    def test_public_urls_reject_private_and_non_web(self):
        public=[(socket.AF_INET,socket.SOCK_STREAM,6,'',('93.184.216.34',443))]
        with patch.object(web.socket,'getaddrinfo',return_value=public):
            self.assertEqual(web.public_url('https://example.com/风景?q=中文')[0],'https://example.com/%E9%A3%8E%E6%99%AF?q=%E4%B8%AD%E6%96%87')
            for value in ('file:///C:/secret','ftp://example.com/x','https://user:pass@example.com/','http://example.com:51904/'):
                with self.assertRaises(ValueError):web.public_url(value)
        for address in ('127.0.0.1','192.168.1.1','169.254.169.254','::1','::ffff:127.0.0.1'):
            with patch.object(web.socket,'getaddrinfo',return_value=[(socket.AF_INET,socket.SOCK_STREAM,6,'',(address,80))]):
                with self.assertRaises(ValueError):web.public_url('http://example.com/')
    def test_extracts_lazy_responsive_and_metadata_images(self):
        page=web.ImagePage('https://example.com/gallery/index.html')
        page.feed('''<base href="/art/"><img src="a.jpg" data-src="b.jpg" alt="人物"><source srcset="small.jpg 200w, big.jpg 1600w"><meta property="og:image" content="/cover.png"><img src="a.jpg"><a href="detail.webp?x=1">原图</a><div style="background:url(bg.jpg)"></div><img src="data:image/png;base64,abc">''')
        urls=[x[0] for x in page.images]
        self.assertEqual(len(urls),6);self.assertIn('https://example.com/art/big.jpg',urls)
        self.assertEqual(urls.count('https://example.com/art/a.jpg'),1)
    def test_scan_deduplicates_and_keeps_partial_results(self):
        service=web.WebImages()
        def fetch(url,*args):
            if url.endswith('bad'):raise ValueError('访问受限')
            return b'<img src="a.jpg"><img src="a.jpg"><img data-src="b.jpg">','text/html; charset=utf-8','https://example.com/gallery/'
        with patch.object(web,'fetch_public',side_effect=fetch):
            result=service.scan(['https://example.com/good','https://example.com/bad'],'人物动态')
        self.assertEqual(len(result['items']),2);self.assertEqual(len(result['errors']),1)
        self.assertTrue(all(x['cat']=='人物动态' and x['src'].startswith('/api/web-image/') for x in result['items']))
    def test_rejects_html_disguised_as_image(self):
        with self.assertRaises(ValueError):web.image_type(b'<html>Access denied</html>')
        service=web.WebImages()
        with self.assertRaises(ValueError):service.get('unknown-url')
    def test_save_is_repeatable_and_retains_source(self):
        service=web.WebImages()
        with patch.object(web,'fetch_public',return_value=(JPEG,'image/jpeg','https://example.com/a.jpg')):
            item=service.scan(['https://example.com/a.jpg'],'风景与自然')['items'][0]
            with tempfile.TemporaryDirectory() as directory:
                result=service.save([item['id']],'风景与自然',Path(directory));again=service.save([item['id']],'风景与自然',Path(directory))
                self.assertEqual(result['saved'],again['saved']);self.assertFalse(result['errors'])
                p=Path(result['saved'][0]);self.assertTrue(p.is_relative_to(Path(directory)));self.assertEqual(p.read_bytes(),JPEG)
                meta=json.loads(p.with_suffix('.jpg.source.json').read_text(encoding='utf8'));self.assertEqual(meta['source'],'https://example.com/a.jpg')
                self.assertFalse(list(Path(directory).rglob('*.part')))
    def test_followed_redirect_still_validates_destination(self):
        class Response:
            status=302
            def getheader(self,name,default=None):return 'http://127.0.0.1/private' if name=='Location' else default
        with patch.object(web,'public_url',side_effect=[('http://example.com/',[(socket.AF_INET,socket.SOCK_STREAM,6,'',('93.184.216.34',80))]),ValueError('禁止内网')]) as validate,patch.object(web.socket,'socket'),patch.object(web.http.client,'HTTPConnection') as connection:
            connection.return_value.getresponse.return_value=Response()
            with self.assertRaises(ValueError):web.fetch_public('http://example.com/',1024)
            self.assertEqual(validate.call_args.args[0],'http://127.0.0.1/private')

if __name__=='__main__':unittest.main(verbosity=2)
