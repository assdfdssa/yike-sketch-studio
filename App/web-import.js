'use strict';
const webImport={items:[],selected:new Set(),busy:false,controller:null,failed:new Set()};
for(const cat of cats.filter(x=>x!=='所有'))$('webCategory').append(new Option(cat,cat));
function webStatus(message){$('webStatus').textContent=message}
function webSelection(){
 const n=webImport.selected.size;$('webSelection').textContent=`已选择 ${n} / ${webImport.items.length} 张`;
 $('webUse').disabled=webImport.busy||!n;$('webSave').disabled=webImport.busy||!n;
 $('webScan').disabled=webImport.busy;$('webCancel').hidden=!webImport.busy;
 $('webAll').disabled=webImport.busy||!webImport.items.length;$('webNone').disabled=webImport.busy||!webImport.items.length;
 $('webDialog').setAttribute('aria-busy',String(webImport.busy));
}
function openWebImport(){
 $('webCategory').value=state.cat==='所有'?'静物与器物':state.cat;
 if(!folderBridge.ready)webStatus('请先双击“启动一刻速写.cmd”，网页抓取需要本地服务。');
 else if(!webImport.items.length)webStatus('粘贴作品详情页、图库页面或图片直链，可一次填写多个地址。');
 $('webDialog').showModal();$('webUrls').focus();webSelection();
}
async function webRequest(endpoint,body){
 if(!folderBridge.ready)throw Error('请双击“启动一刻速写.cmd”后使用网页抓取。');
 webImport.controller=new AbortController();const timer=setTimeout(()=>webImport.controller?.abort(),180000);
 try{
  const res=await fetch('/api/'+endpoint,{method:'POST',headers:{'Content-Type':'application/json','X-Sketch-Token':folderBridge.token},body:JSON.stringify(body),signal:webImport.controller.signal});
  const data=await res.json();if(!res.ok)throw Error(data.error||'操作失败');return data;
 }finally{clearTimeout(timer);webImport.controller=null}
}
function renderWebResults(){
 $('webResults').replaceChildren();
 for(const item of webImport.items){
  const card=document.createElement('article');card.className='web-card';
  const check=document.createElement('input');check.type='checkbox';check.checked=webImport.selected.has(item.id);check.setAttribute('aria-label','选用 '+item.title);
  check.onchange=()=>{check.checked?webImport.selected.add(item.id):webImport.selected.delete(item.id);webSelection()};
  const picture=document.createElement('img');picture.alt=item.title;picture.loading='lazy';picture.src=item.src;
  const info=document.createElement('small');info.textContent='正在读取图片…';
  picture.onload=()=>{if(picture.naturalWidth<200||picture.naturalHeight<200){webImport.failed.add(item.id);check.checked=false;check.disabled=true;webImport.selected.delete(item.id);info.textContent='尺寸较小，已排除';webSelection()}else info.textContent=`${picture.naturalWidth} × ${picture.naturalHeight}`};
  picture.onerror=()=>{webImport.failed.add(item.id);check.disabled=true;check.checked=false;webImport.selected.delete(item.id);info.textContent='无法读取 · 可换图片直链';webSelection()};
  const label=document.createElement('label');const title=document.createElement('span');title.textContent=item.title;label.append(check,title);
  const source=document.createElement('a');source.textContent='来源页 ↗';source.href=item.source;source.target='_blank';source.rel='noopener';
  card.append(picture,label,info,source);$('webResults').append(card);
 }
 webSelection();
}
$('webImportBtn').onclick=openWebImport;
$('webScan').onclick=async()=>{
 const urls=$('webUrls').value.split(/\r?\n/).map(x=>x.trim()).filter(Boolean);
 if(!urls.length||urls.length>5){webStatus('每次请输入 1–5 个地址，每行一个。');return}
 if(urls.some(x=>!safeURL(x))){webStatus('地址需要以 http:// 或 https:// 开头。');return}
 webImport.busy=true;webSelection();webStatus('正在读取网页、整理候选图片…');
 try{
  const data=await webRequest('web-scan',{urls,category:$('webCategory').value});
  webImport.items=data.items;webImport.selected.clear();webImport.failed.clear();renderWebResults();
  const errors=data.errors.map(x=>x.error).join('；');
  webStatus((data.items.length?`找到 ${data.items.length} 张候选图，预览后勾选想画的图片。`:'未找到可提取图片。页面可能需要登录或动态加载，可改用作品详情页、图片直链或下载后导入。')+(errors?' '+errors:''));
 }catch(e){webStatus(e.name==='AbortError'?'已停止等待。可修改地址后重新抓取。':e.message)}
 finally{webImport.busy=false;webSelection()}
};
$('webCancel').onclick=()=>webImport.controller?.abort();
$('webAll').onclick=()=>{webImport.items.filter(x=>!webImport.failed.has(x.id)).forEach(x=>webImport.selected.add(x.id));$('webResults').querySelectorAll('input:not(:disabled)').forEach(x=>x.checked=true);webSelection()};
$('webNone').onclick=()=>{webImport.selected.clear();$('webResults').querySelectorAll('input').forEach(x=>x.checked=false);webSelection()};
$('webUse').onclick=async()=>{
 webImport.busy=true;webSelection();webStatus('正在检查选中图片…');let added=0,failed=0;const ids=[];
 try{
  for(const item of webImport.items.filter(x=>webImport.selected.has(x.id))){
   try{await loadImage(item.src);if(!state.local.some(x=>x.id===item.id))state.local.push({...item,cat:$('webCategory').value});ids.push(item.id);added++}catch{failed++}
  }
  if(added){if($('folderDialog').open)$('folderDialog').close();state.cat='所有';changeSource('my-local');updateCollectionLabels();state.selected=new Set(ids);render();$('webDialog').close();toast(`已加入 ${added} 张网页参考，点击“开始练习”即可。`+(failed?` ${failed} 张无法读取。`:''))}
  else webStatus('选中图片未能加载，可重试或换一个地址。');
 }finally{webImport.busy=false;webSelection()}
};
$('webSave').onclick=async()=>{
 if(webImport.selected.size>30){webStatus('每批最多保存 30 张，可分批保存。');return}
 webImport.busy=true;webSelection();webStatus('正在保存原图到“我的参考图”…');
 try{
  const result=await webRequest('web-save',{ids:[...webImport.selected],category:$('webCategory').value});
  if(result.saved.length){await syncDiskLibrary(true);state.cat='所有';changeSource('my-local')}
  webStatus(`已保存 ${result.saved.length} 张到“我的参考图 / ${$('webCategory').value}”。`+(result.errors.length?` ${result.errors.length} 张失败，可再次尝试。`:''));
 }catch(e){webStatus(e.name==='AbortError'?'已停止等待。部分图片可能已保存，可刷新图库查看。':e.message)}
 finally{webImport.busy=false;webSelection()}
};
