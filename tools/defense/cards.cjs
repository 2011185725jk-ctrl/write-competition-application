/* Optional: render the five original public exercises with Playwright and qrcode.
 * No draft or user file is ever used. Rebuild the offline pack afterwards. */
const {chromium}=require('playwright'), QRCode=require('qrcode'),fs=require('node:fs'),path=require('node:path');
const demo=require('../../scripts/review/defense.js').examples;
const dir=path.resolve(__dirname,'../../docs/defense');
const url='https://2011185725jk-ctrl.github.io/write-competition-application/defense/';
const styles={
 vision:['#122f45','#e4ff83','80%','95%','旧方案','新方案',.8,.95],
 survey:['#153d37','#aff6cb','92','69','有效问卷','表示支持',1,.75],
 venture:['#452437','#ffd598','32','8','有合作意向','已付费试用',1,.25],
 model:['#172f63','#b9efff','3 年','1 年','历史记录','待预测时段',1,.3333],
 design:['#462542','#ffb9ab','2 万','?','线上播放','线下到访',1,0]
};
const css='*{box-sizing:border-box}body{margin:0;color:var(--ink);font-family:"Microsoft YaHei","PingFang SC",sans-serif}main{overflow:hidden;position:relative;background:#faf9f2}section{background:var(--ink);color:#fff}.row{display:flex;align-items:center;justify-content:space-between}.mast{font-weight:600;letter-spacing:1.6px;font-size:30px}.mast span{letter-spacing:3px;font:700 33px/1.3 Consolas,monospace;color:var(--acid)}.rule{border-top:2px solid #ffffff4d;margin:28px 0 42px}h1{font-size:73px;line-height:1.31;letter-spacing:-2px;margin:0;font-weight:800;text-wrap:balance}em{font-style:normal;color:var(--acid)}.claim{font-size:33px;color:#ffffffda}.stat{position:absolute;bottom:55px;display:grid;grid-template-columns:1fr 1fr;width:952px;gap:46px}.stat strong{font:700 94px/1.1 Arial,"Microsoft YaHei",sans-serif;letter-spacing:-3px}.stat label{font-size:30px;margin-left:20px;vertical-align:13px;font-weight:500;opacity:.86}.bar{height:15px;margin-top:18px;background:#ffffff30}.bar b{display:block;height:100%;background:#fbfdff}.stat>div+div{color:var(--acid)}.stat>div+div b{background:var(--acid)}.choices{padding:28px 64px 10px}.choice{display:flex;align-items:center;gap:28px;font-size:43px;letter-spacing:-.7px;font-weight:700;line-height:1.2;height:111px;border-bottom:2px solid #d5dad8}.choice b{border:2.5px solid currentColor;width:58px;height:58px;display:grid;place-items:center;border-radius:50%;font:600 32px/1 Arial}.foot{position:absolute;bottom:45px;padding:0 56px 0 64px;width:100%;font-size:28px;color:#405361}.foot img{display:block;width:220px;height:220px}.foot strong{display:block;color:var(--ink);font-size:44px;margin-bottom:16px;letter-spacing:-1px}.foot p{margin:10px 0}.foot small{font-size:23px}.strap{letter-spacing:4px}';
function chart(key){
 const [,accent,a,b,c,d,h,k]=styles[key];
 return '<div class="stat">'+[[a,c,h],[b,d,k]].map(([v,t,n])=>'<div><strong>'+v+'</strong><label>'+t+'</label><div class="bar"><b style="width:'+(100*n)+'%"></b></div></div>').join('')+'</div>';
}
async function card(k,index,page){
 const [ink,acid]=styles[k],data=demo[k];
 const code=await QRCode.toDataURL(url+'#q='+k,{errorCorrectionLevel:'M',margin:4,scale:10,color:{dark:ink,light:'#FFFFFF'}});
 const txt='<main style="width:1080px;height:1440px;--ink:'+ink+';--acid:'+acid+'"><section style="height:754px;padding:57px 64px;position:relative"><div class="row mast">竞赛助手　/　答辩三问<span>0'+index+'　/　05</span></div><div class="rule"></div><p class="claim">'+data.label+'　·　虚构练习</p><h1>'+data.quiz+'</h1>'+chart(k)+'</section><div class="choices">'+data.choices.map((s,i)=>'<div class="choice"><b>'+String.fromCharCode(65+i)+'</b><span>'+s+'</span></div>').join('')+'</div><div class="row foot"><div><strong>你选哪个？扫码看解析</strong><p>也可以换成自己的项目，练三道追问。</p><small>本机出题　／　无需登录　／　可导出 Word</small></div><img alt="" src="'+code+'"></div></main>';
 await page.setContent('<!doctype html><meta charset="utf-8"><style>'+css+'</style>'+txt);
 const fits=await page.evaluate(()=>document.querySelector('h1').getBoundingClientRect().bottom+12<document.querySelector('.stat').getBoundingClientRect().top&&[...document.querySelectorAll('.choice,.stat>div')].every(e=>e.scrollWidth<=e.clientWidth));
 if(!fits)throw Error('Overflow '+k);
 await page.screenshot({path:path.join(dir,'cards',k+'.png')});
}
(async()=>{
 fs.mkdirSync(path.join(dir,'cards'),{recursive:true});
 const b=await chromium.launch({executablePath:process.env.BROWSER_PATH||undefined});
 try{
  const page=await b.newPage({viewport:{width:1080,height:1440},locale:'zh-CN'});
  await page.route('http*/**',r=>r.abort());
  let i=0;
  for(const key of Object.keys(demo))await card(key,++i,page);
  await page.setViewportSize({width:1200,height:630});
  await page.setContent('<!doctype html><meta charset="utf-8"><style>'+css+'.banner{position:relative;width:1200px;height:630px;padding:57px 67px;--ink:#122f45;--acid:#e4ff83}h1{font-size:73px;letter-spacing:-1px}.rule{margin-bottom:55px}.desc{font-size:32px;font-weight:500;line-height:1.6;margin:0;color:#d2e6f4}.cut{height:1px;background:#ffffff55;margin:60px 0 32px}</style><section class="banner"><div class="row mast">竞赛助手　/　答辩三问<span>01　/　03</span></div><div class="rule"></div><h1>召回率从 80% 到 95%，<br>能写「<em>提升了 15%</em>」吗？</h1><div class="cut"></div><p class="desc">放进自己的摘要，练三问，带走一份 Word 排练单。</p><p style="font-size:23px;opacity:.8">免安装　／　本机处理　／　虚构示例</p></section>');
  await page.screenshot({path:path.join(dir,'preview.png')});
  console.log('5 public practice cards and 1 Open Graph preview');
 }finally{await b.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1});
