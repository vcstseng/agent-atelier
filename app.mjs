import {compose} from './composer.mjs';
const $ = id => document.getElementById(id);
const defaults = ['evidence-map','playful-explore','perspective-shift'];
let library, selected = [...defaults], current, group = 'all', dragging;
const node = (tag, cls, text) => {const e=document.createElement(tag); if(cls)e.className=cls; if(text!==undefined)e.textContent=text; return e;};
function notify(message){$('toast').textContent=message;}
function read(title, content){$('reading-title').textContent=title; $('reading-content').replaceChildren(content); $('reading-dialog').showModal();}
function fullPrompt(){const pre=node('pre','full-prompt',current.prompt);pre.tabIndex=0;read('Your portable prompt',pre);}
function update(){
  current=compose(library,selected,$('task').value);
  $('selected-count').textContent=selected.length;
  $('dialog-selected-count').textContent=`${selected.length} skills selected`;
  $('preview-excerpt').textContent=library.agent.systemPrompt;
  $('prompt-length').textContent=`${current.prompt.length.toLocaleString()} characters · 完整指令`;
  const extra=current.loaded.filter(s=>!selected.includes(s));
  $('dependency-note').textContent=extra.length?`＋${extra.length} 必要相依技能`:selected.length?'已載入技能全文':'尚未載入技能全文';
  $('selected-skills').replaceChildren(...selected.map((slug,i)=>{
    const s=library.skills.find(s=>s.slug===slug),li=node('li','skill-row');li.draggable=true;li.dataset.slug=slug;
    li.append(node('span','drag-handle','⠿'),node('span','skill-name',s.name));
    for(const [label,symbol,fn,disabled] of [
      [`上移 ${s.name}`,'↑',()=>move(i,i-1),i===0],
      [`下移 ${s.name}`,'↓',()=>move(i,i+1),i===selected.length-1],
      [`移除 ${s.name}`,'×',()=>toggle(slug),false]
    ]){const b=node('button',symbol==='×'?'':'move-button',symbol);b.setAttribute('aria-label',label);b.disabled=disabled;b.onclick=fn;li.append(b);}
    li.ondragstart=e=>{dragging=i;li.classList.add('dragging');e.dataTransfer.setData('text/plain',slug);};
    li.ondragend=()=>li.classList.remove('dragging');li.ondragover=e=>e.preventDefault();li.ondrop=e=>{e.preventDefault();if(Number.isInteger(dragging))move(dragging,i);dragging=undefined;};
    return li;
  }));
  if(!selected.length)$('selected-skills').append(node('li','empty','尚未選技能。匯出將包含人物核心與用途索引；加入技能才會載入其完整指令。'));
  renderSkills();
}
function move(from,to){if(to<0||to>=selected.length)return;selected.splice(to,0,...selected.splice(from,1));update();}
function toggle(slug){selected=selected.includes(slug)?selected.filter(s=>s!==slug):[...selected,slug];update();}
function matchesGroup(s){if(group==='all')return true;if(group==='life')return s.family==='soft'||['meaning-and-memory','play-and-delight','presence-and-attunement','ritual-and-transition','uncertainty-and-perspective'].includes(s.categoryId);if(group==='reason')return ['discovery','research','data','reasoning','knowledge'].includes(s.categoryId)&&s.family!=='soft';if(group==='create')return ['product','writing','visual'].includes(s.categoryId);return ['engineering','execution'].includes(s.categoryId);}
function renderSkills(){
  const q=$('skill-search').value.trim().toLowerCase();
  const results=library.skills.filter(s=>matchesGroup(s)&&`${s.name} ${s.slug} ${s.description} ${s.category}`.toLowerCase().includes(q));
  $('skill-results-count').textContent=`${results.length} / ${library.skills.length} skills`;
  $('skill-results').replaceChildren(...results.map(s=>{
    const row=node('article','library-skill'),info=node('div'),title=node('h3','',s.name);title.append(node('span','slug',s.slug));info.append(title,node('p','',s.description));
    const details=node('details');const summary=node('summary','','Read instructions');const pre=node('pre','full-prompt',s.instruction);details.append(summary,pre);info.append(details);
    const on=selected.includes(s.slug),button=node('button',on?'is-selected':'',on?'Added ✓':'+ Add');button.setAttribute('aria-label',`${on?'移除':'加入'} ${s.name}`);button.setAttribute('aria-pressed',String(on));button.onclick=()=>toggle(s.slug);row.append(info,button);return row;
  }));
  if(!results.length)$('skill-results').append(node('p','empty','沒有符合的技能，試試其他關鍵字或分類。'));
}
function download(content,name,type){const url=URL.createObjectURL(new Blob([content],{type}));const a=node('a');a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);}
function openLibrary(){$('skill-dialog').showModal();$('skill-search').focus();}
document.querySelectorAll('.close-dialog').forEach(b=>b.onclick=()=>b.closest('dialog').close());
const actions=[...document.querySelectorAll('[data-export]'),$('copy-button'),$('preview-button'),$('add-skill'),$('add-more'),$('download-config'),$('source-button'),$('reset-button')];
actions.forEach(b=>b.disabled=true);
try{
  const response=await fetch('./data/library.json');if(!response.ok)throw Error(`HTTP ${response.status}`);library=await response.json();
  update();actions.forEach(b=>b.disabled=false);$('library-count').textContent=library.skills.length;
  $('task').addEventListener('input',update);$('skill-search').addEventListener('input',renderSkills);
  $('skill-filters').onclick=e=>{const button=e.target.closest('[data-group]');if(!button)return;group=button.dataset.group;document.querySelectorAll('[data-group]').forEach(b=>{b.classList.toggle('active',b===button);b.setAttribute('aria-pressed',String(b===button));});renderSkills();};
  $('add-skill').onclick=$('add-more').onclick=openLibrary;
  $('preview-button').onclick=fullPrompt;
  $('copy-button').onclick=async()=>{try{await navigator.clipboard.writeText(current.prompt);notify('完整 prompt 已複製。');}catch{notify('瀏覽器未允許複製，請在完整指令視窗手動選取，或匯出 .txt。');fullPrompt();}};
  document.querySelectorAll('[data-export]').forEach(b=>b.onclick=()=>{download(current.prompt,'nadia-portable-prompt.txt','text/plain;charset=utf-8');notify('已匯出完整 prompt，含必要相依技能。');});
  $('download-config').onclick=()=>download(JSON.stringify({schemaVersion:1,libraryVersion:library.version,character:'nadia',agent:library.agent.slug,selectedSkills:selected,task:$('task').value},null,2),'nadia-configuration.json','application/json');
  $('reset-button').onclick=()=>{selected=[...defaults];$('task').value='';update();notify('已恢復預設技能。');};
  $('source-button').onclick=()=>{
    const p=library.agent,section=node('section','reading-section');
    section.append(node('h3','','Historical inspiration'),node('p','',p.sourceBasis),node('h3','','Design adaptation'),node('p','',p.designAdaptation),node('h3','','Working loop'),node('p','',p.operatingLoop.instruction),node('h3','','Library reference'));
    for(const source of p.sources){const link=node('a','',source.title);link.href=source.url;link.target='_blank';link.rel='noopener noreferrer';section.append(link);}
    section.append(node('p','',`來源檢視狀態：${p.sourceStatus}。此處沿用已凍結資料的來源紀錄，未宣稱重新驗證史料。`));
    const ref=node('a','','Read original reference record ↗');ref.href='data/marie-curie-reference.md';ref.target='_blank';ref.rel='noopener';section.append(ref);read('The mind behind Nadia',section);
  };
  $('nadia-select').onclick=()=>document.querySelector('.character-stage').scrollIntoView({block:'start'});
  $('character-search').oninput=()=>{const q=$('character-search').value.trim().toLowerCase();const match=['nadia','marie curie','瑪麗','居禮','science'].some(s=>s.includes(q));$('nadia-select').hidden=!match;$('no-character').hidden=match;};
  for(const id of ['all-characters','science-filter'])$(id).onclick=()=>{for(const other of ['all-characters','science-filter']){$(other).classList.toggle('active',other===id);$(other).setAttribute('aria-pressed',String(other===id));}};
}catch(error){$('preview-excerpt').classList.add('loading-error');$('preview-excerpt').textContent=`技能資料載入失敗，請重新整理頁面。${error.message}`;notify('尚未載入資料，無法匯出。');console.error(error);}
$('about-button').onclick=()=>{const section=node('section','reading-section');section.append(node('h3','','A mind, not a mask.'),node('p','','Agent Atelier 將人物的判斷方法，與可自由配置的技能結合。這一版只有一位角色：Nadia。她的思考核心來自 v0.2.1 資料庫的瑪麗・居禮啟發 agent；名字、形象與年齡是原創設定，肖像由 AI 生成。'),node('h3','','Take the method with you.'),node('p','','選擇的技能會載入完整指令，必要相依技能自動展開。複製或下載後，交給有相應工具的 AI 使用。網站本身不執行模型、不儲存個人記憶，也不會把輸入傳到伺服器。'),node('p','','更換技能不會修改已凍結的人物核心。此試作版未宣稱所有組合都經過行為驗證。'));read('About Agent Atelier',section);};
