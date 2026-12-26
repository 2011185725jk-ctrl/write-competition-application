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
  const charset='<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:eastAsia="Microsoft YaHei" w:cs="Times New Roman"/>';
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
  function build({lang,project,checks,brief}){
    const en=lang==='en', tr=(zh,enText)=>en?enText:zh;
    const links=new Map();
    const paragraph=(runs,style='Normal',extra='')=>'<w:p><w:pPr><w:pStyle w:val="'+style+'"/>'+extra+'</w:pPr>'+runs+'</w:p>';
    function run(s,bold=false,color='',size=0){
      return '<w:r><w:rPr>'+(bold?'<w:b/>':'')+(color?'<w:color w:val="'+color+'"/>':'')+
        (size?'<w:sz w:val="'+size+'"/>':'')+'</w:rPr><w:t xml:space="preserve">'+escape(s)+'</w:t></w:r>';
    }
    const text=(s,style='Normal',extra='')=>paragraph(run(s),style,extra);
    function hyperlink(label,url){
      if(links.has(url))return '';
      const parsed=new URL(url);
      if(parsed.protocol!=='https:'||parsed.username||parsed.password||parsed.port||/[\s\\\u0000-\u001f]/.test(url))throw Error('Invalid source');
      const id='rId'+(links.size+2);
      links.set(url,id);
      return '<w:hyperlink r:id="'+id+'"><w:r><w:rPr><w:color w:val="00685E"/><w:u w:val="single"/></w:rPr><w:t>'+
        escape(label)+'</w:t></w:r></w:hyperlink>';
    }
    const body=[text(tr('选题对照清单','Project review worksheet'),'Title')];
    const original=String(brief||'').trim();
    const long=Array.from(original).reduce((n,c)=>n+(/[ -~]/.test(c)?1:2),0)>222;
    if(original){
      body.push(paragraph(run(tr('我的选题　','Brief    '),true,'18425F')+run(long?tr('完整选题附在下一页。','The complete brief follows on the next page.'):original)));
    }
    body.push(text(project.manual?tr('自选检查方向','Selected review area'):tr('优先读这份材料','Suggested reading'),'Heading1'));
    body.push(paragraph(run(project.title,true,'132E44',25),'Compact'));
    if(!project.manual){
      body.push(text(project.meta.join('   '),'CaptionLine'));
      body.push(paragraph(run(tr('共同点　','Shared terms    '),true,'00685E')+
        run(project.reasons.join(tr('、',', '))),'Compact'));
      body.push(text(project.read));
    }
    if(project.caution)body.push(text(project.caution,'CaptionLine'));
    const refs=project.records.map(d=>hyperlink(d.label,d.url));
    for(const d of project.records)refs.push(hyperlink(tr('核对奖项','Award record'),d.proof));
    if(refs.length)body.push(paragraph(refs.filter(Boolean).join(run('       ')),'Compact'));
    body.push(text(tr('下一步要核对的三件事','Three checks for the team'),'Heading1'));
    const widths=[1910,4890,2560];
    const borders=['top','left','bottom','right','insideH','insideV'].map(side=>'<w:'+side+' w:val="single" w:sz="5" w:color="CBD6DD"/>').join('');
    const pad=['top','left','bottom','right'].map(side=>'<w:'+side+' w:w="115" w:type="dxa"/>').join('');
    const cell=(value,i,heading)=>
      '<w:tc><w:tcPr><w:tcW w:w="'+widths[i]+'" w:type="dxa"/><w:shd w:val="clear" w:fill="'+(heading?'17364F':i===0?'EFF6F6':'FFFFFF')+
      '"/><w:vAlign w:val="center"/></w:tcPr>'+paragraph(heading?run(value,true,'FFFFFF'):value,'TableText')+'</w:tc>';
    const row=(cells,heading=false)=>'<w:tr><w:trPr><w:cantSplit/>'+(heading?'<w:tblHeader/>':'')+'</w:trPr>'+
      cells.map((v,i)=>cell(v,i,heading)).join('')+'</w:tr>';
    const table=['<w:tbl><w:tblPr><w:tblW w:w="9360" w:type="dxa"/><w:jc w:val="left"/><w:tblBorders>'+borders+
      '</w:tblBorders><w:tblLayout w:type="fixed"/><w:tblCellMar>'+pad+'</w:tblCellMar></w:tblPr><w:tblGrid>'+
      widths.map(w=>'<w:gridCol w:w="'+w+'"/>').join('')+'</w:tblGrid>'];
    table.push(row([tr('核对项','Check'),tr('建议怎么做','What to compare'),tr('记录或文件位置','Notes or file')],true));
    for(const item of checks){
      const marker=item.mention?tr('提到“'+item.mention+'”','Mentions “'+item.mention+'”'):tr('待填写','To fill in');
      table.push(row([run(item.name,true,'183D56'),run(item.question),run(marker,false,'486277',22)+'<w:r><w:br/></w:r>'+run('                     ')]));
    }
    body.push(table.join('')+'</w:tbl>');
    body.push(text(tr('在末列补入数据、负责人或文件名。提及某个词只说明选题里出现过，仍需核对原始证据。',
      'Add figures, owners or file names in the last column. Check the underlying evidence for each term from the brief.'),'Fine'));
    body.push(paragraph(run(tr('竞赛助手    ','Competition Assistant    '),true,'17435C',20)+run(project.id,false,'486277',20),'Compact'));
    if(long){
      body.push(text(tr('完整选题','Complete brief'),'Heading1','<w:pageBreakBefore/>'));
      for(const line of original.split(/\r?\n/))if(line.trim())body.push(text(line));
    }
    const section='<w:sectPr><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="650" w:footer="650" w:gutter="0"/></w:sectPr>';
    const doc=xml+'<w:document xmlns:w="'+word+'" xmlns:r="'+office+'"><w:body>'+body.join('')+section+'</w:body></w:document>';
    function style(id,label,sz,color,before,after,bold=false,heading=false){
      return '<w:style w:type="paragraph" w:styleId="'+id+'"'+(id==='Normal'?' w:default="1"':'')+'><w:name w:val="'+label+'"/>'+
        (id==='Normal'?'':'<w:basedOn w:val="Normal"/>')+'<w:next w:val="Normal"/><w:qFormat/><w:pPr>'+
        (heading?'<w:keepNext/><w:keepLines/>':'')+'<w:spacing w:before="'+before+'" w:after="'+after+'" w:line="280" w:lineRule="auto"/>'+
        '<w:jc w:val="left"/>'+(id==='Heading1'?'<w:outlineLvl w:val="0"/>':'')+'</w:pPr><w:rPr>'+charset+
        (bold?'<w:b/>':'')+'<w:color w:val="'+color+'"/><w:sz w:val="'+sz+'"/><w:szCs w:val="'+sz+'"/>'+
        '<w:lang w:val="en-US" w:eastAsia="zh-CN"/></w:rPr></w:style>';
    }
    const styles=xml+'<w:styles xmlns:w="'+word+'">'+
      style('Normal','Normal',24,'192E3D',0,105)+style('Title','Title',36,'101D2B',0,160,true,true)+
      style('Heading1','heading 1',29,'183B55',160,100,true,true)+style('Compact','Compact',24,'192E3D',0,70)+
      style('CaptionLine','Reference detail',22,'445D6F',0,85)+style('TableText','Table text',23,'192E3D',0,18)+
      style('Fine','Instructions',21,'445D6F',120,92)+'</w:styles>';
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
  return {build};
})();
if(typeof module!=='undefined' && module.exports)module.exports=ReviewDocx;
