/* A minimal, editable Word document. No remote library, template, macro or tracking pixel. */
const ReviewDocx = (() => {
  'use strict';
  const encoder = new TextEncoder();
  const escape = value=>String(value??'').replace(/[^\u0009\u000a\u000d\u0020-\ud7ff\ue000-\ufffd\u{10000}-\u{10ffff}]/gu,'')
    .replace(/[\r\n\t]+/gu,' ').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')
    .replace(/"/g,'&quot;').replace(/'/g,'&apos;');
  const xml='<?xml version="1.0" encoding="UTF-8" standalone="yes"?>';
  const rels='http://schemas.openxmlformats.org/package/2006/relationships';
  const office='http://schemas.openxmlformats.org/officeDocument/2006/relationships';
  const word='http://schemas.openxmlformats.org/wordprocessingml/2006/main';
  const crcTable=Uint32Array.from({length:256},(_,v)=>{
    for(let j=0;j<8;j++)v=(v>>>1)^((v&1)?0xedb88320:0);
    return v;
  });
  function crc32(bytes){
    let c=0xffffffff;
    for(const b of bytes)c=(c>>>8)^crcTable[(c^b)&255];
    return (~c)>>>0;
  }
  // Store the five small XML parts uncompressed. Fixed timestamps make the file reproducible.
  function archive(entries){
    const parts=[],central=[];
    const fields=spec=>{
      const bytes=new Uint8Array(spec.reduce((n,[width])=>n+width,0)),v=new DataView(bytes.buffer);
      let pos=0;
      for(const [width,value] of spec){
        if(width===4)v.setUint32(pos,value,true);else v.setUint16(pos,value,true);
        pos+=width;
      }
      return bytes;
    };
    let offset=0;
    for(const [path,content] of entries){
      const name=encoder.encode(path),data=encoder.encode(content);
      const shared=[[2,20],[2,0x800],[2,0],[2,0],[2,33],[4,crc32(data)],[4,data.length],[4,data.length],[2,name.length],[2,0]];
      const header=fields([[4,0x04034b50],...shared]);
      parts.push(header,name,data);
      central.push(fields([[4,0x02014b50],[2,20],...shared,[2,0],[2,0],[2,0],[4,0],[4,offset]]),name);
      offset+=header.length+name.length+data.length;
    }
    const size=central.reduce((n,p)=>n+p.length,0);
    const end=fields([[4,0x06054b50],[2,0],[2,0],[2,entries.length],[2,entries.length],[4,size],[4,offset],[2,0]]);
    const out=new Uint8Array(offset+size+end.length);
    let pos=0;
    for(const b of [...parts,...central,end]){out.set(b,pos);pos+=b.length;}
    return out;
  }
const layouts=typeof module!=='undefined'&&module.exports?require('./layout.js'):ReviewLayout;
  function compose(theme,language,content){
    const en=language==='en', links=new Map(), academic=['scholar','mono'].includes(theme.name);
    const business=theme.name==='business', editorial=theme.name==='editorial';
    const {ink,accent,muted,line,text:bodyInk}=theme;
    const fonts=(east,latin)=>'<w:rFonts w:ascii="'+latin+'" w:hAnsi="'+latin+'" w:eastAsia="'+east+'" w:cs="'+latin+'"/>';
    const width=9360;
    const paragraph=(runs,style='Normal',extra='')=>'<w:p><w:pPr><w:pStyle w:val="'+style+'"/>'+extra+'</w:pPr>'+runs+'</w:p>';
    const text=(s,style='Normal',extra='')=>paragraph(run(s),style,extra);
    const br='<w:r><w:br/></w:r>', tab='<w:r><w:tab/></w:r>';
    const rule=(edge,color,size=5,space=6)=>'<w:pBdr><w:'+edge+' w:val="single" w:sz="'+size+
      '" w:space="'+space+'" w:color="'+color+'"/></w:pBdr>';
    const right='<w:tabs><w:tab w:val="right" w:pos="'+(width-15)+'"/></w:tabs>';
    function run(s,bold=false,color='',size=0,face=''){
      return '<w:r><w:rPr>'+(face?fonts(theme.heading,face):'')+(bold?'<w:b/>':'')+
        (color?'<w:color w:val="'+color+'"/>':'')+(size?'<w:sz w:val="'+size+'"/>':'')+
        '</w:rPr><w:t xml:space="preserve">'+escape(s)+'</w:t></w:r>';
    }
    function hyperlink(label,url,repeat=false){
      if(links.has(url)&&!repeat)return '';
      const parsed=new URL(url);
      if(parsed.protocol!=='https:'||parsed.username||parsed.password||parsed.port||/[\s\\\u0000-\u001f]/.test(url))throw Error('Invalid source');
      const id=links.get(url)||'rId'+(links.size+2);
      links.set(url,id);
      return '<w:hyperlink r:id="'+id+'"><w:r><w:rPr>'+fonts(theme.heading,theme.latin)+
        '<w:color w:val="'+accent+'"/><w:sz w:val="21"/><w:u w:val="single"/></w:rPr><w:t>'+
        escape(label)+'</w:t></w:r></w:hyperlink>';
    }
    function masthead(left,detail){
      return paragraph(run(left,true,accent,21,theme.latin)+tab+run(detail,false,muted,20,theme.latin),
        'Kicker',rule('bottom',academic?ink:accent,academic?9:15,6)+right);
    }
    function title(value){
      const points=Array.from(value).reduce((n,c)=>n+(/[ -~]/.test(c)?.51:1),0);
      const max=editorial?46:academic?40:42;
      // Reduce short near-misses to avoid a single character wrapping to the next line.
      let span=points<=25?Math.min(max,Math.max(34,Math.floor(882/Math.max(points,1)))):points>63?29:35;
      if(en)span=points<27?42:points<52?36:32;
      return paragraph(run(value,true,ink,span),'Title');
    }
    function section(n,name){
      const prefix=academic?'':run(String(n).padStart(2,'0')+'   ',true,accent,21,theme.display);
      return paragraph(prefix+run(name,true,ink),'Heading1');
    }
    function grid(widths,headings,rows,{notes=false,compact=false,dense=false}={}){
      if(widths.reduce((s,v)=>s+v,0)!==width)throw Error('Table width mismatch');
      const border=(side,value,sz,color)=>'<w:'+side+' w:val="'+value+'" w:sz="'+sz+'" w:color="'+color+'"/>';
      const none=side=>border(side,'nil',0,line);
      const borders=[editorial?none('top'):border('top','single',academic?10:6,business?accent:ink),
        none('left'),border('bottom','single',academic?9:6,ink),none('right'),
        academic&&!notes?none('insideH'):border('insideH','single',4,line),none('insideV')].join('');
      function cell(runs,i,heading,keep){
        const y=heading?92:dense?72:compact?106:editorial?155:132;
        const pad=['top','left','bottom','right'].map(side=>{
          const v=(side==='left'&&i===0||side==='right'&&i===widths.length-1)&&theme.name==='mono'?12:
            side==='left'||side==='right'?94:y;
          return '<w:'+side+' w:w="'+v+'" w:type="dxa"/>';
        }).join('');
        const top=heading?'<w:tcBorders>'+border('bottom','single',academic?6:5,business?line:ink)+'</w:tcBorders>':'';
        const tone=theme.name==='mono'?'':heading?(academic?theme.pale:ink):i===0&&!academic?theme.pale:'';
        const fill=tone?'<w:shd w:val="clear" w:fill="'+tone+'"/>':'';
        const p=Array.isArray(runs)?runs.join(''):paragraph(heading?run(runs,true,tone===ink?'FFFFFF':ink,20,theme.latin):runs,
          heading?'Column':'TableText',heading||keep?'<w:keepNext/>':
          dense?'<w:spacing w:line="244" w:lineRule="auto"/>':'');
        return '<w:tc><w:tcPr><w:tcW w:w="'+widths[i]+'" w:type="dxa"/>'+top+fill+
          '<w:tcMar>'+pad+'</w:tcMar><w:vAlign w:val="top"/></w:tcPr>'+p+'</w:tc>';
      }
      function row(cells,head=false,keep=false){
        const props='<w:cantSplit/>'+(head?'<w:tblHeader/>':'');
        return '<w:tr><w:trPr>'+props+'</w:trPr>'+cells.map((v,i)=>cell(v,i,head,keep)).join('')+'</w:tr>';
      }
      return '<w:tbl><w:tblPr><w:tblW w:w="'+width+'" w:type="dxa"/><w:jc w:val="center"/>'+
        '<w:tblBorders>'+borders+'</w:tblBorders><w:tblLayout w:type="fixed"/></w:tblPr><w:tblGrid>'+
        widths.map(w=>'<w:gridCol w:w="'+w+'"/>').join('')+'</w:tblGrid>'+row(headings,true)+
        rows.map((c,i)=>row(c,false,notes&&compact&&i<rows.length-1)).join('')+'</w:tbl>';
    }
    const body=content({run,text,paragraph,hyperlink,grid,title,section,masthead,br,tab,rule,right});
    const sectionProps='<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1273" w:bottom="1134" w:left="1273" w:header="568" w:footer="568" w:gutter="0"/></w:sectPr>';
    const doc=xml+'<w:document xmlns:w="'+word+'" xmlns:r="'+office+'"><w:body>'+body.join('')+sectionProps+'</w:body></w:document>';
    function style(id,label,sz,color,before,after,lead,heading=false,strong=false,align='left'){
      const face=heading||['Column','Kicker','Caption'].includes(id)?theme.heading:theme.body;
      return '<w:style w:type="paragraph" w:styleId="'+id+'"'+(id==='Normal'?' w:default="1"':'')+'><w:name w:val="'+label+'"/>'+
        (id==='Normal'?'':'<w:basedOn w:val="Normal"/>')+'<w:next w:val="Normal"/><w:qFormat/><w:pPr>'+
        (heading?'<w:keepNext/><w:keepLines/>':'')+'<w:widowControl/><w:snapToGrid w:val="0"/>'+
        '<w:spacing w:before="'+before+'" w:after="'+after+'" w:line="'+lead+'" w:lineRule="auto"/>'+
        '<w:jc w:val="'+align+'"/>'+(id==='Heading1'?'<w:outlineLvl w:val="0"/>':'')+'</w:pPr><w:rPr>'+
        fonts(face,heading?theme.display:theme.latin)+(strong?'<w:b/>':'')+'<w:color w:val="'+color+'"/>'+
        '<w:sz w:val="'+sz+'"/><w:szCs w:val="'+sz+'"/><w:lang w:val="'+(en?'en-US':'zh-CN')+'" w:eastAsia="zh-CN"/></w:rPr></w:style>';
    }
    const styles=xml+'<w:styles xmlns:w="'+word+'">'+
      style('Normal','Normal',en?24:academic?24:22,bodyInk,0,96,en?310:304)+
      style('Kicker','Running label',20,muted,0,340,260,true)+
      style('Title','Title',42,ink,46,136,268,true,true,academic?'center':'left')+
      style('Heading1','heading 1',editorial?29:26,ink,210,90,263,true,true)+
      style('Caption','Source details',20,muted,0,90,261,false,false,academic?'center':'left')+
      style('Compact','Reading notes',en?23:22,bodyInk,16,82,282)+
      style('Column','Table heading',20,bodyInk,0,0,255,true)+
      style('TableText','Table text',en?22:academic?22:21,bodyInk,0,0,en?282:275)+
      style('Fine','Source note',20,muted,124,50,268)+
      style('Endnote','Notes',20,muted,230,45,266)+'</w:styles>';
    const relationship=(id,type,target,external=false)=>'<Relationship Id="'+id+'" Type="'+office+'/'+type+'" Target="'+escape(target)+'"'+(external?' TargetMode="External"':'')+'/>';
    const relations=items=>xml+'<Relationships xmlns="'+rels+'">'+items+'</Relationships>';
    const types=xml+'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'+
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'+
      '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'+
      '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>';
    return archive([['[Content_Types].xml',types],['_rels/.rels',relations(relationship('rId1','officeDocument','word/document.xml'))],
      ['word/document.xml',doc],['word/styles.xml',styles],['word/_rels/document.xml.rels',relations(relationship('rId1','styles','styles.xml')+
        Array.from(links,([url,id])=>relationship(id,'hyperlink',url,true)).join(''))]]);
  }
  function styleFor(project,brief='',style='auto'){
    return layouts.describe({style,subject:project.method,brief,title:project.title});
  }
  function build({lang,project,checks,brief,style='auto'}){
    const en=lang==='en',tr=(zh,enText)=>en?enText:zh;
    const theme=styleFor(project,brief,style),{ink,accent,muted}=theme;
    return compose(theme,lang,({run,text,paragraph,hyperlink,grid,title,section,masthead,br,rule})=>{
      const manual=!!project.manual;
      const original=String(brief||'').trim();
      const long=Array.from(original).reduce((n,c)=>n+(/[ -~]/.test(c)?1:2),0)>166||original.includes('\n');
      const [year,event,award,school]=project.meta||[];
      const body=[
        masthead(tr('选题对照清单','Project review'),manual?tr('通用练习','Practice copy'):year+'   /   '+event),
        title(project.title)
      ];
      if(!manual)body.push(paragraph(run([school,award].filter(Boolean).join('     /     '),false,muted,21),'Caption'));
      let count=0;
      if(original){
        body.push(section(++count,tr('我的问题','My question')));
        body.push(text(long?tr('完整选题见文末。','The full brief appears on the following page.'):original));
      }
      if(!manual){
        body.push(section(++count,tr('原作怎么读','What to read')));
        body.push(text(project.read));
        if(project.caution&&!project.read.includes(project.caution))body.push(paragraph(run(project.caution,false,muted,20),'Compact'));
        const refs=project.records.map(d=>hyperlink(d.label,d.url));
        for(const d of project.records)refs.push(hyperlink(tr('核对奖项','Award record'),d.proof));
        if(refs.length)body.push(paragraph(refs.filter(Boolean).join(run('       ')),'Compact'));
      }else body.push(text(project.caution,'Fine'));
      body.push(section(++count,tr('项目核对记录','Evidence to collect')));
      const rows=checks.map(item=>{
        const marker=item.mention?tr('待核实','To verify'):tr('待填写','To fill in');
        return [run(item.name,true,ink,21,theme.latin),run(item.question),run(marker,true,item.mention?accent:muted,20)+br+br+run(' ')];
      });
      const widths=theme.name==='business'?[2030,4520,2810]:en?[2070,4870,2420]:[1690,4810,2860];
      body.push(grid(widths,[tr('核对项','Check'),tr('核对方法','How to check'),tr('数据或附件','Data or file')],rows));
      body.push(text(tr('末列可直接编辑。请填写记录人、原始数据或附件页码，尚未核实的项目留空。',
        'Use the last column for the owner, original data or page references. Leave unverified items blank.'),'Fine'));
      if(!manual&&project.reasons.length){
        body.push(paragraph(run(tr('匹配依据　','Matched on    '),true,accent,20,theme.latin)+
          run(project.reasons.join(tr('、',', ')),false,muted,20),'Endnote',rule('top',theme.line,4,6)));
      }
      if(long){
        body.push(text(tr('完整选题','Full brief'),'Heading1','<w:pageBreakBefore/>'));
        for(const part of original.split(/\r?\n/))if(part.trim())body.push(text(part));
      }
      return body;
    });
  }
  function awardStyle(entries,style='auto'){
    return layouts.describe({style,title:entries.map(item=>item.title).join(' ')});
  }
  function buildAwards(entries,permalink,style='auto'){
    if(!Array.isArray(entries)||entries.length<1||entries.length>8)throw Error('Choose one to eight entries');
    const theme=awardStyle(entries,style),{accent,ink,muted}=theme;
    return compose(theme,'zh',({run,text,paragraph,hyperlink,grid,title,section,masthead,br})=>{
      const same=new Set(entries.map(r=>r.title)).size===1;
      const schools=new Set(entries.map(r=>r.school));
      // Keep the award-source table on one page for long lists. Older WPS PDF
      // exporters can drop links on preceding pages of a split table.
      const units=value=>Array.from(value).reduce((sum,c)=>sum+(/[ -~]/.test(c)?0.53:1),0);
      // Estimate wrapped lines in the original 20-character title column.
      // The source cell has two lines, plus a third for a linked project profile.
      const lineCost=entries.reduce((sum,r)=>sum+Math.max(r.profile?3:2,
        Math.ceil(units(r.title)/20)+Math.ceil(units(r.school)/20)),0);
      const dense=!same&&lineCost>23;
      const rows=entries.map((item,i)=>[
        run(String(i+1).padStart(2,'0')+(dense?' ':'   '),true,accent,18)+
          run(dense?item.series.replace(' · ','·'):item.series,true,ink,20,theme.latin)+br+run(item.edition,false,muted,20),
        run(same?item.school:item.title,!same,ink,dense?20:21)+(!same?br+run(item.school,false,muted,20):''),
        run(item.award,true,accent,22,theme.latin)+br+hyperlink('名单第 '+item.page+' 页',item.file,true)+
          (item.profile?br+hyperlink('项目介绍',item.profile,true):'')
      ]);
      // Leave more space for long school names without shrinking the writing column on short lists.
      const wideSchool=entries.length>3&&entries.some(r=>units(r.school)>21);
      const notes=entries.map((item,i)=>[run(String(i+1).padStart(2,'0'),true,accent,22),
        run(item.edition,false,ink,20)+br+run(item.school,false,muted,20),run(' ')+br+(entries.length<=3?br+br:'')+run(' ')]);
      const edition=new Set(entries.map(item=>item.edition));
      const series=new Set(entries.map(item=>item.series));
      const caption=same?entries[0].title:schools.size===1?entries[0].school:edition.size===1?
        entries[0].series+' · '+entries[0].edition:series.size===1?entries[0].series+'获奖记录':'跨赛事项目对照';
      const body=[
        masthead('获奖项目核对表',entries.length+' 条名单记录'),title(caption),
        section(1,'核实获奖记录'),
        grid(same?[3500,3080,2780]:dense?[2200,5520,1640]:[2630,4600,2130],
          ['赛事与届次',same?'参赛学校':'项目与学校','奖项与出处'],rows,{compact:entries.length>3,dense}),
        text('请回到原始名单确认学校、届次和奖项。页码从 PDF 文件首页起算。同名项目也可能来自不同团队。','Fine'),
        section(2,'原稿阅读笔记'),
        text('找到项目原稿后，记下最有用的一项证据和它所在的页码。只有获奖名单时，保留空白。','Compact','<w:keepNext/>'),
        grid(wideSchool?[820,3550,4990]:[880,2860,5620],['序号','对应记录','原稿来源、页码与证据'],notes,{notes:true,compact:entries.length>3}),
        paragraph(hyperlink('在竞赛助手中查看所选记录',permalink),'Endnote')
      ];
      return body;
    });
  }
  function buildDefense({review,notes=[],include=false,style='auto',sample=false,reference=null}){
    if(!review||review.rows.length!==3)throw Error('Three rehearsal questions required.');
    const theme=layouts.describe({style,subject:review.subject});
    const {ink,accent,muted}=theme,first=review.rows[0];
    return compose(theme,'zh',({run,text,paragraph,hyperlink,grid,title,section,masthead,br,rule})=>{
      const body=[
        masthead('竞赛助手     /     答辩排练单',review.label+'     /     '+(sample?'虚构练习':'组内使用')),
        title(first.question),
        paragraph(run('每轮 60 秒    ',true,accent,21,theme.latin)+run('先说结论，再报证据，最后说清适用范围。',false,muted,21),'Caption')
      ];
      if(include&&first.quote)body.push(text('原句　'+first.quote,'Compact'));
      if(include&&first.fact)body.push(paragraph(run(first.fact,true,accent,23),'Compact'));
      body.push(section(1,'轮流提问'));
      const rows=review.rows.map((r,i)=>[
        run(String(i+1).padStart(2,'0')+'   '+r.name,true,ink,21,theme.latin),
        run(r.question),run(r.guide)
      ]);
      body.push(grid([1780,3280,4300],['关注点','队友问','回答时核对'],rows,{notes:true,compact:true}));
      body.push(section(2,'把回答落到一条记录上'));
      const fields=review.rows.map((r,i)=>[
        run(r.name,true,ink,21,theme.latin),
        notes[i]?run(String(notes[i]).slice(0,100)):run(' ')+br+run(' '),
        run(' ')+br+run(' ')
      ]);
      body.push(grid([1780,4880,2700],['关注点','我的回答或待补内容','附件页码或责任人'],fields,{notes:true,compact:true}));
      if(reference&&/^[a-zA-Z0-9._-]+$/.test(reference.id)){
        const url='https://2011185725jk-ctrl.github.io/write-competition-application/#case-'+reference.id;
        body.push(paragraph(run('对读练习    ',true,accent,20,theme.latin)+
          hyperlink('打开公开案例',url)+run('    对照它的材料类型和论据，勿把他人的结果写成自己的成果。',false,muted,20),'Fine'));
      }
      body.push(paragraph(run((sample?'本页基于虚构示例。':'')+'本地规则生成练习题，结论和数字请回到原始记录核对。'+(include?'分享前检查原句和笔记。':'已省略原句和复算数值。'),false,muted,19),'Endnote',rule('top',theme.line,4,6)));
      return body;
    });
  }
  return {build,buildAwards,buildDefense,styleFor,awardStyle};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=ReviewDocx;
