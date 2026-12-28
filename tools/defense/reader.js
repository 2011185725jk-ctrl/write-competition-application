/* Read only word/document.xml in memory. Never unpack files onto disk or follow
 * relationships. Unsupported containers can always be pasted as plain text. */
const DraftReader=(()=>{
  'use strict';
  const ns=new Set(['http://schemas.openxmlformats.org/wordprocessingml/2006/main','http://purl.oclc.org/ooxml/wordprocessingml/main']);
  const target='word/document.xml', cap=2*1024*1024;
  const utf8=new TextDecoder('utf-8',{fatal:true});
  function expect(ok){
    if(!ok)throw Error('无法安全读取这份 Word，请复制摘要粘贴。');
  }
  async function unpack(data){
    const v=new DataView(data.buffer,data.byteOffset,data.byteLength);
    const u16=i=>v.getUint16(i,true), u32=i=>v.getUint32(i,true);
    let pos=data.length-22;
    for(;pos>=Math.max(0,data.length-65557);pos--)
      if(u32(pos)===0x06054b50&&pos+22+u16(pos+20)===data.length)break;
    expect(pos>=Math.max(0,data.length-65557)&&!u16(pos+4)&&!u16(pos+6));
    const total=u16(pos+10);
    let c=u32(pos+16),entry=null;
    expect(total>0&&total<=2048&&u16(pos+8)===total&&c+u32(pos+12)===pos);
    for(let i=0;i<total;i++){
      expect(c+46<=pos&&u32(c)===0x02014b50);
      const n=u16(c+28), next=c+46+n+u16(c+30)+u16(c+32);
      expect(next<=pos&&n<=1024&&!u16(c+34));
      if(n===target.length&&utf8.decode(data.subarray(c+46,c+46+n))===target){
        expect(entry===null&&!(u16(c+8)&0x41));
        entry={local:u32(c+42),method:u16(c+10),count:u32(c+20),size:u32(c+24),crc:u32(c+16)};
      }
      c=next;
    }
    expect(c===pos&&entry);
    const {local:j,method,count,size,crc}=entry;
    expect(size>0&&size<=cap&&count>0&&count<=cap&&(method===0||method===8));
    expect(j+30<=data.length&&u32(j)===0x04034b50&&u16(j+8)===method&&!(u16(j+6)&0x41));
    expect(u16(j+26)===target.length&&utf8.decode(data.subarray(j+30,j+30+target.length))===target);
    const start=j+30+target.length+u16(j+28);
    expect(start+count<=u32(pos+16));
    let raw=data.subarray(start,start+count);
    if(method===8){
      if(!globalThis.DecompressionStream)throw Error('浏览器暂不支持解压 Word，请粘贴正文。');
      const reader=new Blob([raw]).stream().pipeThrough(new DecompressionStream('deflate-raw')).getReader();
      const out=new Uint8Array(size);
      let used=0;
      try{
        for(;;){
          const {done,value}=await reader.read();if(done)break;
          expect(used+value.length<=size);out.set(value,used);used+=value.length;
        }
      }finally{await reader.cancel().catch(()=>{});}
      expect(used===size);raw=out;
    }
    expect(raw.length===size);
    let sum=-1;
    for(const byte of raw){
      sum^=byte;
      for(let bit=0;bit<8;bit++)sum=(sum>>>1)^((sum&1)?0xedb88320:0);
    }
    expect(((sum^-1)>>>0)===crc);
    return utf8.decode(raw);
  }
  function plain(xml){
    const clean=xml.replace(/^\s*<\?xml\s[^?]*\?>/,'');
    expect(!/<[!?]/.test(clean));
    const doc=new DOMParser().parseFromString(clean,'application/xml');
    const root=doc.documentElement;
    expect(root.localName==='document'&&ns.has(root.namespaceURI)&&!doc.querySelector('parsererror'));
    const namespace=root.namespaceURI;
    const paragraphs=doc.getElementsByTagNameNS(namespace,'p');expect(paragraphs.length<=15000);
    const lines=[];let total=0;
    for(const p of paragraphs){
      const parts=[];
      for(const node of p.getElementsByTagNameNS(namespace,'t')){
        let skip=false,layers=0;
        for(let t=node.parentElement;t;t=t.parentElement){
          expect(++layers<96);
          if(t.namespaceURI!==namespace)continue;
          if((t.localName==='p'&&t!==p)||['del','moveFrom','txbxContent'].includes(t.localName)||
             (t.localName==='r'&&t.getElementsByTagNameNS(namespace,'vanish').length)){skip=true;break;}
        }
        if(!skip)parts.push(node.textContent);
      }
      const line=parts.join('').trim();
      if(line){lines.push(line);total+=line.length;if(total>120000)break;}
    }
    return lines.join('\n');
  }
  async function read(file){
    if(!file||!/\.(txt|docx)$/i.test(file.name))throw Error('仅支持普通 .docx 或 UTF-8 的 .txt，也可直接粘贴。');
    if(!file.size||file.size>12*1024*1024)throw Error('文件为空或超过 12 MB，请粘贴摘要。');
    let text;
    try{
      const data=new Uint8Array(await file.arrayBuffer());
      if(/\.docx$/i.test(file.name))text=plain(await unpack(data));
      else {expect(data.length<=512000);text=utf8.decode(data);expect(!text.includes('\0'));}
    }catch{throw Error('无法读取。请复制需要排练的段落，或另存为未加密的普通 Word 或 UTF-8 文本。');}
    text=text.trim();
    if(!text)throw Error('没读到文字。扫描件和图片请先自行提取文字。');
    const begin=text.search(/(?:项目摘要|项目简介|内容摘要|摘要|项目概述)[\s：:]/);
    const selection=begin>=0?text.slice(begin):text;
    const body=selection.slice(0,3000).replace(/[\ud800-\udbff]$/,'');
    return {body,shortened:body.length<text.length,abstract:begin>=0};
  }
  return {read};
})();
