/* Local, inspectable ranking. Rules operate on project metadata, never on visitor history. */
const ProjectReview = (() => {
  'use strict';
  const ignored = new Set(('a an and as at be been can could did do does for from has have how i in into is it its my of on our should that the their there these this to use we what when which who with would you your '+
    'help need look like write writing make create want learn project idea competition presentation slide application winning award team entry student university research study report paper script task example plan reference data analysis compare different using work technology method effect approach help problem challenge first new national international college prize test design based improve system solution goal value result innovation china chinese case performance about topic model modeling modelling question develop development preparing find studying assistant').split(/\s+/));
  const broad = new Set(('希望 目标 结果 团队 计划 以及 可以 通过 同学 有效 主要 完成 方法 我们 其他 相关 城市 乡村 农村 乡镇 工程 技术 平台 智能 系统 应用 研究 方案 设计 学生 大学生 开发 分析 教育 调查 建模 问卷 训练 农业 软件 设备 新能源 健康 文化 社会调查 项目 人工智能 AI ai '+
    'production system management mobile control technology platform tool field services service urban city challenge challenge cost rural art area community quality information different part communication college business industry process role provide device material school team new running center centre  '+
    'engineering general technology social science software hardware industry education design environmental health medical essay training intelligent high public team learning artificial intelligence risk company support role small market local world global energy improvement automation study important effect smart measure').split(/\s+/));
  const clean = s => String(s || '').normalize('NFKC').toLowerCase()
    .replace(/[’']/gu,'').replace(/\bheat[-\s]?waves?\b/g,'heatwave').replace(/\bmodelling\b/g,'modeling')
    .replace(/\s+/g,' ').trim();
  const stem = phrase => phrase.replace(/\b([a-z]{3,})ies\b/g,'$1y').replace(/\b([a-z]{3,}?(?:ch|sh|x|ss))es\b/g,'$1')
    .replace(/\b([a-z]{2,}[^sui])s\b/g,'$1');
  const latin = s => stem(clean(s)).match(/[a-z0-9]+/g) || [];
  const zh = /[\u3400-\u9fff]/u;
  const rules = [
    [/挑战杯|\bchallenge cup\b/,g=>g.originalEvent.includes('挑战杯')],
    [/大挑/,g=>g.originalEvent.includes('课外学术科技')],
    [/小挑/,g=>g.originalEvent.includes('创业计划竞赛')],
    [/国创赛|中国国际大学生创新大赛|互联网\+/,g=>g.originalEvent.includes('国际大学生创新大赛')],
    [/\bcfa\b/,g=>g.event.startsWith('CFA')],
    [/数学建模|数模|math(?:ematical)? model(?:ing)?\b/,g=>/modeling/i.test(g.event)],
  ];
  function scope(text){
    const s=clean(text);
    const include=rules.filter(([pat])=>pat.test(s)).map(([,fn])=>fn);
    const year=s.match(/(?:^|\D)(20\d\d)\s*(?:年|届|competition|winner|finalist)/)?.[1];
    const specific=/只要|仅限|限定|只找|只看|必须|only\b/.test(s);
    const needs=[];
    if(specific && /全文|论文|full text|paper/.test(s))needs.push('fulltext');
    if(specific && /ppt|幻灯片|演示|slides?|deck/.test(s))needs.push('deck');
    if(specific && /讲稿|speech|talk script/.test(s))needs.push('speech');
    const missing=specific && /申报书|商业计划书|proposal|business plan/.test(s);
    return g=>!missing && (!include.length || include.some(fn=>fn(g))) && (!year || year===g.year)
      && needs.every(k=>g.docs.some(d=>d.kind===k));
  }
  function lexicon(g){
    const index = new Map();
    function put(term,boost){
      const key = zh.test(term) ? clean(term) : stem(clean(term));
      if(!key || ignored.has(key) || key.length<2 || /^\d+$/.test(key))return;
      if(!index.has(key) || index.get(key).boost < boost)index.set(key,{term,boost});
    }
    for(const term of g.subjects.split(/\s+/))put(term,1.12);
    for(const word of latin(g.keywords))put(word,1);
    if(g.method==='finance')for(const word of ['valuation','equity','cash','DCF','估值','财务分析'])put(word,1);
    for(const word of latin(g.title))put(word,1.08);
    for(const n of g.original.match(/[\u3400-\u9fff]{2,}/gu)||[]){
      if(n.length<=9)put(n,1.08);
      // Supplement the curated subjects with contiguous title fragments, never isolated glyphs.
      for(let i=0;i+3<=n.length;i++)put(n.slice(i,i+3),0.80);
    }
    return index;
  }
  function build(groups){
    const df = new Map();
    const index = groups.map(g=>{
      const words=lexicon(g);
      for(const t of words.keys())df.set(t,(df.get(t)||0)+1);
      return {g,words};
    });
    return function rank(text){
      const q=clean(text).slice(0,1200);
      const words=new Set(latin(q)), keep=scope(q), hits=[];
      if(!q)return hits;
      for(const {g,words:tags} of index){
        if(!keep(g))continue;
        const found=[];
        for(const [t,{term,boost}] of tags){
          const han=zh.test(t);
          if(!(han?q.includes(t):words.has(t)))continue;
          const freq=df.get(t);
          const weight=boost*(1+Math.log((index.length+1)/(freq+1))*.35)
            *(han?Math.min(1.48,.83+t.length*.13):1)*(broad.has(t)?.12:1);
          found.push({term,t,weight});
        }
        if(!found.length)continue;
        found.sort((a,b)=>b.weight-a.weight||b.t.length-a.t.length);
        // A noun, its substring and overlapping trigrams are one piece of evidence.
        const picked=[];
        for(const m of found){
          if(picked.some(p=>p.t.includes(m.t)||m.t.includes(p.t)||
            (zh.test(m.t) && (m.t.startsWith(p.t.slice(-2)) || p.t.startsWith(m.t.slice(-2))))))continue;
          picked.push(m);
        }
        if(picked[0].weight<1.24)continue;
        let score=picked.slice(0,7).reduce((sum,v,i)=>sum+v.weight/Math.sqrt(1+i*.6),0);
        const wantsSlides=/ppt|幻灯片|演示|slides?|deck/.test(q);
        const wantsText=/报告|全文|论文|技术文档|report|paper|full text/.test(q);
        if(wantsSlides && g.docs.some(d=>d.kind==='deck'))score*=1.17;
        if(wantsText && g.docs.some(d=>['excerpt','fulltext'].includes(d.kind)))score*=1.17;
        const reasons=picked.filter(m=>m.weight>=1).slice(0,4).map(m=>m.term);
        const strength=g.docs.some(d=>d.kind==='award_list')?0:g.docs.some(d=>d.kind==='showcase')?1:2;
        hits.push({g,score,reasons,strength});
      }
      hits.sort((a,b)=> b.score-a.score || b.strength-a.strength || Number(b.g.year)-Number(a.g.year) || a.g.id.localeCompare(b.g.id));
      return hits.filter(h=>h.score>=hits[0].score*.55).slice(0,3);
    };
  }
  function checks(g,text,lang,bank){
    const cleaned=clean(text), words=new Set(latin(text));
    return bank[g.method].map(([zhPrompt,enPrompt,terms])=>{
      const [name,question]=lang==='en'?enPrompt:zhPrompt;
      const mention=terms.split(/\s+/).find(t=>/^[a-z]+$/i.test(t)?words.has(stem(t)):cleaned.includes(clean(t)));
      return {name,question,mention:mention||''};
    });
  }
  const demos = {
    robot:[['爬壁机器人','我们的爬壁机器人在厂房外墙巡检，转过墙角时会脱落。想改关节，怎样证明改动有用？'],
           ['Wall robot','Our wall-climbing robot loses contact at outside corners during inspections. How should we test the new joint?']],
    speed:[['大模型加速','挑战杯做大模型推理加速，怎么证明延迟降了，精度还在？'],
           ['AI inference','We reduced inference latency on an LLM. How can we show that accuracy was preserved?']],
    heat:[['热浪用电','想估算连续高温期间，城市每天的空调用电量会增加多少。'],
          ['Heat waves','Can we forecast daily electricity demand for air conditioning during a city heat wave?']],
    pcb:[['产线质检','用相机检测流水线上的电路板缺陷，怎么把漏检和检测速度讲清楚？'],
         ['PCB inspection','How can we show that our PCB inspection system catches more defects on a production line?']],
    books:[['文博绘本','我们给博物馆做儿童绘本，如何解释设计费和版税两种收入？'],
           ['Museum books','How do we present royalties and design fees for a museum book for children?']]
  };
  const kindsZh={deck:'答辩演示',fulltext:'全文',speech:'讲稿',excerpt:'技术节选',showcase:'项目介绍',award_list:'获奖名单'};
  function describe(hit,lang){
    const {g}=hit, en=lang==='en';
    const records=g.docs.map(d=>({label:en?d.label:(d.key==='inno2021-xmx'?'删节讲稿':kindsZh[d.kind]),url:d.url,proof:d.proof}));
    return {id:g.id,method:g.method,title:en?g.title:g.original,
      meta:[g.year,en?g.label:g.zhEvent,en?g.award:g.originalAward,en?g.org:g.school].filter(Boolean),
      reasons:hit.reasons,read:en?g.read:g.zhNote,caution:g.caution[en?1:0],records};
  }
  const topics={
    hardware:['硬件与工程','Hardware and engineering'],materials:['材料测试','Material testing'],
    business:['创业与商业计划','Business plans'],survey:['社会调查','Field surveys'],
    model:['数学建模','Mathematical modeling'],software:['软件系统','Software'],
    design:['设计与创意作品','Creative design'],vision:['视觉检测','Visual inspection'],
    field:['农业与生态','Agriculture and ecology'],finance:['企业估值','Equity research'],
    essay:['科学写作','Science writing'],heat:['高温建模','Heat waves'],
    speed:['模型推理','Model inference'],climb:['爬壁机器人','Wall-climbing robots'],publishing:['文创出版','Publishing']
  };
  function worksheet(method,lang){
    if(!Object.hasOwn(topics,method))throw Error('Unsupported worksheet');
    return {id:'worksheet-'+method,method,title:topics[method][lang==='en'?1:0],records:[],manual:true,
      caution:lang==='en'?'This generic checklist uses your selected field. No winning entry is cited.':'自选方向的通用清单，未引用获奖作品。'};
  }
  return {build,checks,demos,describe,topics,worksheet};
})();
if(typeof module!=='undefined' && module.exports)module.exports=ProjectReview;
