(() => {
  'use strict';
  const el=id=>document.getElementById(id);
  const read=id=>JSON.parse(el(id).textContent);
  const meta=read('info'),index=AwardIndex.init(read('roster'),meta);
  const q=el('q'),series=el('series'),edition=el('edition'),award=el('award'),linked=el('linked');
  const picks=new Set(),size=12,examples={compare:'启华科技',robot:'爬壁机器人',gel:'水凝胶',school:'北京科技大学'};
  const byId=new Map(index.all.map(row=>[row.id,row]));
  let page=0,results=[],school='',example='',timer,download='',noticeTimer,shared=null;
  const number=n=>n.toLocaleString('en-US');
  function add(parent,tag,value,cls=''){
    const node=document.createElement(tag);
    if(value!==null)node.textContent=value;
    node.className=cls;
    parent.append(node);
    return node;
  }
  function button(parent,value,action,cls=''){
    const b=add(parent,'button',value,cls);
    b.type='button';b.onclick=action;return b;
  }
  function link(parent,value,url){
    const a=add(parent,'a',value);
    a.href=url;a.target='_blank';a.rel='noreferrer noopener';
    return a;
  }
  function notice(text){
    clearTimeout(noticeTimer);
    el('notice').textContent=text;
    noticeTimer=setTimeout(()=>{el('notice').textContent='';},2800);
  }
  function jump(target){
    target.focus({preventScroll:true});
    target.scrollIntoView({block:'start'});
  }
  function options(field,items,label){
    const prev=field.value;
    field.replaceChildren(new Option(label,''));
    for(const value of new Set(items))field.add(new Option(value,value));
    field.value=items.includes(prev)?prev:'';
    field.classList.toggle('active',!!field.value);
  }
  options(series,index.all.map(r=>r.series),'全部赛事');
  function filters(){
    const subset=index.all.filter(r=>!series.value||r.series===series.value);
    options(edition,subset.map(r=>r.filter),'届次 / 赛道');
    const awards=new Set(subset.filter(r=>!edition.value||r.filter===edition.value).map(r=>r.award));
    options(award,meta.awards.filter(v=>awards.has(v)),'全部奖项');
    series.classList.toggle('active',!!series.value);
  }
  function filterState(){
    return {query:q.value,series:series.value,edition:edition.value,award:award.value,linked:linked.checked,school};
  }
  function highlight(parent,text){
    const terms=q.value.trim().split(/[\s,，、;；]+/u).filter(Boolean).map(w=>w.toLowerCase());
    const lower=text.toLowerCase();
    let cursor=0;
    while(cursor<text.length){
      let first=text.length,term='';
      for(const t of terms){
        const offset=lower.indexOf(t,cursor);
        if(offset>=0&&(offset<first||(offset===first&&t.length>term.length))){first=offset;term=t;}
      }
      if(first>cursor)parent.append(text.slice(cursor,first));
      if(!term)break;
      add(parent,'mark',text.slice(first,first+term.length));
      cursor=first+term.length;
    }
  }
  function stylePick(b,row){
    const saved=picks.has(row);
    b.setAttribute('aria-pressed',String(saved));
    b.setAttribute('aria-label',(saved?'移出核对表，':'加入核对表，')+row.school+'，'+row.title+'，'+row.edition);
    b.textContent=saved?'✓ 已选':'+ 加入核对表';
  }
  function card(row){
    const a=add(el('cards'),'article',null);
    const metaRow=add(a,'div',null,'meta');
    add(metaRow,'span',row.award,'prize');
    add(metaRow,'span',row.series+' · '+row.edition);
    const schoolBtn=button(metaRow,null,()=>{
      leaveExample();school=row.school;q.value='';refresh(true);
    },'school');
    schoolBtn.title='只看这所学校';
    schoolBtn.setAttribute('aria-label','只看'+row.school);
    highlight(schoolBtn,row.school);
    highlight(add(a,'h3',null),row.title);
    const tools=add(a,'div',null,'actions');
    const original=link(tools,'名单第 '+row.page+' 页 ↗',row.file);
    original.title=row.source+' · PDF 文件页码';
    if(/^(g25|r25)-/.test(row.id))link(tools,'教育部通知 ↗','https://www.moe.gov.cn/srcsite/A08/s7056/202602/t20260227_1429516.html');
    if(row.profile)link(tools,'项目介绍 ↗',row.profile);
    add(tools,'small',row.source);
    const save=button(tools,'',()=>toggle(row),'pick');
    save.dataset.row=row.id;stylePick(save,row);
  }
  function cards(){
    const start=page*size, count=results.length;
    el('cards').replaceChildren();
    el('resultTitle').textContent=shared?'队友分享的 '+count+' 条记录':number(count)+' 条获奖记录';
    el('onlySchool').hidden=!school;
    el('onlySchool').textContent=school+' ×';
    el('onlySchool').setAttribute('aria-label','取消学校筛选 '+school);
    el('sort').hidden=!!shared||!count||!!school;
    if(count){
      results.slice(start,start+size).forEach(card);
    }else{
      const empty=add(el('cards'),'div',null,'empty');
      add(empty,'h3','在收录的名单里没有找到');
      add(empty,'p','试试学校全称或题目中的两三个字。未收录的届次、别名和 PDF 文字识别误差都可能影响结果。');
      const actions=add(empty,'div',null,'actions');
      if(series.value||edition.value||award.value||linked.checked||school){
        button(actions,'保留关键词，放宽筛选',()=>{
          const term=q.value;clearFilters();q.value=term;refresh(true);
        },'outline');
      }
      button(actions,'试试爬壁机器人',()=>demo('robot',true),'outline');
      link(actions,'按项目描述找作品 →','https://2011185725jk-ctrl.github.io/write-competition-application/');
    }
    const pages=Math.ceil(count/size);
    el('pager').hidden=pages<=1;
    el('prev').disabled=page<1;el('next').disabled=page>=pages-1;
    el('pageNo').textContent=number(start+1)+' – '+number(Math.min(start+size,count))+' / '+number(count);
  }
  function callout(){
    const box=el('example');box.hidden=true;box.replaceChildren();
    for(const b of document.querySelectorAll('[data-example]'))b.classList.toggle('active',b.dataset.example===example);
    if(shared){
      box.hidden=false;
      add(box,'strong','来自公开的对照链接');
      box.append('只包含被选中的名单记录。你可以调整核对表，下载到本机。');
      button(box,'查看全部名单',()=>reset(true));
    }else if(results.length===2&&q.value.trim()==='启华科技'){
      box.hidden=false;
      add(box,'strong','同一个题目，为什么有两个奖？');
      box.append('清华大学“启华科技”在挑战杯获金奖，在国创赛获银奖。分别看名单第 1 页和第 42 页。');
      button(box,'选中这两项 ↓',()=>selectMany(results));
    }
  }
  function refresh(scroll=false){
    clearTimeout(timer);filters();
    page=0;results=shared||index.search(filterState());cards();callout();
    if(scroll)jump(el('example').hidden?el('results'):el('example'));
  }
  function leaveExample(){
    example='';shared=null;
    if(location.hash&&location.hash!=='#sources'){
      try{history.replaceState(null,'',location.pathname+location.search);}catch{/* Offline files may disallow History. */}
    }
  }
  function clearFilters(){
    leaveExample();q.value='';series.value='';edition.value='';award.value='';linked.checked=false;school='';
  }
  function reset(focus){
    clearFilters();refresh();
    if(focus)jump(q);
  }
  function demo(name,scroll){
    clearFilters();example=name;q.value=examples[name];
    try{history.replaceState(null,'','#'+name);}catch{/* The example also works without a URL. */}
    refresh(scroll);
  }
  function removeDownload(){
    if(download)URL.revokeObjectURL(download);
    download='';el('download').replaceChildren();
  }
  const scheme=el('docStyle');
  scheme.add(new Option('自动','auto'));
  for(const [key,label] of Object.entries(ReviewLayout.names()))scheme.add(new Option(label,key));
  function syncGallery(){
    el('sample').href='https://2011185725jk-ctrl.github.io/write-competition-application/samples/#'+ReviewDocx.awardStyle([...picks],scheme.value).name;
  }
  scheme.onchange=()=>{removeDownload();syncGallery();};
  function updateShelf(){
    removeDownload();
    const count=picks.size;
    scheme.options[0].textContent='自动 · '+ReviewDocx.awardStyle([...picks]).label[0];
    syncGallery();
    el('fallback').hidden=true;el('fallback').value='';
    el('total').textContent=count+' / 8';
    el('hint').hidden=!!count;el('actions').hidden=!count;
    el('mobileShelf').hidden=!count;
    el('mobileShelf').textContent='查看核对表 · '+count+' 项';
    el('selected').replaceChildren();
    for(const row of picks){
      const li=add(el('selected'),'li',null);
      const summary=add(li,'div',null);
      const title=add(summary,'strong',row.title);
      title.title=row.title;
      add(summary,'small',row.school+' · '+row.edition+' · '+row.award);
      const del=button(li,'×',()=>{toggle(row);el('shelf').focus({preventScroll:true});});
      del.setAttribute('aria-label','移出核对表，'+row.title+'，'+row.edition);
    }
    for(const b of document.querySelectorAll('.pick'))stylePick(b,byId.get(b.dataset.row));
  }
  function selectMany(entries){
    if(new Set([...picks,...entries]).size>8){notice('最多选 8 项，请先移除几项。');return;}
    entries.forEach(row=>picks.add(row));updateShelf();jump(el('shelf'));
  }
  function toggle(row){
    if(picks.has(row))picks.delete(row);
    else if(picks.size<8)picks.add(row);
    else{notice('最多选 8 项，请先移除一项。');return;}
    updateShelf();notice(picks.has(row)?'已加入核对表，共 '+picks.size+' 项':'已从核对表移除');
  }
  async function copy(text,message){
    const fallback=el('fallback');
    fallback.hidden=true;
    try{await navigator.clipboard.writeText(text);notice(message);}
    catch{
      fallback.value=text;fallback.hidden=false;fallback.focus();fallback.select();
      notice('请手动复制已选中的文字。');
    }
  }
  function init(){
    const hash=location.hash, name=hash.slice(1);
    el('example').tabIndex=-1;
    if(Object.hasOwn(examples,name)){demo(name,false);return;}
    if(hash.startsWith('#list')){
      const opened=index.readLink(hash);
      if(opened.length){
        q.value='';school='';series.value='';edition.value='';award.value='';linked.checked=false;
        example='';shared=opened;picks.clear();opened.forEach(r=>picks.add(r));updateShelf();refresh();return;
      }
      notice('这个对照链接已失效，可以重新搜索。');
    }
    if(hash==='#sources')el('sources').open=true;
    if(!hash){example='';shared=null;}
    refresh();
  }
  el('go').onclick=()=>{if(shared)leaveExample();refresh(true);};
  q.addEventListener('input',e=>{
    if(e.isComposing)return;
    clearTimeout(timer);leaveExample();
    timer=setTimeout(()=>refresh(),90);
  });
  q.addEventListener('compositionend',()=>{leaveExample();refresh();});
  q.addEventListener('keydown',e=>{
    if(e.key==='Enter'&&!e.isComposing){e.preventDefault();el('go').click();}
  });
  for(const control of [series,edition,award,linked]){
    control.onchange=()=>{leaveExample();refresh();};
  }
  for(const b of document.querySelectorAll('[data-example]'))b.onclick=()=>demo(b.dataset.example,true);
  el('onlySchool').onclick=()=>{school='';refresh();};
  el('reset').onclick=()=>reset(true);
  el('exampleList').onclick=()=>{demo('compare',false);selectMany(results);};
  el('prev').onclick=()=>{page=Math.max(0,page-1);cards();jump(el('results'));};
  el('next').onclick=()=>{if((page+1)*size<results.length)page++;cards();jump(el('results'));};
  el('clear').onclick=()=>{picks.clear();updateShelf();el('shelf').focus({preventScroll:true});notice('已清空核对表');};
  el('back').onclick=()=>jump(q);
  el('mobileShelf').onclick=()=>jump(el('shelf'));
  el('learn').onclick=()=>{el('sources').open=true;};
  el('share').onclick=()=>copy(index.share([...picks]),'已复制对照链接，只含选中记录的编号');
  el('prompt').onclick=()=>copy(index.prompt([...picks]),'查原稿指令已复制，可发给装有竞赛助手的 Agent');
  el('word').onclick=()=>{
    removeDownload();
    try{
      const items=[...picks];
      const raw=ReviewDocx.buildAwards(items,index.share(items),scheme.value);
      download=URL.createObjectURL(new Blob([raw],{type:'application/vnd.openxmlformats-officedocument.wordprocessingml.document'}));
      const a=add(el('download'),'a','再次下载 .docx');
      a.href=download;a.download='获奖项目核对表.docx';a.click();
    }catch{notice('无法生成 Word，可先复制对照链接。');}
  };
  if('IntersectionObserver' in window){
    new IntersectionObserver(items=>{
      const visible=items.some(it=>it.isIntersecting);
      document.body.classList.toggle('atShelf',visible);
    }).observe(el('shelf'));
  }
  if(location.protocol==='file:')el('offline').hidden=true;
  window.addEventListener('hashchange',init);
  window.addEventListener('pagehide',removeDownload);
  init();
})();
