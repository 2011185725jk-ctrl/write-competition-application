/** Run with Node.js. This is a public, editorial regression set, not visitor data. */
'use strict';
const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const engine=require('../scripts/review/match.js');
const file=name=>fs.readFileSync(path.resolve(__dirname,'..',name),'utf8');
const html=file('docs/en/index.html');
const data=JSON.parse(html.match(/<script id="entries" type="application\/json">([\s\S]*?)<\/script>/)[1]);
const rank=engine.build(data);
const fixtures=JSON.parse(file('tests/fixtures/project_queries.json'));
const tally=()=>({questions:0,top1:0,top3:0,rejected:0});
const total={zh:tally(),en:tally(),out:tally()};
const verbose=process.argv.includes('--verbose');
const ids=new Set(data.map(g=>g.id));
const seen=new Set();
for(const [lang,input,expected] of fixtures){
  const row=total[lang];
  assert.ok(row && !!expected.length===('out'!==lang));
  assert.ok(!seen.has(input));
  seen.add(input);
  assert.ok(expected.every(x=>ids.has(x)));
  const hits=rank(input);
  const keys=hits.map(h=>h.g.id);
  assert.ok(keys.length<=3 && new Set(keys).size===keys.length);
  assert.ok(hits.every(h=>h.reasons.length && ids.has(h.g.id)));
  row.questions++;
  row.top1+=Number(expected.includes(keys[0]));
  row.top3+=Number(keys.some(k=>expected.includes(k)));
  row.rejected+=Number(!hits.length);
  if(verbose || (expected.length?!expected.includes(keys[0]):keys.length)){
    console.log(input,'=>',keys.join(', ')||'no match','| reference:',expected.join(', ')||'no match');
  }
}
for(const lang of ['zh','en']){
  const {questions,top1,top3}=total[lang];
  console.log(lang,'first hit',top1+'/'+questions,'first three',top3+'/'+questions);
}
console.log('out of scope, no result',total.out.rejected+'/'+total.out.questions);
for(const [key,demo] of Object.entries(engine.demos)){
  if(verbose) console.log(key,...demo.map(([,text])=>rank(text).map(h=>h.g.id).join(', ')));
}
if(process.argv.includes('--check')){
  for(const lang of ['zh','en']){
    const t=total[lang];
    assert.ok(t.questions>0 && t.top1/t.questions>=.85 && t.top3/t.questions>=.9,'Review retrieval regression: '+lang);
  }
  assert.equal(total.out.rejected,total.out.questions);
}
