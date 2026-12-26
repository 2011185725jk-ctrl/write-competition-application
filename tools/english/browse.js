'use strict';
const $ = name => document.getElementById(name);
const groups = JSON.parse($('entries').textContent);
const bookmarks = new Map();
const filters = new Map();
const publicBase = '@BASE@en/';
const material = {
  '':'All materials', fulltext:'Full texts', deck:'Slides', speech:'Talk scripts',
  excerpt:'Technical excerpts', showcase:'Project profiles', award_list:'Award lists'
};
const terms = {
  fulltext:'written full text original 全文',
  deck:'presentation visual slides deck defense defence ppt 答辩 路演 演示',
  excerpt:'technical excerpt report compilation documentation 技术文档 节选',
  speech:'script spoken pitch defence defense speech 答辩稿 演讲稿',
  showcase:'profile overview 项目简介 项目介绍 展示 报道',
  award_list:'results award list 名单'
};
const presets = {
  heat:['Heat waves','heat wave','MathWorks Math Modeling Challenge'],
  defense:['AI inference','BUPT',''], robot:['Robotics','robot',''], finance:['Valuation','valuation',''],
  museum:['Museum books','museum',''], pcb:['PCB inspection','PCB','']
};
const icons = {
  paper:'M5 3h10l4 4v14H5ZM14 3v5h5M9 12h6M9 16h5',
  deck:'M3 4h18v12H3ZM8 21l4-5 4 5M7 12l3-3 3 2 4-4',
  save:'M6 3h12v18l-6-4-6 4Z'
};
const fold = s => String(s || '').normalize('NFKD').replace(/[\u0300-\u036f’'“”]/g,'').toLowerCase()
  .replace(/\bmodelling\b/g,'modeling').replace(/\b(?:heatwaves?|heat-waves?)\b/g,'heat wave')
  .replace(/\b(waves|robots|papers|presentations|reports|models|projects|studies|essays|slides|teams|universities)\b/g,m=>m==='studies'?'study':m==='universities'?'university':m.slice(0,-1))
  .replace(/[^a-z0-9+\u3040-\u30ff\u3400-\u9fff]+/g,' ').trim();
const normalize = s => fold(s).split(' ').filter(Boolean);
const contents = groups.map((g,pos)=>{
  const base = fold([g.id,g.event,g.label,g.originalEvent,g.title,g.original,g.org,g.school,g.award,g.originalAward,g.terms,g.year].join(' '));
  const title = fold([g.title,g.original,g.org,g.school].join(' '));
  const words = Object.fromEntries(g.docs.map(d=>[d.key, fold([terms[d.kind],d.label,
    d.kind==='fulltext'?(d.label.startsWith('Report')?'研究报告':'论文 paper'):''].join(' '))]));
  const kinds = g.docs.map(d=>d.kind);
  return {g,pos,base,title,words,paired:kinds.includes('deck')&&(kinds.includes('fulltext')||kinds.includes('excerpt'))};
});
let results=[], shown=0, pinned='';
function add(parent,tag,text,cls=''){
  const el=document.createElement(tag);
  el.textContent=text; el.className=cls; parent.append(el);
  return el;
}
function symbol(parent,name){
  const ns='http://www.w3.org/2000/svg';
  const svg=document.createElementNS(ns,'svg');
  for(const [attr,value] of Object.entries({viewBox:'0 0 24 24',fill:'none',stroke:'currentColor',
    'stroke-width':'1.8','stroke-linejoin':'round','stroke-linecap':'round','aria-hidden':'true'})) svg.setAttribute(attr,value);
  const path=document.createElementNS(ns,'path');
  path.setAttribute('d',icons[name]); svg.append(path); parent.prepend(svg);
}
function anchor(parent,text,url,cls=''){
  const dest = new URL(url);
  if(dest.protocol!=='https:'||dest.username||dest.password)return;
  const a=add(parent,'a',text,cls);
  a.href=dest.href; a.target='_blank'; a.rel='noreferrer noopener';
  return a;
}
function copyable(btn,source){
  const label=btn.textContent;
  let timer;
  btn.onclick=async()=>{
    const text=source();
    try {
      await navigator.clipboard.writeText(text);
      clearTimeout(timer);
      btn.textContent='Copied'; $('notice').textContent='Copied to clipboard';
      timer=setTimeout(()=>{btn.textContent=label},1600);
    } catch {
      let field=btn.parentElement.querySelector('textarea');
      if(!field){
        field=add(btn.parentElement,'textarea','');
        field.readOnly=true; field.rows=3;
      }
      field.setAttribute('aria-label',label+' manually');
      field.value=text; field.focus(); field.select();
      $('notice').textContent='Select and copy the text manually';
    }
  };
}
function describe(g){
  const text=[g.original,g.school, g.originalEvent+' · '+g.year+' · '+g.originalAward].filter(Boolean);
  if(g.title!==g.original)text.push('Topic: '+g.title);
  if(g.note)text.push('Reading note: '+g.note);
  for(const d of g.docs)text.push(d.label+' — '+d.url);
  for(const url of new Set(g.docs.map(d=>d.proof)))text.push('Award source — '+url);
  return text.join('\n');
}
function listText(){
  return 'Competition Assistant | Reading list\n\n'+[...bookmarks.values()].map(describe).join('\n\n')+
    '\n\nSource index: @BASE@\nSkill: @REPO@\nCredit each work to its original authors. Check the source before citing.\n';
}
function setupPrompt(){
  const listed=bookmarks.size>0;
  $('task').textContent=listed?
    'Compare the entries on my reading list using only the public material available. For each, show the award evidence, the main claim, the supporting figure or table and the page number if present. Mention any missing originals.':
    'Compare the three 2025 MathWorks Math Modeling Challenge solutions about heat waves. Show where each team tested its predictions. Link each observation to the source and page, and flag any missing evidence.';
  $('copyTask').textContent=listed?'Copy prompt and list':'Copy prompt';
  $('setup').querySelectorAll('textarea').forEach(el=>el.remove());
  $('setup').showModal();
}
function resources(parent,group){
  const wrap=add(parent,'div','','links');
  for(const d of group.docs){
    const a=anchor(wrap,d.label,d.url,'source');
    if(a)symbol(a,d.kind==='deck'?'deck':'paper');
  }
  const seen=new Set(group.docs.map(d=>d.url));
  for(const {proof} of group.docs){
    if(!seen.has(proof)){
      anchor(wrap,'Award source ↗',proof);
      seen.add(proof);
    }
  }
}
function bookmarkState(btn,g){
  const saved=bookmarks.has(g.id);
  btn.textContent=saved?'Saved':'Save';
  btn.setAttribute('aria-pressed',String(saved));
  btn.setAttribute('aria-label',(saved?'Remove from reading list: ':'Save to reading list: ')+g.title);
  symbol(btn,'save');
  $('reading').textContent='Reading list ('+bookmarks.size+')';
}
function toggle(btn,g){
  if(bookmarks.has(g.id))bookmarks.delete(g.id);
  else bookmarks.set(g.id,g);
  bookmarkState(btn,g);
  $('notice').textContent=bookmarks.size+' saved';
}
function populateShelf(){
  $('saved').replaceChildren();
  $('shelf').querySelectorAll('textarea').forEach(el=>el.remove());
  $('explain').textContent=bookmarks.size?
    'Save a text copy before closing this page. It includes source links and reading notes.':
    'Choose Save under an entry to collect its materials. The list stays in this tab until you close or reload the page.';
  $('export').hidden=!bookmarks.size;
  for(const g of bookmarks.values()){
    const li=add($('saved'),'li','');
    const row=add(li,'div','','row');
    add(row,'strong',g.title);
    const button=add(row,'button','Remove');
    button.setAttribute('aria-label','Remove '+g.title);
    add(li,'p',[g.year,g.org,g.label].filter(Boolean).join(' · '));
    if(g.note)add(li,'p',g.note);
    resources(li,g);
    button.onclick=()=>{
      bookmarks.delete(g.id);
      const item=$('save-'+g.id);
      if(item)bookmarkState(item,g);
      $('reading').textContent='Reading list ('+bookmarks.size+')';
      populateShelf();
      ($('saved').querySelector('button')||$('shelf').querySelector('.close')).focus();
    };
  }
}
function card(g){
  const item=add($('list'),'article','');
  const top=add(item,'div','','tags');
  add(top,'span',g.year+' · '+g.label);
  add(top,'span',g.award,'award');
  const title=add(item,'h3',g.title); title.id='title-'+g.id;
  item.setAttribute('aria-labelledby',title.id);
  if(g.org)add(item,'p',g.org,'meta');
  if(g.note)add(item,'p',g.note,g.id.startsWith('cc12-')?'note muted':'note');
  resources(item,g);
  const aux=add(item,'div','','aux');
  const detail=add(aux,'details','');
  add(detail,'summary','Original title & sources');
  const folder=add(detail,'div','','folder');
  add(folder,'strong',g.original);
  add(folder,'p',[g.school,g.originalEvent,g.year,g.originalAward].filter(Boolean).join(' · '));
  if(g.id==='cc19-bupt-deck')add(folder,'p','Entry 515501, BUPT-ParCIS, track SH-05. The public compilation contains forms and certificates too. The excerpt covers pages 7–42. Use the team’s material only for study and competition exchange.');
  if(g.id==='inno2021-xmx')add(folder,'p','The seventh China International “Internet+” competition. Check attachment 1, gold entry 86 and creativity award D11. Only an edited speech is available here.');
  if(g.docs.some(d=>d.kind==='showcase'))add(folder,'p','This source gives context or results. It does not establish what the full submission contained.');
  if(g.id.startsWith('cfa-'))add(folder,'p','Find the school under the '+g.year+' Global Final on the CFA Institute page. Slide decks may include backup material.');
  for(const page of new Set(g.docs.map(d=>d.page))){
    const origin=new URL(page).hostname.replace(/^www\./,'');
    const labels=g.docs.filter(d=>d.page===page).map(d=>d.label.split(' · ')[0]);
    anchor(folder,origin+' · '+labels.join(' & ')+' ↗',page);
  }
  copyable(add(folder,'button','Copy source notes'),()=>describe(g));
  copyable(add(folder,'button','Copy project link'),()=>publicBase+'#case-'+g.id);
  const save=add(aux,'button','','save');save.id='save-'+g.id;
  bookmarkState(save,g);save.onclick=()=>toggle(save,g);
  return title;
}
function nextPage(advance=false){
  const part=results.slice(shown,shown+6);
  const targets=part.map(x=>card(x.g));
  shown+=part.length;
  $('more').hidden=shown>=results.length;
  if(advance && targets.length){targets[0].tabIndex=-1;targets[0].focus({preventScroll:false})}
}
function contains(text,key){
  if(/^[a-z0-9]{1,3}$/.test(key))return (' '+text+' ').includes(' '+key+' ');
  if(/^[a-z]/.test(key))return (' '+text).includes(' '+key);
  return text.includes(key);
}
function search(locked=false){
  if(locked!==true && pinned){
    pinned='';
    try {history.replaceState(null,'',location.href.split('#')[0])} catch {}
  }
  $('pinned').hidden=!pinned;
  $('chinese').href='@BASE@'+(pinned?'#case-'+pinned:'');
  const keys=normalize($('query').value);
  const event=$('event').value,year=$('year').value,kind=$('kind').value,paired=$('pairs').checked;
  const matches=[];
  for(const item of contents){
    const {g,base,title,words}=item;
    if((pinned&&pinned!==g.id)||(event&&g.event!==event)||(year&&g.year!==year)||(paired&&!item.paired))continue;
    let score=0,valid=true;
    for(const key of keys){
      if(contains(title,key))score+=9;
      else if(contains(base,key))score+=5;
      else if(Object.values(words).some(text=>contains(text,key)))score+=2;
      else{valid=false;break}
    }
    if(valid)matches.push({g,score,pos:item.pos});
  }
  const eligible=(g,k)=>!k||g.docs.some(m=>m.kind===k);
  for(const [k,{btn,badge,option}] of filters){
    const count=matches.filter(m=>eligible(m.g,k)).length;
    badge.textContent=String(count);
    btn.setAttribute('aria-pressed',String(k===kind));
    option.textContent=material[k]+' ('+count+')';
  }
  results=matches.filter(m=>eligible(m.g,kind)).sort((a,b)=>
    ($('sort').value==='latest'?Number(b.g.year)-Number(a.g.year):0)||b.score-a.score||a.pos-b.pos);
  $('count').textContent=results.length+(results.length===1?' project':' projects');
  $('reset').disabled=!(event||year||kind||paired||$('query').value||pinned||$('sort').value);
  $('list').replaceChildren();shown=0;nextPage();
  $('none').hidden=!!results.length;
}
function clearInput(){
  for(const id of ['query','event','year','kind','sort'])$(id).value='';
  $('pairs').checked=false;
}
function reset(){clearInput(); search(); $('query').focus()}
function example(key){
  if(!Object.hasOwn(presets,key))return;
  clearInput(); const [,q,event]=presets[key]; $('query').value=q;$('event').value=event;
  search();
}
function fromHash(){
  const key=location.hash.slice(1);
  if(Object.hasOwn(presets,key)){example(key);return}
  const found=key.startsWith('case-')&&groups.find(g=>g.docs.some(d=>d.key===key.slice(5)));
  clearInput();pinned=found?found.id:'';search(true);
}
for(const [k,label] of Object.entries(material)){
  if(k&&!groups.some(g=>g.docs.some(d=>d.kind===k)))continue;
  const btn=add($('facets'),'button',label,'choice');
  const badge=add(btn,'span','');
  const option=add($('kind'),'option',label);option.value=k;
  filters.set(k,{btn,badge,option});
  btn.onclick=()=>{$('kind').value=k;search()};
}
for(const event of [...new Set(groups.map(g=>g.event))].sort())add($('event'),'option',event).value=event;
for(const y of [...new Set(groups.map(g=>g.year))].sort().reverse())add($('year'),'option',y).value=y;
for(const key of ['heat','defense','robot','finance'])add($('examples'),'button',presets[key][0]).onclick=()=>example(key);
for(const id of ['event','year','kind','pairs','sort'])$(id).onchange=()=>search();
for(const id of ['reset','back','emptyReset'])$(id).onclick=reset;
$('query').oninput=e=>{if(!e.isComposing)search()};
$('query').oncompositionend=()=>search();
$('query').onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing)$('search').click()};
$('search').onclick=()=>{search();$('count').scrollIntoView({block:'nearest'})};
$('more').onclick=()=>nextPage(true);
$('reading').onclick=()=>{populateShelf();$('shelf').showModal()};
$('install').onclick=setupPrompt;
for(const dialog of document.querySelectorAll('dialog'))dialog.querySelector('.close').onclick=()=>dialog.close();
$('useList').onclick=()=>{$('shelf').close();setupPrompt()};
copyable($('copyCommand'),()=>$('command').textContent);
copyable($('copyTask'),()=>$('task').textContent+(bookmarks.size?'\n\n'+listText():''));
copyable($('copyList'),listText);
$('download').onclick=()=>{
  const url=URL.createObjectURL(new Blob(['\ufeff',listText()],{type:'text/plain;charset=utf-8'}));
  const a=document.createElement('a');a.href=url;a.download='competition-reading-list.txt';
  document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),2500);
};
window.addEventListener('hashchange',fromHash);
fromHash();
