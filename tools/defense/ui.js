(()=>{
  'use strict';
  const $=id=>document.getElementById(id);
  const input=$('draft'),hint=$('info'),examples=Defense.examples,keys=Object.keys(examples);
  const home='https://2011185725jk-ctrl.github.io/write-competition-application/';
  const rank=ProjectReview.build(JSON.parse($('entries').textContent));
  const prompt='请使用 $write-competition-application，先检查本届赛事允许的 AI 协助范围。对照我提供的项目摘要、原始记录和排练单，复算关键数字，区分意向、实测和预测。找一份与方法相关且能核对出处的公开获奖材料，只借鉴论证方法。按评委口吻逐题追问，每次等我回答。最后另存可编辑 Word，列出原句、证据位置、建议改写和未解决项。缺证据就写待核，不上传原稿。';
  let review=null, sample='',reference=null, relay='vision',pos=0,notes=['','',''],loadId=0;
  let interval=null,deadline=0,left=60000,download='';
  const names={engineering:['hardware','software','vision','climb','materials','speed','field'],business:['business','publishing','finance'],design:['design','publishing'],model:['model','heat'],survey:['survey'],general:[]};
  function el(tag,text,parent){
    const node=document.createElement(tag);node.textContent=text;parent.append(node);return node;
  }
  function show(node){node.scrollIntoView({block:'start'});node.focus({preventScroll:true});}
  function announce(s){hint.textContent=s;}
  function stop(){
    if(interval!==null)clearInterval(interval);
    interval=null;
  }
  function tick(){
    left=Math.max(0,deadline-Date.now());
    if(left===0){stop();$('clock').textContent='时间到 · 再练';}
    else $('clock').textContent='暂停 '+Math.ceil(left/1000)+' 秒';
  }
  function reset(){
    stop();left=60000;$('clock').textContent='开始 60 秒';$('resetTime').hidden=true;
  }
  $('timer').onclick=()=>{
    if(interval!==null){
      tick();stop();
      if(left>0)$('clock').textContent='继续 '+Math.ceil(left/1000)+' 秒';
    }else{
      deadline=Date.now()+(left||60000);$('resetTime').hidden=false;
      interval=setInterval(tick,200);tick();
    }
  };
  $('resetTime').onclick=reset;
  function revoke(){
    if(download)URL.revokeObjectURL(download);
    download='';$('downloadStatus').textContent='';
  }
  function paintInput(){
    $('counter').textContent=input.value.length+' / 3000';
    $('state').textContent=sample?'虚构示例':'本机草稿';
    for(const node of $('examples').children)node.setAttribute('aria-pressed',String(node.dataset.key===sample));
  }
  function discard(){
    return !notes.some(v=>v.trim())||confirm('切换材料会清除三条排练笔记。确定继续？');
  }
  function resetResult(){
    review=null;reference=null;reset();revoke();
    $('exercise').hidden=true;$('wait').hidden=false;$('export').hidden=true;
    $('exampleCase').hidden=true;
    for(const name of ['quote','fact','advice','question','caseName','caseNote'])$(name).textContent='';
    $('caseLink').href=home;$('note').value='';$('include').checked=false;
    paintInput();
  }
  function clear(){
    ++loadId;notes=['','',''];sample='';input.value='';$('type').value='auto';$('file').value='';
    resetResult();announce('');$('quiz').hidden=true;
    if(location.hash.startsWith('#q='))try{history.replaceState(null,'',location.pathname);}catch{}
    input.focus();input.scrollIntoView({block:'center'});
  }
  $('mine').onclick=()=>{
    if(sample){if(discard())clear();}
    else{input.focus();input.scrollIntoView({block:'center'});}
  };
  $('clear').onclick=clear;
  function example(k,move=false){
    if(move&&(!discard()||(!sample&&input.value.trim()&&!confirm('切换到虚构示例会替换当前草稿。确定继续？'))))return;
    ++loadId;sample=k;notes=['','',''];input.value=examples[k].text;$('type').value='auto';
    $('quiz').hidden=true;setRelay(k);run(false);
    if(move&&window.innerWidth<981)$('panel').scrollIntoView({block:'nearest'});
  }
  function ask(n,move=false){
    reset();pos=n;
    const item=review.rows[pos];
    for(const [j,node] of Array.from($('questions').children).entries())node.setAttribute('aria-pressed',String(j===pos));
    $('question').textContent=item.question;
    $('quote').textContent=item.quote?'“'+item.quote+'”':'';
    $('fact').textContent=item.fact;
    $('advice').textContent=item.guide;
    $('coach').open=false;
    $('note').value=notes[pos];
    $('noteBlock').classList.toggle('visible',!!notes[pos]);
    $('jot').textContent=notes[pos]?'收起笔记':'＋ 记一句';
    $('next').textContent=pos===2?'去拿排练单 ↓':'下一问 →';
    if(move)show($('panel'));
  }
  $('next').onclick=()=>{
    if(pos<2)ask(pos+1,true);
    else{reset();$('save').focus({preventScroll:true});$('export').scrollIntoView({block:'center'});}
  };
  $('jot').onclick=()=>{
    const active=$('noteBlock').classList.toggle('visible');
    $('jot').textContent=active?'收起笔记':notes[pos]?'查看笔记':'＋ 记一句';
    if(active)$('note').focus();
  };
  $('note').oninput=()=>{notes[pos]=$('note').value;revoke();};
  function drawCase(){
    $('exampleCase').hidden=false;
    const set=names[review.field];
    const hit=rank(input.value).find(({g,reasons})=>set.includes(g.method)&&
      reasons.some(r=>r.length>=3&&!['大学生','希望','学校','游客','合作','同学们','这些','研究者','系统的'].includes(r))&&
      g.docs.some(d=>['speech','fulltext','deck','excerpt'].includes(d.kind))&&/^[a-zA-Z0-9._-]+$/.test(g.id));
    reference=hit?ProjectReview.describe(hit,'zh'):null;
    const a=$('caseLink');
    if(reference){
      const g=hit.g;
      $('caseName').textContent=Defense.cut(reference.title,56);
      $('caseNote').textContent=g.zhEvent+' · '+reference.records.map(d=>d.label).join('、')+'　'+reference.read;
      a.href=home+'#case-'+reference.id;
      a.textContent='按“'+hit.reasons.slice(0,2).join('、')+'”对读 ↗';
    }else{
      $('caseName').textContent='暂未找到足够接近的原文';
      $('caseNote').textContent='可以用一个具体对象和一个难点查作品库，也可以直接核对本校的获奖名单。名单仅用来确认奖项。';
      a.href=home;a.textContent='按选题查获奖材料 ↗';
    }
  }
  function run(move){
    let result;
    try{result=Defense.analyze(input.value,$('type').value);}
    catch(e){announce(e.message);input.focus();return;}
    if(!review&&notes.some(s=>s.trim())&&!confirm('将按题号保留之前的笔记。请确认它们仍适合新题，或点「取消」返回。'))return;
    const existing=review;
    review=result;revoke();paintInput();
    $('questions').replaceChildren();
    review.rows.forEach((v,i)=>{
      const b=el('button','',$('questions'));
      el('b','0'+(i+1),b);el('span',v.name,b);b.onclick=()=>ask(i);
    });
    $('exercise').hidden=false;$('wait').hidden=true;$('export').hidden=false;
    $('field').textContent=(sample?'虚构练习':'本次排练')+'　/　'+review.label;
    if(!existing||sample)$('include').checked=!!sample;
    const exact=result.rows.some(r=>r.quote);
    announce(sample?'示例可直接改写。按本地规则出题，不评奖。':exact?'请核对引用的原句。每题可计时 60 秒。':'暂时没有可直接复算的数字，先按项目方向提问。');
    drawCase();ask(0,move);
  }
  $('run').onclick=()=>run(true);
  input.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key==='Enter'&&!e.isComposing){e.preventDefault();run(true);}});
  input.addEventListener('input',()=>{
    ++loadId;sample='';resetResult();announce(notes.some(s=>s.trim())?'重新生成前请先确认是否保留旧笔记。':'修改后点「生成三问」。');
  });
  $('type').onchange=()=>{resetResult();announce('已切换方向，点「生成三问」重选题目。');};
  $('import').onclick=()=>$('file').click();
  $('file').onchange=async()=>{
    const file=$('file').files[0];$('file').value='';
    if(!file||!discard())return;
    const seq=++loadId;announce('正在本机读取正文…');
    try{
      const data=await DraftReader.read(file);if(seq!==loadId)return;
      if(!sample&&input.value.trim()&&!confirm('文件已在本机读好，要用读到的正文替换当前草稿吗？')){announce('已保留原稿。');return;}
      notes=['','',''];sample='';input.value=data.body;$('type').value='auto';resetResult();
      announce((data.shortened?(data.abstract?'从摘要标题开始，已截取部分正文。':'只读入了前 3000 个字符。'):'已从文件读入正文。')+'请检查文字，确认后点「生成三问」。');
      input.scrollIntoView({block:'center'});
    }catch(e){if(seq===loadId)announce(e.message);}
  };
  $('save').onclick=()=>{
    if(!review)return;
    try{
      revoke();
      const bytes=ReviewDocx.buildDefense({review,notes,include:$('include').checked,sample:!!sample,reference});
      download=URL.createObjectURL(new Blob([bytes],{type:'application/vnd.openxmlformats-officedocument.wordprocessingml.document'}));
      const a=el('a','',document.body);a.href=download;a.download=sample?'答辩排练单-虚构示例.docx':'答辩排练单.docx';a.click();a.remove();
      $('downloadStatus').textContent='已生成可编辑 Word。'+($('include').checked?'含原句和可用的复算结果，分享前请检查。':'已省略原句和复算数值。')+(notes.some(n=>n)?'已包含笔记。':'');
    }catch{$('downloadStatus').textContent='浏览器未能生成 Word。可改用电脑浏览器或本地命令。';}
  };
  $('include').onchange=revoke;
  function setRelay(k){
    relay=k;$('relayQuestion').textContent=examples[k].quiz;
    $('cardLink').href=home+'defense/cards/'+k+'.png';
    $('shareStatus').textContent='';
  }
  function quiz(k){
    const q=examples[k];$('quiz').hidden=false;
    $('quizLabel').textContent='答辩三问 ／ '+q.label+' · 虚构题目';
    $('quizTitle').textContent=q.quiz;$('lesson').textContent='';$('options').replaceChildren();
    q.choices.forEach((s,i)=>{
      const b=el('button',String.fromCharCode(65+i)+'　'+s,$('options'));
      b.onclick=()=>{
        for(const [j,node] of Array.from($('options').children).entries()){
          node.classList.toggle('correct',j===q.answer);
          node.classList.toggle('chosen',i===j);
          node.setAttribute('aria-pressed',String(i===j));
        }
        $('lesson').textContent=(i===q.answer?'答对了。':'选 '+String.fromCharCode(65+q.answer)+'。')+q.lesson;
      };
    });
    $('reveal').onclick=()=>{$('quiz').hidden=true;$('intro').scrollIntoView();};
  }
  async function copy(value,output){
    try{
      await navigator.clipboard.writeText(value);output.textContent='已复制。';
    }catch{
      output.textContent=value;
      const r=document.createRange(),s=window.getSelection();
      if(s){r.selectNodeContents(output);s.removeAllRanges();s.addRange(r);}
    }
  }
  $('copyCommand').onclick=()=>copy($('cmd').textContent,$('promptStatus'));
  $('copyPrompt').onclick=()=>copy(prompt,$('promptStatus'));
  $('share').onclick=()=>copy(home+'defense/#q='+relay,$('shareStatus'));
  $('shuffle').onclick=()=>setRelay(keys[(keys.indexOf(relay)+1)%keys.length]);
  for(const [k,d] of Object.entries(examples)){
    const b=el('button',d.label,$('examples'));b.dataset.key=k;b.onclick=()=>example(k,true);
  }
  for(const [k,[label]] of Object.entries(Defense.fields))$('type').add(new Option(label,k));
  const initial=location.hash.match(/^#q=([a-z]+)$/)?.[1];
  if(initial&&Object.hasOwn(examples,initial)){example(initial);quiz(initial);}
  else if(location.hash==='#mine'){clear();setRelay('vision');}
  else example('vision');
})();
