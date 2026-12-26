/* Keep private text in memory. Public links only ever contain a known case or demo ID. */
(() => {
  'use strict';
  const el=id=>document.getElementById(id);
  const lang=document.documentElement.lang==='en'?'en':'zh';
  const english=lang==='en', tr=(zh,en)=>english?en:zh;
  const index=ProjectReview.build(JSON.parse(el('entries').textContent));
  const bank=JSON.parse(el('prompts').textContent);
  const main=document.querySelector('main'), strip=document.querySelector('.guidebar, .strip');
  const panel=el('reviewPanel'),plan=el('plan'),brief=el('brief'),demos=ProjectReview.demos;
  const samples=english?['robot','heat','speed']:['robot','speed','heat','books'];
  const alternate=el(english?'chinese':'english');
  const other='https://2011185725jk-ctrl.github.io/write-competition-application/'+(english?'':'en/');
  const entries=new Map();
  let downloadUrl='', includeBrief=true, currentDemo='', wordStyle='auto';
  function node(parent,type,value,cls=''){
    const item=document.createElement(type);
    if(value!==null)item.textContent=value;
    item.className=cls;parent.append(item);return item;
  }
  function button(parent,label,action,cls=''){
    const b=node(parent,'button',label,cls);
    b.type='button';b.onclick=action;return b;
  }
  function source(parent,label,url){
    const safe=new URL(url);
    if(safe.protocol!=='https:'||safe.username||safe.password||safe.port)return;
    const a=node(parent,'a',label+' ↗');
    a.href=safe.href;a.target='_blank';a.rel='noopener noreferrer';
  }
  function release(){
    if(downloadUrl)URL.revokeObjectURL(downloadUrl);
    downloadUrl='';
  }
  function hidePlan(){
    release();panel.hidden=true;plan.replaceChildren();
    el('reviewQuestion').textContent='';
    main.hidden=false;strip.hidden=false;
  }
  function mode(isBrief){
    el('modeBrief').setAttribute('aria-pressed',String(isBrief));
    el('modeBrowse').setAttribute('aria-pressed',String(!isBrief));
    el('briefPane').hidden=!isBrief;
    el('browsePane').hidden=isBrief;
    if(!isBrief)hidePlan();
  }
  function demoState(key){
    currentDemo=key;
    for(const [id,b] of entries)b.setAttribute('aria-pressed',String(id===key));
    alternate.href=other+(key?'#try-'+key:'');
  }
  function clearPublicHash(){
    if(location.hash){
      try{history.replaceState(null,'',location.href.split('#')[0])}catch{}
    }
  }
  function toBrief(){
    clearPublicHash();demoState('');mode(true);reset();brief.focus();
  }
  function browse(){
    clearPublicHash();demoState('');mode(false);reset();el('query').focus();
  }
  function scrollToResult(){
    panel.focus({preventScroll:true});
    panel.scrollIntoView({block:'start'});
  }
  function saveWord(parent,project,checks,question){
    const status=node(parent,'output','');
    status.id='wordStatus';status.setAttribute('aria-live','polite');
    el('getWord').onclick=()=>{
      release();status.replaceChildren();
      try {
        // Do not include personal text in the filename or in any URL.
        const rows=includeBrief?checks:checks.map(c=>({...c,mention:''}));
        const blob=new Blob([ReviewDocx.build({lang,project,checks:rows,brief:includeBrief?question:'',style:wordStyle})],
          {type:'application/vnd.openxmlformats-officedocument.wordprocessingml.document'});
        downloadUrl=URL.createObjectURL(blob);
        const anchor=node(status,'a',tr('再次下载 .docx','Download .docx again'));
        anchor.href=downloadUrl;anchor.download='review-'+project.id+'-'+lang+'.docx';
        node(status,'span',tr('文件由浏览器生成。','Created in your browser.'));
        anchor.click();
      } catch {
        status.textContent=tr('当前浏览器不能导出 Word，可复制下方清单或用浏览器打印。','Word export is unavailable here. Copy the checks or print this page.');
      }
    };
  }
  function show(hits,pos,question){
    release();plan.replaceChildren();
    const hit=hits[pos], view=ProjectReview.describe(hit,lang);
    const checks=ProjectReview.checks(hit.g,question,lang,bank);
    const chosen=hits.length>1?tr('对照作品 '+(pos+1)+' / '+hits.length,'Match '+(pos+1)+' of '+hits.length):tr('推荐对照作品','Suggested match');
    el('planTitle').textContent=chosen;
    const grid=node(plan,'div',null,'planGrid');
    const reader=node(grid,'div',null,'reading');
    const byline=node(reader,'div',null,'planByline');
    for(const [i,value] of view.meta.entries())node(byline,i===2?'strong':'span',value);
    node(reader,'h3',view.title);
    const why=node(reader,'div',null,'resultLabel');
    node(why,'strong',tr('相同主题','Shared terms'));
    for(const term of view.reasons)node(why,'span',term);
    node(reader,'p',view.read,'readingCue');
    if(view.caution&&!view.read.includes(view.caution))node(reader,'p',view.caution,'limitation');
    const links=node(reader,'div',null,'planLinks');
    const urls=new Set();
    for(const d of view.records){
      if(!urls.has(d.url))source(links,d.label,d.url);
      urls.add(d.url);
    }
    for(const d of view.records){
      if(!urls.has(d.proof))source(links,tr('核对奖项','Award record'),d.proof);
      urls.add(d.proof);
    }
    const share=node(reader,'div',null,'planShare');
    const shareDemo=currentDemo && pos===0;
    const publicUrl='https://2011185725jk-ctrl.github.io/write-competition-application/'+(english?'en/':'')+
      (shareDemo?'#try-'+currentDemo:'#case-'+view.id);
    const copy=button(share,shareDemo?tr('复制示例链接','Copy example link'):tr('复制公开案例链接','Copy public case link'),async()=>{
      try {
        await navigator.clipboard.writeText(publicUrl);
        copy.textContent=tr('链接已复制','Link copied');
      } catch {
        let field=share.querySelector('input');
        if(!field){
          field=node(share,'input',null);
          field.readOnly=true;field.setAttribute('aria-label',tr('公开链接','Public URL'));
        }
        field.value=publicUrl;field.focus();field.select();
      }
    });
    node(share,'span',tr('链接只含公开内容','Public content only'));
    worksheet(grid,view,checks,question);
    if(hits.length>1){
      const alternatives=node(plan,'div',null,'alternatives');
      node(alternatives,'h4',tr('切换参考作品','Compare another match'));
      for(const [i,otherHit]of hits.entries()){
        if(i===pos)continue;
        const item=ProjectReview.describe(otherHit,lang);
        button(alternatives,item.title+' →',()=>{show(hits,i,question);scrollToResult()});
      }
    }
  }
  function worksheet(grid,view,checks,question){
    const card=node(grid,'div',null,'evidence');
    const head=node(card,'div',null,'evidenceHeader');
    node(head,'h3',tr('建议补齐的证据','Evidence to check'));
    const download=button(head,tr('下载 Word ↓','Save Word ↓'),null);
    download.id='getWord';
    const list=node(card,'ol',null);
    for(const c of checks){
      const li=node(list,'li',null);
      node(li,'strong',c.name);
      node(li,'span',c.mention?tr('已提到“'+c.mention+'”','Mentions “'+c.mention+'”'):tr('请核对','Check'));
      node(li,'p',c.question);
    }
    const tools=node(card,'div',null,'planTools');
    const format=node(tools,'label',tr('Word 版式','Word layout'),'formatBox');
    const scheme=node(format,'select',null);
    scheme.id='docStyle';
    const gallery=node(tools,'a',tr('预览样张 ↗','View samples ↗'),'seeFormat');
    gallery.target='_blank';gallery.rel='noreferrer noopener';
    function syncGallery(){
      const key=ReviewDocx.styleFor(view,includeBrief?question:'',wordStyle).name;
      gallery.href='https://2011185725jk-ctrl.github.io/write-competition-application/samples/#'+key;
    }
    function recommend(){
      const name=ReviewDocx.styleFor(view,includeBrief?question:'').label[english?1:0];
      scheme.options[0].textContent=tr('自动 · ','Auto · ')+name;syncGallery();
    }
    scheme.add(new Option('','auto'));
    for(const [key,caption] of Object.entries(ReviewLayout.names(lang)))scheme.add(new Option(caption,key));
    recommend();
    scheme.value=wordStyle;
    scheme.onchange=()=>{
      wordStyle=scheme.value;syncGallery();release();el('wordStatus').replaceChildren();
    };
    const label=node(tools,'label',null);
    const box=node(label,'input',null);box.id='withBrief';box.type='checkbox';box.checked=includeBrief;
    node(label,'span',tr('Word 中保留我的选题原文','Include my brief in Word'));
    box.onchange=()=>{
      includeBrief=box.checked;recommend();
      release();el('wordStatus').replaceChildren();
    };
    card.insertBefore(tools,list);
    saveWord(card,view,checks,question);
  }
  const topics=ProjectReview.topics;
  function noMatches(question){
    const empty=!question;
    el('planTitle').textContent=empty?tr('用一句话说清问题','Describe one specific problem'):
      tr('库里暂时没有合适的作品','No close match in this collection');
    const grid=node(plan,'div',null,'planGrid');
    const tip=node(grid,'div',null,'miss');
    node(tip,'p',empty?tr('写出你在做什么、遇到了什么困难，或直接点一个例子。','Name the project and the obstacle, or pick an example below.'):
      tr('现有资料没有覆盖全部方向。可改用相近的专业术语再试，或按学校、赛事名检索。下面的通用清单可以直接用来整理你的项目。',
         'This collection has gaps. Try another subject term or look up a contest or school by keyword. You can still prepare a worksheet below.'));
    const label=node(tip,'label',tr('也可以直接按方向生成 Word 核对清单','Or build a checklist for your field'));
    label.htmlFor='manualTopic';
    const select=node(tip,'select',null);select.id='manualTopic';
    node(select,'option',tr('选择项目方向','Choose a field')).value='';
    for(const [value,names] of Object.entries(topics))node(select,'option',tr(...names)).value=value;
    const target=node(grid,'div',null);
    select.onchange=()=>{
      const method=select.value;
      release();target.replaceChildren();
      if(!Object.hasOwn(topics,method))return;
      const manual=ProjectReview.worksheet(method,lang);
      node(target,'p',manual.caution,'manualNote');
      worksheet(target,manual,ProjectReview.checks({method},question,lang,bank),question);
    };
    const choices=node(tip,'div',null,'pickLine');
    for(const key of samples)button(choices,demos[key][english?1:0][0]+' →',()=>exampleBrief(key));
  }
  function go(){
    release();plan.replaceChildren();
    const question=brief.value.trim().slice(0,640);
    const matches=index(question);
    main.hidden=true;strip.hidden=true;panel.hidden=false;
    const caption=el('reviewQuestion');
    caption.hidden=!question;
    caption.textContent=question.length>140?Array.from(question).slice(0,130).join('')+'…':question;
    if(matches.length)show(matches,0,question);
    else noMatches(question);
    scrollToResult();
  }
  function exampleBrief(key){
    if(!Object.hasOwn(demos,key))return;
    mode(true);
    brief.value=demos[key][english?1:0][1];
    demoState(key);
    try{history.replaceState(null,'','#try-'+key)}catch{}
    go();
  }
  for(const key of samples){
    const b=button(el('demos'),demos[key][english?1:0][0],()=>exampleBrief(key));
    b.setAttribute('aria-pressed','false');entries.set(key,b);
  }
  el('modeBrowse').onclick=browse;
  el('toLibrary').onclick=browse;
  el('modeBrief').onclick=()=>{if(el('briefPane').hidden)toBrief();else brief.focus()};
  el('editBrief').onclick=()=>{brief.scrollIntoView({block:'center'});brief.focus({preventScroll:true})};
  el('runReview').onclick=()=>{
    if(!currentDemo)clearPublicHash();
    go();
  };
  brief.oninput=()=>{hidePlan();demoState('');clearPublicHash()};
  brief.onkeydown=e=>{
    if(e.key==='Enter' && !e.isComposing && !e.shiftKey){e.preventDefault();el('runReview').click()}
  };
  function route(){
    const key=location.hash.slice(1);
    if(key.startsWith('try-') && Object.hasOwn(demos,key.slice(4))){
      exampleBrief(key.slice(4));return;
    }
    const isLibrary=key.startsWith('case-') || /^(robot|finance|defense|heat|museum|pcb|library)$/.test(key);
    hidePlan();mode(!isLibrary);
    if(!isLibrary)demoState('');
  }
  window.addEventListener('hashchange',route);
  window.addEventListener('pagehide',release);
  route();
})();
