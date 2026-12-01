'use strict';
const folderBridge={token:null,folders:[],busy:false,missing:[],ready:false};
const collectionForSource={world:'world','builtin':'photos','artic-local':'artic','my-local':'mine',local:'pictures'};
function isManagedImage(item){return !!item?.src?.startsWith('../Pictures/')}
function fallbackFolders(){
 if(location.protocol!=='file:')return [];
 const path=decodeURIComponent(new URL('../',location.href).pathname).replace(/^\/([A-Za-z]:)/,'$1').replace(/\//g,'\\').replace(/\\$/,'');
 return [{key:'project',name:'软件总目录',path},{key:'app',name:'程序与代码',path:path+'\\App'},{key:'pictures',name:'全部图库',path:path+'\\Pictures'},{key:'world',name:'世界名画',path:path+'\\Pictures\\世界名画'},{key:'photos',name:'精选摄影',path:path+'\\Pictures\\精选摄影'},{key:'artic',name:'芝加哥艺术馆',path:path+'\\Pictures\\芝加哥艺术馆'},{key:'mine',name:'我的参考图',path:path+'\\Pictures\\我的参考图'}];
}
async function localRequest(endpoint,body){
 if(!folderBridge.ready)throw Error('请双击软件总目录中的“启动一刻速写.cmd”，再使用电脑文件夹管理。');
 const response=await fetch('/api/'+endpoint,{method:'POST',headers:{'Content-Type':'application/json','X-Sketch-Token':folderBridge.token},body:JSON.stringify(body),signal:AbortSignal.timeout(15000)});
 const result=await response.json();if(!response.ok)throw Error(result.error||'操作未完成');return result;
}
async function openLocalFolder(key){
 try{const result=await localRequest('open-folder',{key});toast('已打开文件夹：'+result.path)}catch(error){toast(error.message)}
}
async function revealLocalImage(item){
 try{const result=await localRequest('reveal',{id:item.id});toast('已在文件夹中选中：'+item.title)}catch(error){toast(error.message)}
}
function addFileButton(item,frame){
 if(!isManagedImage(item))return;
 const button=document.createElement('button');button.className='locate-btn';button.textContent='定位文件';button.title='在电脑文件夹中选中这张原图';button.setAttribute('aria-label','定位文件 '+item.title);button.onclick=()=>revealLocalImage(item);frame.append(button);
}
function previewFileAction(item){
 $('previewLocate').hidden=!isManagedImage(item);$('previewLocate').onclick=()=>revealLocalImage(item);
}
function updateFolderActions(){
 const key=collectionForSource[state.source]||'mine';
 const folder=folderBridge.folders.find(x=>x.key===key);
 $('openLibraryBtn').textContent=key==='pictures'?'打开全部图库文件夹':`打开${folder?.name||'参考图'}文件夹`;
 $('openLibraryBtn').onclick=()=>openLocalFolder(key);
 $('localModeStatus').textContent=folderBridge.ready?(folderBridge.missing.length?`已连接电脑图库 · ${folderBridge.missing.length} 张原图已移动或缺失`:'已连接电脑图库'):'文件夹管理需从启动器打开';
 $('localModeStatus').classList.toggle('connected',folderBridge.ready);
}
function folderCounts(key){
 const extras=window.USER_LIBRARY||[];
 if(key==='photos')return (window.BUILTIN||[]).length+extras.filter(x=>x.collection==='photos').length;
 if(key==='world')return (window.MASTERPIECES||[]).length+extras.filter(x=>x.collection==='world').length;
 if(key==='artic')return (window.ARTIC||[]).length+extras.filter(x=>x.collection==='artic').length;
 if(key==='mine')return extras.filter(x=>x.collection==='personal').length;
 if(key==='pictures')return (window.BUILTIN||[]).length+(window.ARTIC||[]).length+(window.MASTERPIECES||[]).length+extras.length;
 return null;
}
function renderFolderDialog(){
 $('folderBridgeState').textContent=folderBridge.ready?'已连接 Windows 文件夹':'普通网页模式：请用“启动一刻速写.cmd”开启文件夹管理';
 $('folderRows').replaceChildren();
 for(const folder of folderBridge.folders){
  const row=document.createElement('article');row.className='folder-row';const detail=document.createElement('div');const title=document.createElement('strong');const count=folderCounts(folder.key);title.textContent=folder.name+(count===null?'':` · ${count} 张`);const path=document.createElement('code');path.textContent=folder.path;detail.append(title,path);
  const actions=document.createElement('div');actions.className='folder-row-actions';const open=document.createElement('button');open.className='outline';open.textContent='打开文件夹';open.setAttribute('aria-label','打开'+folder.name);open.onclick=()=>openLocalFolder(folder.key);const copy=document.createElement('button');copy.className='quiet';copy.textContent='复制路径';copy.setAttribute('aria-label','复制'+folder.name+'路径');copy.onclick=async()=>{try{await navigator.clipboard.writeText(folder.path);toast('路径已复制')}catch{toast('可在列表中选中并复制路径：'+folder.path)}};actions.append(open,copy);row.append(detail,actions);$('folderRows').append(row);
 }
 $('missingFiles').hidden=!folderBridge.missing.length;
 $('missingFiles').textContent=folderBridge.missing.length?`${folderBridge.missing.length} 张已登记图片暂时找不到，已从本次练习中隐藏。将文件放回原位后点击“刷新图库”即可恢复。`:'';
}
function updateCollectionLabels(){
 const option=(value,text)=>{$('source').querySelector(`option[value="${value}"]`).textContent=text};
 option('world',`世界名画 · ${folderCounts('world')}幅`);option('builtin',`精选摄影 · ${folderCounts('photos')}张`);option('artic-local',`芝加哥艺术馆 · ${folderCounts('artic')}张`);option('my-local',`我的参考图 · ${folderCounts('mine')+state.local.length}张`+(state.local.length?'（含临时）':''));
 const style=$('artStyle').value;$('artStyle').replaceChildren(new Option('所有艺术风格','all'));
 const worlds=[...(window.MASTERPIECES||[]),...(window.USER_LIBRARY||[]).filter(x=>x.collection==='world')];
 for(const label of [...new Set(worlds.map(x=>x.style||'未分类'))].sort((a,b)=>a.localeCompare(b,'zh'))){$('artStyle').append(new Option(label+' · '+worlds.filter(x=>(x.style||'未分类')===label).length,label))}
 if([...$('artStyle').options].some(x=>x.value===style))$('artStyle').value=style;
}
async function syncDiskLibrary(explicit=false){
 if(folderBridge.busy)return;folderBridge.busy=true;$('refreshLibraryBtn').disabled=true;$('refreshFromDialog').disabled=true;
 try{
  if(location.protocol==='file:')throw Error('请双击“启动一刻速写.cmd”。普通网页仍可练习，文件夹管理和磁盘刷新需通过启动器使用。');
  const response=await fetch('/api/library',{signal:AbortSignal.timeout(15000)});if(!response.ok)throw Error('本地图库服务暂时不可用，请重新运行启动器');
  let data=await response.json();folderBridge.ready=true;folderBridge.token=data.token;
  if(explicit)data=await localRequest('refresh',{});
  window.BUILTIN=data.collections.BUILTIN;window.ARTIC=data.collections.ARTIC;window.MASTERPIECES=data.collections.MASTERPIECES;window.USER_LIBRARY=data.extra;
  folderBridge.folders=data.folders;folderBridge.missing=data.missing;
  updateCollectionLabels();visible().forEach(item=>state.selected.add(item.id));render();renderFolderDialog();
  if(explicit)toast(`图库已刷新：${data.total} 张图片`+(data.missing.length?`，${data.missing.length} 张原图缺失`:''));
 }catch(error){if(!folderBridge.ready){folderBridge.folders=fallbackFolders();updateFolderActions();renderFolderDialog()}if(explicit)toast(error.message)}
 finally{folderBridge.busy=false;$('refreshLibraryBtn').disabled=false;$('refreshFromDialog').disabled=false}
}
$('manageBtn').onclick=()=>{renderFolderDialog();$('folderDialog').showModal()};
$('refreshLibraryBtn').onclick=()=>syncDiskLibrary(true);$('refreshFromDialog').onclick=()=>syncDiskLibrary(true);
$('openMineBtn').onclick=()=>openLocalFolder('mine');
folderBridge.folders=fallbackFolders();
syncDiskLibrary();
