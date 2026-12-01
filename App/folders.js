'use strict';
const folderBridge={token:null,folders:[],busy:false,missing:[],ready:false};
const explorer={group:'root',category:null,history:[],selected:new Set(),view:'grid'};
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
 const key=['world','photos','artic','mine'].includes(explorer.group)?explorer.group:'pictures';
 $('openLibraryBtn').textContent=explorer.selected.size===1?'在电脑中定位 ↗':'在电脑中打开 ↗';
 $('openLibraryBtn').onclick=()=>{const item=explorerItems().find(x=>explorer.selected.has(x.id));if(explorer.selected.size===1&&isManagedImage(item))revealLocalImage(item);else openLocalFolder(key)};
 $('localModeStatus').textContent=folderBridge.ready?'● 已连接电脑图库':'从启动器打开可管理本地文件';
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
 renderExplorer();
 $('missingFiles').hidden=!folderBridge.missing.length;
 $('missingFiles').textContent=folderBridge.missing.length?`${folderBridge.missing.length} 张原图已移动或缺失，已从练习中隐藏。放回图片后刷新即可恢复。`:'';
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
 if(folderBridge.busy)return;folderBridge.busy=true;$('refreshLibraryBtn').disabled=true;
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
 finally{folderBridge.busy=false;$('refreshLibraryBtn').disabled=false}
}
function explorerGroups(){
 return [{key:'world',name:'世界名画',collection:'world',source:'world'},{key:'photos',name:'精选摄影',collection:'photos',source:'builtin'},{key:'artic',name:'芝加哥艺术馆',collection:'artic',source:'artic-local'},{key:'mine',name:'我的参考图',collection:'personal',source:'my-local'},{key:'temp',name:'临时参考图',source:'my-local'}];
}
function explorerItems(){
 return [...new Map([...(window.BUILTIN||[]),...(window.ARTIC||[]),...(window.MASTERPIECES||[]),...(window.USER_LIBRARY||[]),...state.local].map(x=>[x.id,x])).values()];
}
function explorerGroupItems(group){
 const info=explorerGroups().find(x=>x.key===group);
 if(group==='temp')return state.local;
 return info?explorerItems().filter(x=>x.collection===info.collection):explorerItems();
}
function explorerVisible(){
 const q=$('explorerSearch').value.trim().toLowerCase();
 return explorerGroupItems(explorer.group).filter(x=>(!explorer.category||explorer.category==='*'||x.cat===explorer.category)&&(!q||[x.title,x.cat,x.credit,...x.tags||[]].join(' ').toLowerCase().includes(q))).sort((a,b)=>($('explorerSort').value==='category'?a.cat.localeCompare(b.cat,'zh'):0)||a.title.localeCompare(b.title,'zh',{numeric:true}));
}
function navigateExplorer(group,category=null,remember=true){
 if(remember&&(group!==explorer.group||category!==explorer.category))explorer.history.push({group:explorer.group,category:explorer.category});
 explorer.group=group;explorer.category=category;explorer.selected.clear();$('explorerSearch').value='';$('explorerAdd').open=false;renderFolderDialog();
}
function explorerButton(label,action,className=''){
 const b=document.createElement('button');b.textContent=label;b.className=className;b.type='button';b.onclick=action;return b;
}
function explorerSelection(){
 const selected=explorerItems().filter(x=>explorer.selected.has(x.id));
 $('explorerSelection').textContent=selected.length?`已选择 ${selected.length} 张`:(explorer.category||explorer.group==='all'||$('explorerSearch').value.trim()?`${explorerVisible().length} 张图片`:'双击图片可预览，勾选后可开始练习');
 $('explorerPractice').disabled=!selected.length;
 $('explorerClassify').disabled=!selected.length||!folderBridge.ready||selected.some(x=>!isManagedImage(x));
 $('explorerSelectAll').disabled=!$('explorerContents').querySelector('.explorer-image');
 updateFolderActions();
}
function renderExplorer(){
 const groups=explorerGroups(),all=explorerItems(),current=groups.find(x=>x.key===explorer.group),query=$('explorerSearch').value.trim();
 const valid=new Set(all.map(x=>x.id));for(const id of explorer.selected)if(!valid.has(id))explorer.selected.delete(id);
 $('explorerTotal').textContent=`${all.length} 张参考`;
 $('explorerTree').replaceChildren();
 const section=document.createElement('span');section.className='explorer-tree-label';section.textContent='我的图库';$('explorerTree').append(section);
 const branch=(key,name,count,category=null,indent=false)=>{
  const b=explorerButton('',()=>navigateExplorer(key,category),'explorer-branch'+(indent?' nested':'')+(explorer.group===key&&explorer.category===category?' active':''));
  const label=document.createElement('span');label.textContent=name;const n=document.createElement('small');n.textContent=count;b.append(label,n);b.setAttribute('aria-current',explorer.group===key&&explorer.category===category?'page':'false');return b;
 };
 $('explorerTree').append(branch('root','▰ 图库总览',all.length),branch('all','▦ 全部图片',all.length));
 for(const group of groups){
  const items=explorerGroupItems(group.key);$('explorerTree').append(branch(group.key,group.name,items.length));
  if(explorer.group===group.key)for(const cat of cats.slice(1)){const n=items.filter(x=>x.cat===cat).length;if(n)$('explorerTree').append(branch(group.key,cat,n,cat,true))}
 }
 $('explorerBreadcrumbs').replaceChildren(explorerButton('图库',()=>navigateExplorer('root')));
 if(current||explorer.group==='all'){
  const separator=document.createElement('span');separator.textContent='›';$('explorerBreadcrumbs').append(separator,explorerButton(current?.name||'全部图片',()=>navigateExplorer(explorer.group)));
 }
 if(explorer.category){const separator=document.createElement('span');separator.textContent='›';$('explorerBreadcrumbs').append(separator,explorerButton(explorer.category==='*'?'全部图片':explorer.category,()=>{}))}
 $('explorerBack').disabled=!explorer.history.length;$('explorerUp').disabled=explorer.group==='root';
 $('explorerLocation').textContent=explorer.category?(explorer.category==='*'?'全部图片':explorer.category):(current?.name||(explorer.group==='all'?'全部图片':'图库总览'));
 const host=$('explorerContents');host.replaceChildren();host.className='explorer-contents'+(explorer.view==='list'?' list-view':'');
 const folder=(name,count,action)=>{
  const b=explorerButton('',action,'explorer-folder');b.setAttribute('aria-label','打开 '+name);
  const icon=document.createElement('span');icon.className='folder-glyph';icon.setAttribute('aria-hidden','true');const text=document.createElement('strong');text.textContent=name;const n=document.createElement('small');n.textContent=`${count} 张`;b.append(icon,text,n);host.append(b);
 };
 const showFolders=!query&&!explorer.category&&explorer.group!=='all';
 if(showFolders){
  if(explorer.group==='root')for(const group of groups){const n=explorerGroupItems(group.key).length;if(group.key!=='temp'||n)folder(group.name,n,()=>navigateExplorer(group.key))}
  else {const items=explorerGroupItems(explorer.group);if(items.length)folder('全部图片',items.length,()=>navigateExplorer(explorer.group,'*'));for(const cat of cats.slice(1)){const n=items.filter(x=>x.cat===cat).length;if(n)folder(cat,n,()=>navigateExplorer(explorer.group,cat))}}
 }else for(const item of explorerVisible()){
  const card=document.createElement('article');card.className='explorer-image'+(explorer.selected.has(item.id)?' selected':'');
  const choose=explorerButton('',()=>{explorer.selected.has(item.id)?explorer.selected.delete(item.id):explorer.selected.add(item.id);card.classList.toggle('selected',explorer.selected.has(item.id));choose.setAttribute('aria-pressed',String(explorer.selected.has(item.id)));check.checked=explorer.selected.has(item.id);explorerSelection()},'explorer-image-select');choose.setAttribute('aria-label','选择图片 '+item.title);choose.setAttribute('aria-pressed',String(explorer.selected.has(item.id)));
  const image=document.createElement('img');image.src=item.src;image.alt=item.title;image.loading='lazy';image.onerror=()=>{image.alt='图片暂时无法加载';card.classList.add('failed')};choose.append(image);choose.ondblclick=()=>previewItem(item);choose.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();previewItem(item)}};
  const check=document.createElement('input');check.type='checkbox';check.checked=explorer.selected.has(item.id);check.setAttribute('aria-label','勾选 '+item.title);check.onchange=()=>choose.click();
  const text=document.createElement('div');text.className='explorer-image-name';const title=document.createElement('strong');title.textContent=item.title;title.title=item.title;const meta=document.createElement('small');meta.textContent=item.cat+(item.artist_zh?' · '+item.artist_zh:'');text.append(title,meta);
  const preview=explorerButton('↗',()=>previewItem(item),'explorer-preview');preview.setAttribute('aria-label','预览图片 '+item.title);preview.title='预览图片';card.append(choose,check,text,preview);host.append(card);
 }
 const empty=!host.children.length;$('explorerEmpty').hidden=!empty;$('explorerEmpty').textContent=query?'没有找到匹配图片，试试作品名、作者或分类。':'这个图库还没有图片。点击“添加参考图”导入，或把图片放入对应电脑文件夹后刷新。';
 $('explorerHint').textContent=showFolders?'按分类浏览':'点击选择 · 双击预览';
 $('explorerView').textContent=explorer.view==='grid'?'☷':'▦';$('explorerView').setAttribute('aria-label',explorer.view==='grid'?'切换为列表视图':'切换为缩略图视图');
 explorerSelection();
}
$('manageBtn').onclick=()=>{explorer.history=[];navigateExplorer('root',null,false);$('folderDialog').showModal()};
$('explorerBack').onclick=()=>{const previous=explorer.history.pop();if(previous)navigateExplorer(previous.group,previous.category,false)};
$('explorerUp').onclick=()=>navigateExplorer(explorer.category?explorer.group:'root');
$('explorerSearch').oninput=()=>{explorer.selected.clear();renderExplorer()};$('explorerSort').onchange=renderExplorer;
$('explorerView').onclick=()=>{explorer.view=explorer.view==='grid'?'list':'grid';renderExplorer()};
$('explorerSelectAll').onclick=()=>{const items=explorerVisible(),allSelected=items.every(x=>explorer.selected.has(x.id));items.forEach(x=>allSelected?explorer.selected.delete(x.id):explorer.selected.add(x.id));renderExplorer()};
$('explorerPractice').onclick=()=>{
 const ids=new Set(explorer.selected),items=explorerItems().filter(x=>ids.has(x.id));
 state.cat='所有';changeSource(explorerGroups().find(x=>x.key===explorer.group)?.source||'local');state.selected=ids;render();$('folderDialog').close();toast(`已选择 ${items.length} 张参考图，设置时间后开始练习。`);
};
for(const cat of cats.slice(1))$('classifyCategory').append(new Option(cat,cat));
$('explorerClassify').onclick=()=>{$('classifyStatus').textContent='';$('classifyCategory').value=explorer.category&&explorer.category!=='*'?explorer.category:'静物与器物';$('classifyDialog').showModal()};
$('classifySave').onclick=async()=>{
 $('classifySave').disabled=true;
 try{const result=await localRequest('classify',{ids:[...explorer.selected],category:$('classifyCategory').value});$('classifyDialog').close();await syncDiskLibrary(true);navigateExplorer(explorer.group,$('classifyCategory').value);toast(`已修改 ${result.count} 张图片的分类`)}catch(e){$('classifyStatus').textContent=e.message}finally{$('classifySave').disabled=false}
};
$('refreshLibraryBtn').onclick=()=>syncDiskLibrary(true);$('openMineBtn').onclick=()=>openLocalFolder('mine');
// Keep file-picker controls inside the manager and reveal newly imported images.
for(const [input,isFolder] of [[$('fileInput'),false],[$('folderInput'),true]])input.onchange=async()=>{const count=state.local.length;await importFiles(input);if(state.local.length>count){updateCollectionLabels();navigateExplorer('temp')}};
document.querySelectorAll('.explorer-add-menu button').forEach(b=>b.addEventListener('click',()=>{$('explorerAdd').open=false}));
$('folderDialog').addEventListener('click',e=>{if(!e.target.closest('.explorer-add'))$('explorerAdd').open=false});
$('folderDialog').addEventListener('keydown',e=>{if(e.altKey&&e.key==='ArrowUp'){e.preventDefault();$('explorerUp').click()}if(e.altKey&&e.key==='ArrowLeft'){e.preventDefault();$('explorerBack').click()}});
$('urlDialog').addEventListener('close',()=>{if($('folderDialog').open){updateCollectionLabels();renderFolderDialog()}});
folderBridge.folders=fallbackFolders();
syncDiskLibrary();
