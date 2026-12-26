/* The browser, Node client and Python application builder share the same typography tokens. */
const ReviewLayout=(()=>{
  'use strict';
  const styles=typeof module!=='undefined'&&module.exports?
    require('./styles.json'):JSON.parse(document.getElementById('formats').textContent);
  function words(text,style){
    const s=String(text||'').normalize('NFKC').toLowerCase();
    return style.signals.reduce((n,w)=>n+Number(/^[a-z ]+$/.test(w)?
      new RegExp('\\b'+w+'s?\\b','u').test(s):s.includes(w)),0);
  }
  function choose({style='auto',subject='',brief='',title=''}={}){
    if(style!=='auto'){
      if(!Object.hasOwn(styles,style))throw Error('Unknown document style');
      return style;
    }
    let best='scholar',score=0;
    for(const [name,s] of Object.entries(styles)){
      if(name==='mono')continue;
      const value=Number(s.subjects.includes(subject))*3+Math.min(4,words(title,s))*3+Math.min(5,words(brief,s));
      if(value>score){best=name;score=value;}
    }
    return best;
  }
  function describe(opts={}){const name=choose(opts);return {...styles[name],name};}
  function names(lang='zh'){
    return Object.fromEntries(Object.entries(styles).map(([key,s])=>[key,s.label[lang==='en'?1:0]]));
  }
  return {choose,describe,names};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=ReviewLayout;
