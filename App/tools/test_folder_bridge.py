"""Filesystem and local bridge regression checks, using isolated temporary files."""
import hashlib,http.client,importlib.util,json,tempfile,threading,unittest,sys
from pathlib import Path
from unittest.mock import patch
from urllib.parse import unquote
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
spec=importlib.util.spec_from_file_location('bridge',Path(__file__).resolve().parents[1]/'local_server.py')
bridge=importlib.util.module_from_spec(spec);spec.loader.exec_module(bridge)

class FolderBridgeTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();root=Path(self.temp.name);app=root/'App';pictures=root/'Pictures';app.mkdir();pictures.mkdir()
  folders={'project':root,'app':app,'pictures':pictures,'photos':pictures/'精选摄影','world':pictures/'世界名画','artic':pictures/'芝加哥艺术馆','mine':pictures/'我的参考图'}
  for path in folders.values():path.mkdir(exist_ok=True)
  self.patch=patch.multiple(bridge,ROOT=root,APP=app,PICTURES=pictures,RUNTIME=app/'.runtime',FOLDERS=folders,REGISTRY={});self.patch.start()
  self.original=folders['world']/'原图.jpg';self.original.write_bytes(b'original-artwork')
  entry={'id':'master-1','title':'原画名','src':'../Pictures/世界名画/原图.jpg','sha256':hashlib.sha256(self.original.read_bytes()).hexdigest(),'artist':'Original artist','style':'印象派'}
  (app/'catalog.js').write_text('window.BUILTIN=[];\nwindow.ARTIC=[];\nwindow.MASTERPIECES='+json.dumps([entry],ensure_ascii=False)+';\n',encoding='utf-8')
  self.server=bridge.ThreadingHTTPServer(('127.0.0.1',0),bridge.Handler);self.server.daemon_threads=True
  self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start();self.origin='http://127.0.0.1:'+str(self.server.server_port)
 def tearDown(self):
  self.server.shutdown();self.server.server_close();self.thread.join();self.patch.stop();self.temp.cleanup()
 def request(self,method,path,payload=None,headers=None):
  con=http.client.HTTPConnection('127.0.0.1',self.server.server_port,timeout=5)
  h={'Origin':self.origin,'Content-Type':'application/json','X-Sketch-Token':bridge.TOKEN}
  if headers:h.update(headers)
  con.request(method,path,json.dumps(payload) if payload is not None else None,h);response=con.getresponse();raw=response.read();status=response.status;con.close()
  return status,json.loads(raw) if raw else None
 def test_native_actions_use_only_registered_paths(self):
  bridge.library()
  with patch.object(bridge.os,'startfile') as open_native,patch.object(bridge.subprocess,'Popen') as reveal:
   status,result=self.request('POST','/api/open-folder',{'key':'world'});self.assertEqual(status,200);open_native.assert_called_once_with(str(self.original.parent))
   status,result=self.request('POST','/api/reveal',{'id':'master-1'});self.assertEqual(status,200);self.assertEqual(reveal.call_args.args[0],['explorer.exe','/select,',str(self.original)])
   self.assertEqual(self.request('POST','/api/open-folder',{'key':'G:/Other'})[0],400)
   self.assertEqual(self.request('POST','/api/reveal',{'id':'../../secret'})[0],400)
 def test_origin_token_and_request_types(self):
  self.assertEqual(self.request('POST','/api/refresh',{}, {'Origin':'https://example.com'})[0],403)
  self.assertEqual(self.request('POST','/api/refresh',{}, {'X-Sketch-Token':'wrong'})[0],403)
  self.assertEqual(self.request('POST','/api/refresh',[], {})[0],400)
  self.assertEqual(self.request('POST','/api/open-folder',{'key':[]})[0],400)
  self.assertEqual(self.request('POST','/api/refresh',{}, {'Content-Type':'text/plain'})[0],415)
 def test_refresh_and_moved_images_retain_metadata(self):
  bridge.library(persist=True)
  folder=bridge.FOLDERS['mine']/'人物动态';folder.mkdir();new=folder/'新练习图.jpg';new.write_bytes(b'new-reference')
  status,data=self.request('POST','/api/refresh',{});self.assertEqual(status,200);self.assertEqual(data['total'],2);self.assertEqual(data['extra'][0]['cat'],'人物动态')
  renamed=folder/'修改名称后的原图.jpg';self.original.rename(renamed)
  status,data=self.request('POST','/api/refresh',{});self.assertEqual(data['relinked'],1);self.assertFalse(data['missing']);self.assertEqual(data['collections']['MASTERPIECES'][0]['artist'],'Original artist')
  self.assertEqual(data['collections']['MASTERPIECES'][0]['id'],'master-1')
  self.assertIn('修改名称后的原图', unquote(json.loads((bridge.APP/'file-overrides.json').read_text(encoding='utf-8'))['master-1']))
  self.assertIn('FILE_OVERRIDES',(bridge.APP/'user-catalog.js').read_text(encoding='utf-8'))
  self.assertEqual(bridge.library()['collections']['MASTERPIECES'][0]['src'],data['collections']['MASTERPIECES'][0]['src'])
  renamed.unlink();data=bridge.library();self.assertEqual(len(data['missing']),1);self.assertEqual(data['total'],1)
 def test_static_server_restricts_project_and_private_state(self):
  self.assertEqual(self.request('GET','/Pictures/%2e%2e/%2e%2e/private.jpg')[0],404)
  self.assertEqual(self.request('GET','/App/.runtime/server.json')[0],404)
  self.assertEqual(self.request('GET','/api/status',headers={'Host':'evil.example'})[0],403)
 def test_web_scan_preview_and_save_routes(self):
  from unittest.mock import patch
  with patch('web_images.fetch_public',return_value=(b'\xff\xd8\xfffixture','image/jpeg','https://example.com/photo.jpg')):
   status,result=self.request('POST','/api/web-scan',{'urls':['https://example.com/photo.jpg'],'category':'人物动态'})
   self.assertEqual(status,200);item=result['items'][0]
   con=http.client.HTTPConnection('127.0.0.1',self.server.server_port,timeout=5);con.request('GET',item['src']);response=con.getresponse()
   self.assertEqual(response.status,200);self.assertEqual(response.getheader('Content-Type'),'image/jpeg');self.assertTrue(response.read().startswith(b'\xff\xd8\xff'));con.close()
   status,saved=self.request('POST','/api/web-save',{'ids':[item['id']],'category':'人物动态'});self.assertEqual(status,200);self.assertEqual(len(saved['saved']),1)
   current=bridge.library()['extra'][0];self.assertEqual(current['cat'],'人物动态');self.assertEqual(current['source'],'https://example.com/photo.jpg')
   self.assertEqual(self.request('POST','/api/web-scan',{'urls':['https://example.com/'],'category':'../../outside'})[0],400)
 def test_category_changes_persist_without_moving_originals(self):
  bridge.library()
  status,result=self.request('POST','/api/classify',{'ids':['master-1'],'category':'人物动态'})
  self.assertEqual(status,200);self.assertEqual(result['count'],1)
  self.assertTrue(self.original.exists())
  self.assertEqual(bridge.library()['collections']['MASTERPIECES'][0]['cat'],'人物动态')
  self.assertEqual(json.loads((bridge.APP/'image-categories.json').read_text(encoding='utf8'))['master-1'],'人物动态')
  self.assertEqual(self.request('POST','/api/classify',{'ids':['missing'],'category':'人物动态'})[0],400)
  self.assertEqual(self.request('POST','/api/classify',{'ids':['master-1'],'category':'../../outside'})[0],400)

if __name__=='__main__':unittest.main(verbosity=2)
