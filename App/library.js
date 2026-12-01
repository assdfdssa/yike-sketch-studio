'use strict';
const $=id=>document.getElementById(id);
const cats=['所有','人物动态','肖像与表情','手部','足部','动物','静物与器物','风景与自然','建筑与街景','植物与花卉','雕塑与形体','抽象与构成'];
const icons=['▦','♧','◉','☞','♧','♘','◇','△','⌂','✿','◈','▧'];
const themes={
 '抽象与构成':{cn:['几何','线条','色块','平衡','节奏'],en:'abstract composition',artic:['composition','abstract']},
 '所有':{cn:['人物','风景','静物'],en:'drawing reference',artic:['landscape','portrait','still life']},
 '人物动态':{cn:['站姿','坐姿','行走','舞蹈','运动','衣褶'],en:'figure drawing dance',artic:['dancer','standing figure','seated figure']},
 '肖像与表情':{cn:['正面','侧面','四分之三侧面','微笑','表情'],en:'portrait face expression',artic:['portrait','self-portrait']},
 '手部':{cn:['手掌','握拳','持物','手指','双手'],en:'hands close up',artic:['hands','hand']},
 '足部':{cn:['足部','脚趾','站立','脚踝','腿部'],en:'feet anatomy',artic:['feet','foot']},
 '动物':{cn:['猫','狗','鸟','马','野生动物'],en:'animal wildlife',artic:['cat','dog','horse','bird','lion']},
 '静物与器物':{cn:['杯子','花瓶','水果','陶瓷','生活器物'],en:'still life objects',artic:['still life','vase','bowl']},
 '风景与自然':{cn:['山川','河流','森林','海岸','云雾'],en:'landscape nature',artic:['landscape','mountain','river']},
 '建筑与街景':{cn:['建筑','街景','桥梁','透视','室内'],en:'architecture street',artic:['street','bridge','temple','interior']},
 '植物与花卉':{cn:['花卉','枝叶','树木','盆栽','花瓣特写'],en:'flower botanical',artic:['flowers','iris','chrysanthemum']},
 '雕塑与形体':{cn:['雕塑','石膏像','胸像','几何形体','体块'],en:'sculpture bust',artic:['bust','torso','statue']}
};
const portals={
 tuchong:{title:'图虫摄影社区',url:'https://tuchong.com/',description:'人物、纪实、风光和建筑摄影。适合寻找真实姿态、光影和构图参考。',note:'国内摄影社区，支持中文浏览。部分作品不可直接下载；请按作品页条件使用。'},
 hellorf:{title:'站酷海洛',url:'https://www.hellorf.com/',description:'按主题搜索人物、表情、生活物体、动物与环境，适合查找清晰的摄影参考。',note:'国内正版图库，支持中文浏览。高清下载通常需要购买授权，页面预览可能带水印。'},
 gugong:{title:'故宫 · 数字文物库',url:'https://digicol.dpm.org.cn/',description:'绘画、铜器、陶瓷、雕塑、织绣和生活用具，可按文物类别、年代和颜色浏览。',note:'国内官方数字馆藏，支持中文浏览。图像使用和下载须遵循馆方版权说明。'},
 guobo:{title:'中国国家博物馆 · 藏品',url:'https://www.chnmuseum.cn/zp/',description:'古代器物、雕塑、书画和历史文物，适合练习形体、纹样、器物结构和材质。',note:'国内官方馆藏入口，支持中文浏览。请查看藏品页面的图像使用条件。'},
 shetu:{title:'摄图网 · 摄影图库',url:'https://699pic.com/',description:'中文搜索人物、动物、静物、风景、建筑、花卉等摄影图片。',note:'国内摄影素材站，支持中文浏览。部分高清下载需要登录、会员或授权。'},
 pexels:{title:'Pexels 中文图库',url:'https://www.pexels.com/zh-cn/',description:'摄影图片和视频，适合人物、环境和生活物体参考。',note:'中文界面。访问速度取决于网络；下载与使用按 Pexels 许可执行。'},
 pixabay:{title:'Pixabay 中文图库',url:'https://pixabay.com/zh/',description:'摄影、插画、动物、植物与自然风景，下载后可导入本程序练习。',note:'中文界面。访问速度取决于网络；请查看图片类型和平台许可。'},
 unsplash:{title:'Unsplash 摄影图库',url:'https://unsplash.com/',description:'高质量人像、自然风景、建筑和静物摄影。',note:'国际摄影图库。建议用英文关键词，按 Unsplash 许可使用。'},
 lineaction:{title:'Line of Action',url:'https://line-of-action.com/',description:'人物动态、动物、手脚、面部表情、静物基础形体和环境练习。本程序的主题分类参考了这些练习方向。',note:'在原网站使用其练习工具。本程序不自动复制该站照片；其图片版权属于各摄影师。'}
};
const networkSources=new Set(['commons','artic-online']);
const state={source:'local',cat:'所有',selected:new Set(),local:[],online:[],query:'',seconds:120,queue:[],index:0,running:false,paused:false,loading:false,remaining:120,deadline:0,token:0,gray:false,mirror:false,completed:new Set(),searchToken:0,continuation:null};
let audioContext,toastTimer,searchController;
function toast(text){$('toast').textContent=text;$('toast').hidden=false;clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('toast').hidden=true,4500)}
function list(){const extra=window.USER_LIBRARY||[];if(state.source==='my-local')return [...extra.filter(x=>x.collection==='personal'),...state.local];if(state.source==='world')return [...(window.MASTERPIECES||[]),...extra.filter(x=>x.collection==='world')];if(state.source==='builtin')return [...(window.BUILTIN||[]),...extra.filter(x=>x.collection==='photos')];if(state.source==='artic-local')return [...(window.ARTIC||[]),...extra.filter(x=>x.collection==='artic')];if(state.source==='local')return [...(window.BUILTIN||[]),...(window.ARTIC||[]),...(window.MASTERPIECES||[]),...extra,...state.local];return portals[state.source]?[]:state.online}
function visible(){const medium=$('medium').value,style=$('artStyle').value;return list().filter(x=>(state.source!=='world'||style==='all'||x.style===style)&&(state.cat==='所有'||x.cat===state.cat)&&(medium==='all'||x.medium===medium)&&(networkSources.has(state.source)||!state.query||[x.title,x.credit,x.cat,...x.tags||[]].join(' ').toLowerCase().includes(state.query.toLowerCase())))}
function chosen(){return visible().filter(x=>state.selected.has(x.id))}
function textOnly(s){return new DOMParser().parseFromString(s||'','text/html').body.textContent||''}
function safeURL(value){try{const u=new URL(value);return /^https?:$/.test(u.protocol)?u.href:null}catch{return null}}
function format(seconds){const n=Math.max(0,Math.ceil(seconds));return `${String(Math.floor(n/60)).padStart(2,'0')}:${String(n%60).padStart(2,'0')}`}
function shuffled(a){a=a.slice();for(let i=a.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a}
function seconds(){return state.seconds==='custom'?Number($('customSeconds').value):state.seconds}
function summary(){const n=chosen().length;const count=$('sessionCount').value==='all'?n:Math.min(n,Number($('sessionCount').value));$('selectedInfo').textContent=`已选择 ${n} 张 · 本次练习 ${count} 张`;const total=count*seconds();$('durationInfo').textContent=Number.isFinite(total)?(total<60?`约 ${Math.round(total)} 秒`:`约 ${Math.round(total/60*10)/10} 分钟`):'请设置有效时间';$('startBtn').disabled=!n}
function render(){
 updateFolderActions();
 const portal=portals[state.source],online=networkSources.has(state.source),items=visible();
 $('categoryTitle').textContent=portal?portal.title:state.cat==='所有'?(state.source==='world'?'世界名画精选':'所有参考'):state.cat+'参考';$('countBadge').textContent=portal?'浏览入口':`${items.length} 张参考`;
 $('librarySubtitle').textContent=portal?'打开原站浏览，选择图片后导入练习。':state.source==='world'?'世界名画与新增参考 · 可按作者、题材和艺术风格筛选':state.source==='my-local'?'存放在“我的参考图”文件夹中的图片 · 刷新后自动加入':state.source==='artic-local'?'10 类，每类 5 张 · 芝加哥艺术馆公共领域馆藏':state.source==='local'?'G盘本地参考图 · 照片与艺术馆作品一起练习':'挑选今天想画的主题，然后开始。';
 $('artStyle').hidden=state.source!=='world';$('onlinePanel').hidden=!(online||portal);$('portalPanel').hidden=!portal;$('medium').hidden=!!portal;$('moreBtn').hidden=!online||!state.continuation;$('selectAll').hidden=!!portal;$('clearSelected').hidden=!!portal;
 $('categories').replaceChildren();cats.forEach((cat,i)=>{const b=document.createElement('button');b.className='category'+(state.cat===cat?' active':'');b.setAttribute('aria-pressed',String(state.cat===cat));const icon=document.createElement('span');icon.textContent=icons[i];const label=document.createElement('span');label.textContent=cat==='所有'?'所有参考':cat;const count=document.createElement('small');count.textContent=portal?'↗':list().filter(x=>cat==='所有'||x.cat===cat).length;b.append(icon,label,count);b.onclick=()=>{state.cat=cat;state.query='';$('search').value='';state.selected.clear();$('status').textContent='';if(networkSources.has(state.source)){state.online=[];state.continuation=null;render();onlineSearch()}else{visible().forEach(x=>state.selected.add(x.id));render()}};$('categories').append(b)});
 $('grid').replaceChildren();items.forEach(item=>{
  const card=document.createElement('article');card.className='card'+(['artic','world'].includes(item.collection)?' artwork':'')+(state.selected.has(item.id)?' selected':'');const frame=document.createElement('div');frame.className='card-image';const choose=document.createElement('button');choose.setAttribute('aria-label','选择 '+item.title);choose.setAttribute('aria-pressed',state.selected.has(item.id));const img=document.createElement('img');img.src=item.src;img.alt=item.title;img.loading='lazy';img.onerror=()=>{img.alt='图片无法加载，请检查文件位置或图片来源';card.classList.add('failed')};choose.append(img);choose.onclick=()=>{state.selected.has(item.id)?state.selected.delete(item.id):state.selected.add(item.id);card.classList.toggle('selected',state.selected.has(item.id));choose.setAttribute('aria-pressed',state.selected.has(item.id));check.textContent=state.selected.has(item.id)?'✓':'';summary()};const check=document.createElement('span');check.className='check';check.textContent=state.selected.has(item.id)?'✓':'';const preview=document.createElement('button');preview.className='preview-btn';preview.textContent='预览 ↗';preview.onclick=()=>previewItem(item);frame.append(choose,check,preview);addFileButton(item,frame);const caption=document.createElement('div');caption.className='card-caption';const title=document.createElement('strong');title.textContent=item.title;title.title=item.title;const cat=document.createElement('span');cat.textContent=item.collection==='world'?(item.artist_zh||'个人图片'):(item.medium||item.cat);cat.title=item.artist||item.medium||item.cat;caption.append(title,cat);card.append(frame,caption);$('grid').append(card);
 });
 if(!items.length&&!portal&&!online)$('status').textContent='当前分类或类型暂无图片。可以切换分类、类型或风格，或导入自己的参考图。';
 summary();updateLinks();if(portal)renderPortal(portal);
}
function previewItem(item){previewFileAction(item);$('previewContext').textContent=item.style?item.style+' · '+(item.practice_tip||''):'';$('previewImage').src=item.src;$('previewTitle').textContent=item.title+' · '+(item.credit||'个人参考图');const url=safeURL(item.source);$('previewSource').hidden=!url;if(url)$('previewSource').href=url;$('previewDialog').showModal()}
function updateLinks(){const q=state.query||themes[state.cat].en;$('unsplashLink').href='https://unsplash.com/s/photos/'+encodeURIComponent(q);$('pexelsLink').href='https://www.pexels.com/zh-cn/search/'+encodeURIComponent(q)+'/';$('pixabayLink').href='https://pixabay.com/zh/images/search/'+encodeURIComponent(q)+'/'}
function renderPortal(portal){$('portalTitle').textContent=portal.title;$('portalDescription').textContent=portal.description;$('portalNote').textContent=portal.note;$('portalLink').href=portal.url;$('portalTags').replaceChildren();themes[state.cat].cn.forEach(keyword=>{const b=document.createElement('button');b.textContent=keyword;b.className='outline';b.onclick=()=>{$('search').value=keyword;state.query=keyword;updateLinks();toast(`可在 ${portal.title} 搜索「${keyword}」`)};$('portalTags').append(b)});if(['pexels','pixabay','unsplash'].includes(state.source))$('portalLink').href=$(state.source+'Link').href;}
async function onlineSearch(more=false){
 searchController?.abort();searchController=new AbortController();const controller=searchController,token=++state.searchToken;const timeout=setTimeout(()=>controller.abort(),25000),requestedCat=state.cat,requestedSource=state.source;state.query=$('search').value.trim();$('status').textContent='正在搜索 '+(requestedSource==='commons'?'Wikimedia Commons':'芝加哥艺术馆')+'…';$('searchBtn').disabled=true;$('moreBtn').disabled=true;updateLinks();
 try{
  let items,continuation;
  if(requestedSource==='artic-online'){
   const translated={'人物':'figure','肖像':'portrait','手':'hand','脚':'feet','足部':'feet','动物':'animal','静物':'still life','风景':'landscape','建筑':'architecture','花卉':'flowers','雕塑':'sculpture'};
   const q=translated[state.query]||state.query;
   const must=q?[{multi_match:{query:q,fields:['title^3','artist_display'],operator:'and'}}]:[{bool:{should:themes[requestedCat].artic.map(term=>({match_phrase:{title:term}})),minimum_should_match:1}}];
   const params={query:{bool:{filter:[{term:{is_public_domain:true}},{exists:{field:'image_id'}}],must}},fields:'id,title,artist_display,date_display,image_id,is_public_domain,artwork_type_title',limit:30,page:more?state.continuation:1};
   const res=await fetch('https://api.artic.edu/api/v1/artworks/search?'+new URLSearchParams({params:JSON.stringify(params)}),{signal:controller.signal});if(!res.ok)throw Error('HTTP '+res.status);const data=await res.json();if(data.error)throw Error(data.error);const base=data.config?.iiif_url||'https://www.artic.edu/iiif/2';items=(data.data||[]).filter(x=>x.image_id&&x.is_public_domain).map(x=>({id:'artic-online-'+x.id,cat:requestedCat==='所有'?'综合':requestedCat,title:x.title,src:`${base}/${x.image_id}/full/843,/0/default.jpg`,source:'https://www.artic.edu/artworks/'+x.id,credit:(x.artist_display||'')+' · '+(x.date_display||'')+' · 公共领域 / CC0',medium:mediumFor(x.artwork_type_title)}));continuation=data.pagination?.next_url?(data.pagination.current_page+1):null;
  }else{
   const q=state.query||themes[requestedCat].en;const params=new URLSearchParams({action:'query',format:'json',origin:'*',generator:'search',gsrsearch:q+' filetype:bitmap',gsrnamespace:'6',gsrlimit:'30',prop:'imageinfo',iiprop:'url|extmetadata|mime|size',iiurlwidth:'1400'});if(more&&state.continuation)Object.entries(state.continuation).forEach(([k,v])=>params.set(k,v));const res=await fetch('https://commons.wikimedia.org/w/api.php?'+params,{signal:controller.signal});if(!res.ok)throw Error('HTTP '+res.status);const data=await res.json();if(data.error)throw Error(data.error.info);items=Object.values(data.query?.pages||{}).sort((a,b)=>(a.index||0)-(b.index||0)).flatMap(p=>{const i=p.imageinfo?.[0];if(!i||!/^image\/(jpeg|png|webp)$/.test(i.mime)||i.width<300||i.height<300)return [];return [{id:'commons-'+p.pageid,cat:requestedCat==='所有'?'综合':requestedCat,title:p.title.replace(/^File:/,'').replace(/\.[^.]+$/,''),src:i.thumburl||i.url,source:i.descriptionurl,credit:textOnly(i.extmetadata?.Artist?.value).slice(0,100)+' · '+textOnly(i.extmetadata?.LicenseShortName?.value),medium:'未分类'}]});continuation=data.continue||null;
  }
  if(token!==state.searchToken||state.source!==requestedSource)return;const existing=more?state.online:[];state.online=[...existing,...items.filter(x=>!existing.some(y=>y.id===x.id))];state.continuation=continuation;if(!more)state.selected.clear();$('status').textContent=items.length?(requestedSource==='artic-online'?'已找到馆藏作品。如原图服务进行访问验证，可改用已下载的“芝加哥艺术馆 · 本地馆藏”。':'搜索完成。先预览、选择适合自己的参考图，再开始练习。'):'没有找到可用图片，请换英文关键词或切换本地图库。';render();
 }catch(e){if(token!==state.searchToken)return;$('status').textContent='联网图库暂时无法访问。可重试，或通过国内图库入口浏览；G盘本地图库仍可离线使用。'}finally{clearTimeout(timeout);if(token===state.searchToken){$('searchBtn').disabled=false;$('moreBtn').disabled=false}}
}
function mediumFor(type){if(type==='Photograph')return '摄影';if(type==='Painting')return '绘画';if(['Print','Drawing and Watercolor'].includes(type))return '素描与版画';if(type==='Sculpture')return '雕塑';return '器物'}
function changeSource(value){searchController?.abort();state.source=value;$('source').value=value;state.query='';state.online=[];state.continuation=null;state.selected.clear();$('search').value='';$('medium').value='all';$('artStyle').value='all';$('status').textContent='';++state.searchToken;$('searchBtn').disabled=false;if(!list().some(x=>state.cat==='所有'||x.cat===state.cat)&&!networkSources.has(state.source)&&!portals[state.source])state.cat='所有';visible().forEach(x=>state.selected.add(x.id));render();if(networkSources.has(state.source))onlineSearch()}
$('source').onchange=()=>changeSource($('source').value);
function runSearch(){state.query=$('search').value.trim();$('status').textContent='';if(networkSources.has(state.source))onlineSearch();else render()}
$('searchBtn').onclick=runSearch;$('search').onkeydown=e=>{if(e.key==='Enter')runSearch()};$('search').oninput=()=>{if(!networkSources.has(state.source))runSearch();else{state.query=$('search').value.trim();updateLinks()}};$('medium').onchange=()=>{$('status').textContent='';render()};
$('selectAll').onclick=()=>{visible().forEach(x=>state.selected.add(x.id));render()};$('clearSelected').onclick=()=>{state.selected.clear();render()};$('moreBtn').onclick=()=>onlineSearch(true);
$('presets').onclick=e=>{const b=e.target.closest('[data-seconds]');if(!b)return;state.seconds=b.dataset.seconds==='custom'?'custom':Number(b.dataset.seconds);$('presets').querySelectorAll('button').forEach(x=>x.classList.toggle('active',x===b));$('customRow').hidden=state.seconds!=='custom';summary()};$('customSeconds').oninput=summary;$('sessionCount').onchange=summary;
$('helpBtn').onclick=()=>$('helpDialog').showModal();document.querySelectorAll('[data-close]').forEach(b=>b.onclick=()=>$(b.dataset.close).close());document.querySelectorAll('dialog').forEach(d=>d.addEventListener('click',e=>{if(e.target===d&&d.id!=='finishDialog'){const r=d.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)d.close()}}));
function uid(){return crypto.randomUUID?.()||('import-'+Date.now()+'-'+Math.random().toString(36).slice(2))}
async function importFiles(input){const chosenCat=state.cat==='所有'?'静物与器物':state.cat;let n=0;const importToken=++state.searchToken;searchController?.abort();$('status').textContent='正在读取图片…';for(const file of input.files){if(!/^image\//.test(file.type)||file.type==='image/svg+xml')continue;const src=URL.createObjectURL(file);try{await loadImage(src);const inferred=cats.find(cat=>cat!=='所有'&&file.webkitRelativePath?.split('/').includes(cat));state.local.push({id:'local-'+uid(),cat:inferred||chosenCat,title:file.name,src,medium:'未分类',credit:'手动导入图片 · 仅在本次页面保留'});n++}catch{URL.revokeObjectURL(src)}}if(n){if(input=== $('folderInput'))state.cat='所有';changeSource('local');toast(`已导入 ${n} 张图片。本次页面关闭后需重新导入。`)}else{$('status').textContent='';toast('没有可读取的图片，请选择 JPG、PNG 或 WebP。')}input.value=''}
$('importBtn').onclick=()=>$('fileInput').click();$('folderBtn').onclick=()=>$('folderInput').click();$('fileInput').onchange=()=>importFiles($('fileInput'));$('folderInput').onchange=()=>importFiles($('folderInput'));$('portalImportBtn').onclick=()=>$('fileInput').click();$('copyKeywordBtn').onclick=async()=>{const keyword=state.query||themes[state.cat].cn.join(' ');try{await navigator.clipboard.writeText(keyword);toast('已复制：'+keyword)}catch{toast('请在图库搜索：'+keyword)}};
$('urlBtn').onclick=()=>$('urlDialog').showModal();$('addUrlsBtn').onclick=()=>{const urls=$('urlInput').value.split(/\r?\n/).map(x=>x.trim()).filter(Boolean),valid=urls.map(safeURL).filter(x=>x&&x.startsWith('https:'));if(!valid.length){toast('请输入有效的 HTTPS 图片直链');return}const cat=state.cat==='所有'?'静物与器物':state.cat;valid.forEach(src=>state.local.push({id:'url-'+uid(),cat,title:'联网参考 · '+(state.local.length+1),src,source:src,medium:'未分类',credit:'自选图片 · 来源许可请查看原站'}));changeSource('local');$('urlDialog').close();$('urlInput').value='';toast(`已添加 ${valid.length} 张参考图，需联网加载。`)};




// Fixed offline art pack: populate searchable style choices once.
for(const style of [...new Set((window.MASTERPIECES||[]).map(x=>x.style))].sort((a,b)=>a.localeCompare(b,'zh'))){const option=document.createElement('option');option.value=style;option.textContent=style+' · '+window.MASTERPIECES.filter(x=>x.style===style).length;$('artStyle').append(option)}
$('artStyle').onchange=()=>{$('status').textContent='';render()};

