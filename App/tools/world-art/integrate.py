"""Add the curated pack to the existing local application."""
from pathlib import Path
B=Path(__file__).resolve().parents[2]
index=B/'index.html';s=index.read_text(encoding='utf-8-sig')
assert 'id="artStyle"' not in s
s=s.replace('<option value="builtin">','<option value="world">世界名画 · 100幅</option><option value="builtin">',1)
s=s.replace('<button id="selectAll"','<select id="artStyle" aria-label="艺术风格" hidden><option value="all">所有艺术风格</option></select><button id="selectAll"',1)
s=s.replace('<p id="previewTitle"></p>','<p id="previewTitle"></p><p id="previewContext" class="muted"></p>',1)
s=s.replace('?v=3','?v=20261015')
index.write_text(s,encoding='utf-8')
p=B/'library.js';s=p.read_text(encoding='utf-8-sig')
s=s.replace("'雕塑与形体'];","'雕塑与形体','抽象与构成'];",1)
s=s.replace("'✿','◈'];","'✿','◈','▧'];",1)
s=s.replace("const themes={","const themes={\n '抽象与构成':{cn:['几何','线条','色块','平衡','节奏'],en:'abstract composition',artic:['composition','abstract']},",1)
start=s.index('function list(){');end=s.index('\nfunction visible()',start)
s=s[:start]+"function list(){if(state.source==='world')return window.MASTERPIECES||[];if(state.source==='builtin')return window.BUILTIN||[];if(state.source==='artic-local')return window.ARTIC||[];if(state.source==='local')return [...(window.BUILTIN||[]),...(window.ARTIC||[]),...(window.MASTERPIECES||[]),...state.local];return portals[state.source]?[]:state.online}"+s[end:]
s=s.replace("const medium=$('medium').value;return list().filter(x=>", "const medium=$('medium').value,style=$('artStyle').value;return list().filter(x=>(state.source!=='world'||style==='all'||x.style===style)&&",1)
s=s.replace("state.cat==='所有'?'所有参考':", "state.cat==='所有'?(state.source==='world'?'世界名画精选':'所有参考'):",1)
s=s.replace("state.source==='artic-local'?'10 类", "state.source==='world'?'100幅开放授权名画 · 跨越时代、地域与画风':state.source==='artic-local'?'10 类",1)
s=s.replace(" $('onlinePanel').hidden=", " $('artStyle').hidden=state.source!=='world';$('onlinePanel').hidden=",1)
s=s.replace("item.collection==='artic'?' artwork':'')", "['artic','world'].includes(item.collection)?' artwork':'')",1)
s=s.replace("可以切换类型，或导入自己的参考图。","可以切换分类、类型或风格，或导入自己的参考图。")
s=s.replace("function previewItem(item){", "function previewItem(item){$('previewContext').textContent=item.style?item.style+' · '+(item.practice_tip||''):'';",1)
s=s.replace("$('medium').value='all';", "$('medium').value='all';$('artStyle').value='all';",1)
s+="\n// Fixed offline art pack: populate searchable style choices once.\nfor(const style of [...new Set((window.MASTERPIECES||[]).map(x=>x.style))].sort((a,b)=>a.localeCompare(b,'zh'))){const option=document.createElement('option');option.value=style;option.textContent=style+' · '+window.MASTERPIECES.filter(x=>x.style===style).length;$('artStyle').append(option)}\n$('artStyle').onchange=()=>{$('status').textContent='';render()};\n"
p.write_text(s,encoding='utf-8')
print('Integrated source option, local collection, art styles, Chinese search tags and practice notes.')
