#!/usr/bin/env node
/** Read a short UTF-8 file and create a private, editable review. Node built-ins only. */
'use strict';
const fs=require('node:fs');
const path=require('node:path');
const root=path.resolve(__dirname,'..');
const dataFile=path.join(root,'references','project-review.json');
const usage='node scripts/review.cjs (--brief topic.txt | --demo robot) --out NEW_FOLDER [--defense] [--lang zh|en] [--omit-brief] [--worksheet METHOD] [--style auto|scholar|technical|business|editorial|mono]';

function argsOf(argv){
  const args=new Map();
  const options=new Set(['--brief','--demo','--out','--lang','--worksheet','--style']);
  for(let i=0;i<argv.length;i++){
    const flag=argv[i];
    if(args.has(flag))throw Error('Repeated option. '+usage);
    if(flag==='--omit-brief'||flag==='--defense')args.set(flag,true);
    else if(options.has(flag) && argv[i+1] && !argv[i+1].startsWith('--'))args.set(flag,argv[++i]);
    else throw Error(usage);
  }
  return args;
}
function externalFolder(out){
  const target=path.resolve(out);
  const parent=fs.realpathSync(path.dirname(target));
  const resolved=path.join(parent,path.basename(target));
  const rel=path.relative(fs.realpathSync(root),resolved);
  if(!rel||(!rel.startsWith('..'+path.sep) && !path.isAbsolute(rel))){
    throw Error('Choose an output path outside the skill directory. 请把清单保存在技能目录之外。');
  }
  return resolved;
}
function readBrief(name,limit=640){
  const file=path.resolve(name);
  if(!/\.txt$/i.test(file))throw Error('Use a UTF-8 .txt file.');
  const source=fs.lstatSync(file);
  if(!source.isFile() || source.size>limit*4+32)throw Error('Use a plain text file with a short brief.');
  const input=new TextDecoder('utf-8',{fatal:true}).decode(fs.readFileSync(file)).trim();
  if(!input || input.length>limit || input.includes('\0'))throw Error('Use a brief of 1–'+limit+' characters. 请提供 1 至 '+limit+' 个字符的选题。');
  return input;
}
function rehearse(args,word,style){
  const defense=require('./review/defense.js'),demo=args.get('--demo');
  if(args.get('--lang')==='en'||args.has('--worksheet'))throw Error('答辩练习目前使用中文，不与 --worksheet 合用。');
  if(demo&&!Object.hasOwn(defense.examples,demo))throw Error('可用示例 '+Object.keys(defense.examples).join(', '));
  const brief=demo?defense.examples[demo].text:readBrief(args.get('--brief'),3000);
  const review=defense.analyze(brief),include=!args.has('--omit-brief');
  const bytes=word.buildDefense({review,style,include,sample:!!demo});
  const out=externalFolder(args.get('--out'));
  fs.mkdirSync(out,{mode:0o700});
  const file=path.join(out,'defense.docx');
  fs.writeFileSync(file,bytes,{flag:'wx',mode:0o600});
  console.log(file);
}

function review(argv){
  if(![dataFile,'review/match.js','review/word.js','review/layout.js','review/styles.json'].every(p=>fs.existsSync(path.resolve(__dirname,p)))){
    throw Error('Missing review files. Download the complete .skill from https://github.com/2011185725jk-ctrl/write-competition-application/releases/latest');
  }
  const engine=require('./review/match.js');
  const word=require('./review/word.js');
  const list=Object.keys(engine.topics).join(', ');
  if(argv.length===1&&argv[0]==='--help'){
    console.log(usage+'\n--defense (中文)  vision, survey, venture, model, design'+'\nDemos  '+Object.keys(engine.demos).join(', ')+'\nWorksheets  '+list);
    return;
  }
  const args=argsOf(argv);
  const lang=args.get('--lang')||'zh', demo=args.get('--demo'), method=args.get('--worksheet');
  if(!['zh','en'].includes(lang) || !args.has('--out') || (!!demo===args.has('--brief')))throw Error(usage);
  if(args.has('--defense'))return rehearse(args,word,args.get('--style')||'auto');
  if(demo&&!Object.hasOwn(engine.demos,demo))throw Error('Unknown demo. Use --help.');
  if(method&&!Object.hasOwn(engine.topics,method))throw Error('Choose a worksheet from '+list);
  const brief=demo?engine.demos[demo][lang==='en'?1:0][1]:readBrief(args.get('--brief'));
  const style=args.get('--style')||'auto';
  if(style!=='auto'&&!Object.hasOwn(require('./review/styles.json'),style))throw Error(usage);
  const library=JSON.parse(fs.readFileSync(dataFile,'utf8'));
  const picks=method?[{project:engine.worksheet(method,lang),method}]:
    engine.build(library.projects)(brief).map(hit=>({project:engine.describe(hit,lang),method:hit.g.method}));
  if(!picks.length){
    console.log(lang==='zh'?'没有足够接近的作品。可另选通用清单 --worksheet':'No close match. For a generic checklist, use --worksheet');
    console.log(list);
    process.exitCode=2;
    return;
  }
  const out=externalFolder(args.get('--out'));
  const privateText=args.has('--omit-brief')?'':brief;
  const entries=picks.map(({project,method},i)=>{
    if(!/^[a-zA-Z0-9._-]+$/.test(project.id))throw Error('Invalid public record ID.');
    const checks=engine.checks({method},privateText,lang,library.questions);
    const bytes=word.build({lang,project,checks,brief:privateText,style});
    return {filename:(i+1)+'-'+project.id+'.docx',bytes};
  });
  // Refuse collisions, including links and pre-existing empty folders.
  fs.mkdirSync(out,{mode:0o700});
  for(const {filename,bytes} of entries){
    const file=path.join(out,filename);
    fs.writeFileSync(file,bytes,{flag:'wx',mode:0o600});
    console.log(file);
  }
}
try{review(process.argv.slice(2))}
catch(e){
  console.error(e.code==='EEXIST'?'Output already exists. Choose a fresh directory. 请选择新目录。':e.message);
  process.exitCode=1;
}
